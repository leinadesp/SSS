# P13. Seguridad perimetral en OCI. Router Linux
<!-- etiquetas: iptables, Security List, OCI, Docker, nginx, router Linux, NAT, DNAT, SNAT, DMZ, VMware, tcpdump -->

> **Estado:** en curso. La parte 1 (OCI) está terminada y la parte 2 (router en VMware) funciona en casa. Falta repetir las pruebas en el aula, con la red del centro.

## Objetivo
Controlar quién entra y qué sale de un servidor, en dos escenarios:

1. **En la nube (OCI):** servir una web con Docker y filtrarla con **dos capas**: la lista de control de la red virtual de Oracle (*Security List*) y el cortafuegos `iptables` del propio servidor. La política es cerrada: se puede servir la web y salir a Internet (`curl`), pero **no se puede hacer ping**.
2. **En casa o en el aula (VMware):** montar un **router Linux** con `iptables` que enlaza la red exterior con una LAN y una DMZ, con NAT de salida y reenvío de puertos hacia las máquinas internas.

## Cómo funciona
**Parte 1: dos capas en la nube.** Un paquete tiene que pasar primero por la Security List de OCI y después por `iptables`. Solo nginx publica un puerto; el contenedor `whoami` queda detrás.

```mermaid
flowchart LR
    N["Navegador"]
    subgraph O["OCI"]
        SL["Security List<br/>entrada: TCP 8888<br/>salida: solo TCP y UDP"]
        subgraph M["Servidor mordor"]
            IP["iptables<br/>política DROP"]
            subgraph D["Red de Docker"]
                NG["nginx :8888"]
                W["whoami :80"]
            end
        end
    end
    N -->|"TCP 8888"| SL --> IP --> NG --> W
```

**Parte 2: router Linux.** Chewaka es la única puerta entre la red exterior (WAN) y dos redes internas. Los equipos de dentro salen con NAT; desde fuera solo se llega a lo que tiene una regla de reenvío.

```mermaid
flowchart TB
    I["Internet"]
    subgraph R["Chewaka · router Linux con iptables"]
        W["WAN<br/>SNAT, MASQUERADE y DNAT"]
        L["LAN"]
        Z["DMZ"]
    end
    DO["DevOps<br/>ssh 22 · web Docker 8888"]
    LE["leia<br/>ssh 22 · Apache 80"]
    I --- W
    W -->|"DNAT 2222 y 8888"| L
    W -->|"DNAT 2200 y 8880"| Z
    L --- DO
    Z --- LE
```

## Qué hice
**Parte 1 (OCI, servidor mordor):**

1. Estado inicial: ping a Internet correcto, políticas de `iptables` en `ACCEPT` y nada escuchando en el 8888.
2. Stack `nginx-whoami` en `/stacks` con Docker Compose: nginx publica el 8888 y reenvía a `whoami`, que se resuelve por su nombre en la red de Docker.
3. Security List: regla de **entrada** TCP 8888 y, en la **salida**, dos reglas (TCP y UDP) en lugar de «todos los protocolos». Sin regla de ICMP.
4. Script `web-oci.sh`: política `DROP` en las tres cadenas, solo lo necesario abierto y `iptables-persistent` para que sobreviva al reinicio.
5. Comprobaciones: ping bloqueado en el host y en los contenedores, `curl` por HTTPS correcto y web accesible desde fuera.
6. Reinicio del servidor para ver que las reglas y los contenedores vuelven solos.

**Parte 2 (router Linux en VMware):**

1. Redes virtuales: dos en puente (salida a la red) y dos internas sin DHCP (LAN y DMZ), para que el único que reparte tráfico sea el router.
2. Reutilicé una máquina de otra práctica como router (Chewaka, Debian 13): cuatro tarjetas, `ip_forward` y ajustes de ARP en `sysctl.d`, y `nftables` desactivado.
3. Script `router.sh`: filtrado, SNAT, MASQUERADE, cuatro DNAT y política cerrada, con las reglas guardadas.
4. DMZ con un servidor web (leia, Apache) y LAN con un equipo de trabajo (DevOps) que repite el stack `nginx-whoami` del punto anterior.
5. Pruebas: ssh por los puertos 2222 y 2200, webs por el 8880 y el 8888, y ping a leia bloqueado.
6. Análisis del tráfico con `tcpdump`, `iptraf-ng` y `traceroute`, y comprobación tras reiniciar el router.

## Comandos y configuración clave

### Parte 1: nginx, Compose y `iptables` en la nube
El proxy reenvía todo al contenedor `whoami` por su nombre:

```nginx
server {
    listen 80;
    location / {
        proxy_pass http://whoami:80;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

```yaml
services:
  whoami:
    image: traefik/whoami
    restart: unless-stopped
  nginx:
    image: nginx:stable-alpine
    restart: unless-stopped
    ports:
      - "8888:80"
    volumes:
      - ./nginx.conf:/etc/nginx/conf.d/default.conf:ro
    depends_on:
      - whoami
```

Resumen de lo que deja el script `web-oci.sh`:

| Cadena | Política | Qué permite |
|---|---|---|
| `INPUT` | `DROP` | Loopback, conexiones establecidas, SSH, WireGuard y los puertos de la web. Descarta el ping entrante y los paquetes inválidos |
| `OUTPUT` | `DROP` | **ICMP descartado el primero**, loopback, establecidas, DNS, NTP, HTTP y HTTPS (`curl` y `apt`), SSH y metadatos de OCI |
| `FORWARD` | `DROP` | Lo gestiona Docker con sus propias cadenas |
| `DOCKER-USER` | (cadena) | `-p icmp -j DROP`: los contenedores tampoco hacen ping |

```bash
iptables -A OUTPUT -p icmp -j DROP                 # va antes que cualquier ACCEPT
iptables -A INPUT -p icmp --icmp-type echo-request -j DROP
iptables -A DOCKER-USER -p icmp -j DROP            # los contenedores no pasan por OUTPUT
netfilter-persistent save                           # guarda en /etc/iptables/rules.v4
```

El ICMP es un protocolo de capa 3 (número 1) y **no tiene puertos**: se filtra con `-p icmp` y, si se quiere afinar, por tipo (el ping es el `echo-request`, tipo 8).

### Parte 2: el router (`router.sh`)
Primero, el reenvío y los ajustes de ARP, porque dos tarjetas están en la misma red:

```bash
cat > /etc/sysctl.d/99-router.conf <<'EOF'
net.ipv4.ip_forward=1
net.ipv4.conf.all.arp_ignore=1
net.ipv4.conf.all.arp_announce=2
EOF
sysctl --system
```

Las reglas, por bloques (con variables en lugar de direcciones):

```bash
# 1. Sin ping a leia: primera regla de FORWARD
iptables -A FORWARD -d $Leia -p icmp --icmp-type echo-request -j DROP
# 2. Respuestas, ssh al router y ping al router
iptables -A INPUT   -m state --state ESTABLISHED,RELATED -j ACCEPT
iptables -A FORWARD -m state --state ESTABLISHED,RELATED -j ACCEPT
iptables -A INPUT -p tcp --dport 22 -j ACCEPT
# 3. LAN y DMZ salen a Internet
iptables -A FORWARD -i $Green  -o $Red -j ACCEPT
iptables -t nat -A POSTROUTING -s $LAN -o $Red -j SNAT --to-source $IP_RED
iptables -A FORWARD -i $Orange -o $Red -j ACCEPT
iptables -t nat -A POSTROUTING -s $DMZ -o $Red -j MASQUERADE
# 4. La LAN llega a la DMZ (al revés, solo las respuestas)
iptables -A FORWARD -i $Green -o $Orange -j ACCEPT
# 5. Desde fuera, solo cuatro DNAT (cada uno con su ACCEPT en FORWARD)
iptables -t nat -A PREROUTING -i $Red -p tcp --dport 2222 -j DNAT --to-destination $DevOps:22
iptables -t nat -A PREROUTING -i $Red -p tcp --dport 2200 -j DNAT --to-destination $Leia:22
iptables -t nat -A PREROUTING -i $Red -p tcp --dport 8880 -j DNAT --to-destination $Leia:80
iptables -t nat -A PREROUTING -i $Red -p tcp --dport 8888 -j DNAT --to-destination $DevOps:8888
# 6. Política cerrada y reglas guardadas
iptables -P INPUT DROP ; iptables -P FORWARD DROP
netfilter-persistent save
```

| Puerto de fuera | Destino | Para qué |
|---|---|---|
| 22 | el propio router | Administración |
| 2222 | DevOps, puerto 22 | ssh a la LAN |
| 2200 | leia, puerto 22 | ssh a la DMZ |
| 8880 | leia, puerto 80 | Web de la DMZ (Apache) |
| 8888 | DevOps, puerto 8888 | Web dockerizada (nginx + whoami) |

**SNAT frente a MASQUERADE.** Los dos cambian la IP de origen de lo que sale. `SNAT` necesita la IP de salida (`--to-source`) y es más eficiente si es fija; `MASQUERADE` la toma de la interfaz en cada paquete, así que sirve cuando la IP puede cambiar.

**El script detecta la IP de la WAN** al ejecutarse (`ip -4 -o addr show`), así que vale tanto en casa como en el aula, siempre que se vuelva a ejecutar tras cambiar de red.

### Analizar el tráfico
```bash
tcpdump -i ens38 -n icmp                       # LAN: origen = IP privada de DevOps
tcpdump -i ens33 -n icmp and host 8.8.8.8      # WAN: origen = IP del router (SNAT)
tcpdump -i ens39 -n port 80                    # DMZ: el destino ya es leia:80 (DNAT)
iptables -t nat -L POSTROUTING -n -v           # contadores de SNAT y MASQUERADE
traceroute -n 8.8.8.8
```

## Problemas y soluciones
- **Perder el SSH al cambiar las reglas de salida de OCI:** la regla antigua era «todos los protocolos». Primero añadí las dos nuevas (TCP y UDP) y después borré la antigua.
- **El ping de los contenedores no pasaba por `OUTPUT`:** el tráfico reenviado de Docker no usa esa cadena. Hizo falta una regla en `DOCKER-USER`, que Docker consulta antes que las suyas.
- **Dos tarjetas en la misma red:** sin ajustes, ambas respondían por las dos IP. Con `arp_ignore` y `arp_announce` cada una responde solo por la suya.
- **Una sola ruta por defecto:** la segunda tarjeta WAN no lleva puerta de enlace, para que no haya dos.
- **El SNAT lleva la IP fija:** al pasar de casa al aula hay que volver a ejecutar `router.sh`. El `MASQUERADE` de la DMZ no lo necesita.
- **Instalar `iptables-persistent` sin DNS:** el router no resolvía nombres y el guardado fallaba en silencio. La versión 1.2 del script comprueba el DNS antes y avisa si no se han guardado las reglas.
- **Qué se descarta primero:** el `DROP` del ping a leia tiene que ir **la primera** de `FORWARD`; si va después de un `ACCEPT` general, no se llega a evaluar.

## Cómo lo comprobé
- **Capa de OCI:** antes de abrir el 8888 la conexión da tiempo agotado; después, la web responde y `X-Real-Ip` muestra la IP del cliente.
- **Ping:** 100 % de pérdida en el servidor, desde un contenedor (`docker run --rm busybox ping ...`) y desde el exterior. Los contadores de la regla ICMP suben.
- **Salida:** `curl -sI https://example.com` devuelve 200.
- **Reinicio:** las tres políticas siguen en `DROP` y los contenedores vuelven a arrancar.
- **Router:** ssh por el 2222 y el 2200, `curl` a los puertos 8880 y 8888, y `ping` de DevOps a leia sin respuesta aunque su web sí responde.
- **NAT en directo:** con `tcpdump` en dos interfaces a la vez se ve el origen privado en la LAN y la IP del router en la WAN; con `iptraf-ng`, el DNAT del 2222 al 22.
- **Contadores:** `iptables -t nat -L -n -v` y `iptables -L FORWARD -n -v` muestran que cada regla ha recibido su tráfico.
- **Persistencia:** tras reiniciar el router siguen cargados los cuatro DNAT, existe `/etc/iptables/rules.v4` y `ip_forward` vale 1.

## Resultado
La parte 1 queda cerrada: la web se sirve en el 8888, el ping está prohibido y las reglas aguantan el reinicio. La parte 2 funciona en casa: la LAN y la DMZ salen a Internet, desde fuera solo se llega a los cuatro puertos con DNAT y leia no responde al ping. Está preparada la configuración de red del aula; falta probarla allí.

## Lo aprendido
- Un servicio en la nube se protege en **dos capas** independientes (Security List e `iptables`) y conviene probar cada una por separado.
- La política por defecto cerrada obliga a pensar qué hace falta de verdad: DNS, NTP, metadatos de la nube y el propio SSH.
- Docker **no pasa por `OUTPUT` ni por `INPUT`** para el tráfico de sus contenedores: para filtrarlos hay que usar `DOCKER-USER`.
- En un router, el orden de las reglas importa y el **estado de la conexión** (`ESTABLISHED,RELATED`) es lo que permite que las respuestas vuelvan.
- `tcpdump` en dos interfaces a la vez es la forma más clara de **ver** el NAT.

## Preguntas que pueden salir
- **¿Por qué dos capas, Security List e `iptables`?** Son independientes: la primera filtra en la red virtual antes de llegar al servidor; la segunda, en el propio sistema. Si una falla o se configura mal, la otra sigue protegiendo.
- **¿La Security List es con o sin estado?** Con estado (*stateful*) por defecto: si se permite la entrada, la respuesta sale sin otra regla.
- **¿Cómo se prohíbe el ping?** Se descarta el ICMP: `-p icmp -j DROP` en `OUTPUT` para el host y en `DOCKER-USER` para los contenedores. El ping es el tipo 8 (`echo-request`).
- **¿Por qué el ICMP no se filtra por puerto?** Porque es de capa 3 y no tiene puertos; se filtra por protocolo y, si hace falta, por tipo.
- **¿Qué es `DOCKER-USER`?** Una cadena que Docker consulta antes que las suyas y que no sobrescribe; es el sitio para las reglas propias sobre contenedores.
- **¿Qué hace `iptables-persistent`?** Guarda las reglas en `/etc/iptables/rules.v4` y las carga al arrancar; se guardan con `netfilter-persistent save`.
- **¿Qué significa política por defecto `DROP`?** Lo que ninguna regla permite se descarta. Por eso se configura con la política en `ACCEPT` y se cierra al final del script.
- **¿Para qué sirve `ip_forward`?** Para que el kernel reenvíe paquetes entre interfaces; sin él no hay router.
- **¿SNAT o MASQUERADE?** Los dos cambian la IP de origen. SNAT lleva una IP fija y es más eficiente; MASQUERADE la toma de la interfaz y sirve si cambia.
- **¿Y el DNAT?** Cambia la IP y el puerto de **destino** (en `PREROUTING`) para reenviar a una máquina interna. Necesita además una regla `ACCEPT` en `FORWARD`.
- **¿Qué es una DMZ?** Una red intermedia para servidores que se publican hacia fuera, separada de la LAN: si cae un servidor de la DMZ, la LAN sigue protegida.
- **¿Por qué la LAN llega a la DMZ y la DMZ no llega a la LAN?** Se permite `FORWARD` de la LAN a la DMZ; en sentido contrario solo pasan las respuestas (`ESTABLISHED,RELATED`).
- **¿Por qué `arp_ignore` y `arp_announce`?** Cuando dos tarjetas están en la misma red, evitan que cada una conteste por las IP de la otra.
- **¿Qué pasa con el SNAT si cambia la IP de la WAN?** Deja de traducir bien: hay que volver a ejecutar el script. El `MASQUERADE` no tiene ese problema.
- **¿Cómo compruebo que una regla se está usando?** Con los contadores: `iptables -L -n -v` y `iptables -t nat -L -n -v`.

## Fuentes
- [Netfilter: documentación de `iptables`](https://www.netfilter.org/documentation/)
- [Debian Wiki: iptables](https://wiki.debian.org/iptables)
- [Docker: filtrado de paquetes y cortafuegos (`DOCKER-USER`)](https://docs.docker.com/engine/network/packet-filtering-firewalls/)
- [Oracle Cloud: Security Lists](https://docs.oracle.com/en-us/iaas/Content/Network/Concepts/securitylists.htm)
- [tcpdump: manual](https://www.tcpdump.org/manpages/tcpdump.1.html)
