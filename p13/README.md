# P13. Seguridad perimetral en OCI. Router Linux
<!-- etiquetas: iptables, Security List, OCI, Docker, nginx, router Linux, NAT, DNAT, SNAT, DMZ, VMware, tcpdump -->

> **Estado:** terminada. La parte 1 (OCI) y la parte 2 (router en VMware) funcionan, y el router se ha comprobado en el aula con la red del centro.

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
    I(("Internet")) --- GW["Router del aula"]
    subgraph CH["Chewaka · router Linux · Debian 13"]
        E33["ens33 · WAN1<br/>VMnet1 · puente Wi-Fi"]
        E37["ens37 · WAN2<br/>VMnet0 · puente cable"]
        FW["iptables<br/>SNAT · MASQUERADE · DNAT"]
        E38["ens38 · LAN<br/>VMnet10"]
        E39["ens39 · DMZ<br/>VMnet11"]
    end
    GW --- E33
    GW --- E37
    E33 --- FW
    E37 --- FW
    FW -->|"DNAT 2222 · 8888"| E38
    FW -->|"DNAT 2200 · 8880"| E39
    E38 --- DO["DevOps · LAN<br/>ssh 22 · Docker nginx + whoami 8888"]
    E39 --- LE["leia · DMZ<br/>ssh 22 · Apache 80"]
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
3. Script `router.sh`: filtrado, SNAT, MASQUERADE, cuatro DNAT por las **dos tarjetas WAN** (con ruta de vuelta propia para la segunda) y política cerrada, con las reglas guardadas.
4. DMZ con un servidor web (leia, Apache) y LAN con un equipo de trabajo (DevOps) que repite el stack `nginx-whoami` del punto anterior.
5. Pruebas: ssh por los puertos 2222 y 2200, webs por el 8880 y el 8888, y ping a leia bloqueado.
6. Análisis del tráfico con `tcpdump`, `iptraf-ng` y `traceroute`, y comprobación tras reiniciar el router.
7. Puesta en marcha en el aula: las dos tarjetas WAN en la red del centro, `router.sh` instalado en `/root` y pruebas desde un portátil Windows por **las dos IP** de la WAN.
8. Mejora de la web de la DMZ: una página dinámica de Apache con **SSI** que enseña los datos de la conexión (script `leia-web.sh`).
9. Estudio de lo que Docker crea solo al levantar el stack de DevOps: red propia, puente, interfaces `veth`, DNS interno y reglas de `iptables`, y qué pasa con `docker compose down` y `up -d`.
10. `router.sh` v1.4: solo añade comentarios, y el script queda explicado por pasos, sobre todo por qué empieza en `ACCEPT` y termina en `DROP`.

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

Las reglas, por bloques y con la numeración de los comentarios de la versión 1.4 (con variables en lugar de direcciones):

```bash
# 3. Reglas: sin ping a leia, primera regla de FORWARD
iptables -A FORWARD -d $Leia -p icmp --icmp-type echo-request -j DROP
# 3. Reglas: respuestas, ssh al router y ping al router
iptables -A INPUT   -m state --state ESTABLISHED,RELATED -j ACCEPT
iptables -A FORWARD -m state --state ESTABLISHED,RELATED -j ACCEPT
iptables -A INPUT -p tcp --dport 22 -j ACCEPT
# 3. Reglas: LAN y DMZ salen a Internet
iptables -A FORWARD -i $Green  -o $Red -j ACCEPT
iptables -t nat -A POSTROUTING -s $LAN -o $Red -j SNAT --to-source $IP_RED
iptables -A FORWARD -i $Orange -o $Red -j ACCEPT
iptables -t nat -A POSTROUTING -s $DMZ -o $Red -j MASQUERADE
# 3. Reglas: la LAN llega a la DMZ (al revés, solo las respuestas)
iptables -A FORWARD -i $Green -o $Orange -j ACCEPT
# 4. DNAT: desde fuera, solo cuatro, por las dos WAN (cada uno con su ACCEPT en FORWARD)
for WAN in $Red $Red2; do
  iptables -t nat -A PREROUTING -i $WAN -p tcp --dport 2222 -j DNAT --to-destination $DevOps:22
  iptables -t nat -A PREROUTING -i $WAN -p tcp --dport 2200 -j DNAT --to-destination $Leia:22
  iptables -t nat -A PREROUTING -i $WAN -p tcp --dport 8880 -j DNAT --to-destination $Leia:80
  iptables -t nat -A PREROUTING -i $WAN -p tcp --dport 8888 -j DNAT --to-destination $DevOps:8888
done
# 5. Cierre: política cerrada
iptables -P INPUT DROP ; iptables -P FORWARD DROP
# 6. Persistencia: reglas guardadas
netfilter-persistent save
```

Las dos WAN están en la misma red, así que la respuesta a una conexión que entra por la segunda tarjeta saldría por la primera (la de la puerta de enlace) con otra IP de origen y no llegaría. Para que salga por donde entró, el script **marca la conexión** y le da una **tabla de rutas propia**:

```bash
iptables -t mangle -A PREROUTING -i $Red2 -m conntrack --ctstate NEW -j CONNMARK --set-mark 124
iptables -t mangle -A PREROUTING -j CONNMARK --restore-mark
ip route replace $RED2_NET dev $Red2 src $IP_RED2 table 124
ip rule add from $IP_RED2 lookup 124
ip rule add fwmark 124 lookup 124
```

Las reglas de `iptables` se guardan con `netfilter-persistent`, pero las `ip rule` y la tabla 124 son volátiles: tras reiniciar hay que volver a ejecutar el script.

| Puerto de fuera (por cualquiera de las dos WAN) | Destino | Para qué |
|---|---|---|
| 22 | el propio router | Administración |
| 2222 | DevOps, puerto 22 | ssh a la LAN |
| 2200 | leia, puerto 22 | ssh a la DMZ |
| 8880 | leia, puerto 80 | Web de la DMZ (Apache) |
| 8888 | DevOps, puerto 8888 | Web dockerizada (nginx + whoami) |

**SNAT frente a MASQUERADE.** Los dos cambian la IP de origen de lo que sale. `SNAT` necesita la IP de salida (`--to-source`) y es más eficiente si es fija; `MASQUERADE` la toma de la interfaz en cada paquete, así que sirve cuando la IP puede cambiar.

**El script detecta la IP de la WAN** al ejecutarse (`ip -4 -o addr show`), así que vale tanto en casa como en el aula, siempre que se vuelva a ejecutar tras cambiar de red.

### `router.sh` paso a paso (v1.4)
El script se ejecuta de arriba abajo y el orden importa: las políticas empiezan abiertas, se crean las reglas y solo al final se cierra el cortafuegos. La versión 1.4 no cambia ninguna regla: solo añade comentarios que explican cada parte.

| Paso | Qué hace | Para qué sirve |
|---|---|---|
| 1. Limpieza | `iptables -F`, `-X`, `-Z` y vaciado de `nat` y `mangle` | Parte de cero; el script se puede ejecutar las veces que haga falta |
| 2. Políticas abiertas | `INPUT`, `OUTPUT` y `FORWARD` en `ACCEPT` | Es temporal: mientras se crean las reglas no se pierde la sesión ssh |
| 3. Reglas | Loopback, sin ping a leia, `ESTABLISHED,RELATED`, ssh y ping al router, SNAT, MASQUERADE y LAN hacia DMZ | Definen qué tráfico se permite; cada `ACCEPT` queda preparado |
| 4. DNAT | Los cuatro DNAT en las dos WAN, cada uno con su `ACCEPT` en `FORWARD` (y 4b, la ruta de vuelta de la segunda WAN) | Es la única entrada desde fuera |
| 5. Cierre | `INPUT` y `FORWARD` en `DROP`; `OUTPUT` en `ACCEPT` | Todo lo que no se ha permitido se descarta |
| 6. Persistencia | `netfilter-persistent save` y comprobación de `rules.v4` | Las reglas sobreviven al reinicio |

**Por qué empieza en `ACCEPT` y termina en `DROP`.** Las políticas abiertas del principio y el `ACCEPT` del puerto 22 no se contradicen, porque actúan en momentos distintos:

- Al principio, `iptables -F` borra las reglas. Si las políticas ya estuvieran en `DROP`, el router descartaría todo, incluida la sesión ssh con la que se ejecuta el script, y se perdería el acceso.
- En medio se crean las reglas. Con la política todavía en `ACCEPT`, la del puerto 22 no cambia nada: queda preparada.
- Al final, `INPUT` y `FORWARD` pasan a `DROP`. Desde ese momento, el `ACCEPT` del puerto 22 es lo que permite entrar por ssh. La sesión que ejecuta el script no se corta porque `ESTABLISHED,RELATED` deja pasar las conexiones que ya existen.

| Regla | Qué hace y por qué |
|---|---|
| Loopback (`-i lo`, `-o lo`) | Deja pasar el tráfico interno del propio router |
| `FORWARD`: `DROP` del `echo-request` hacia leia | Impide el ping a leia; va la primera porque se aplica la primera regla que coincide |
| `ESTABLISHED,RELATED` | Deja pasar las respuestas, así que basta con permitir el sentido de ida |
| `INPUT`: TCP 22 e ICMP `echo-request` | ssh al propio router (necesario cuando `INPUT` pasa a `DROP`) y ping al router para las pruebas |
| LAN y DMZ hacia la WAN | La LAN sale con SNAT (IP fija) y la DMZ con MASQUERADE (IP de la interfaz) |
| LAN hacia DMZ | La DMZ no puede iniciar conexiones hacia la LAN, solo responder |
| DNAT 2222, 2200, 8880 y 8888 | Publican ssh y webs de DevOps y leia, repetidos en las dos WAN |
| Tabla 124 y `CONNMARK` | La respuesta de una conexión que entra por la segunda WAN sale por la misma tarjeta |
| `-P INPUT DROP` y `-P FORWARD DROP` | Cierran el cortafuegos |
| `netfilter-persistent save` | Guarda las reglas en `/etc/iptables/rules.v4` |

### Página dinámica en la DMZ con SSI
**SSI** (*Server Side Includes*) permite que Apache sustituya directivas dentro de un HTML al servirlo. Se activa el módulo y se habilita para los `.shtml`:

```bash
a2enmod include
cat > /etc/apache2/conf-available/ssi.conf <<'EOF'
ServerName leia
<Directory /var/www/html>
  Options +Includes
  AddType text/html .shtml
  AddOutputFilter INCLUDES .shtml
  DirectoryIndex index.shtml index.html
</Directory>
EOF
a2enconf ssi
apache2ctl configtest && systemctl reload apache2
```

En `index.shtml`, las directivas se escriben como comentarios HTML y Apache las rellena:

```html
<!--#config timefmt="%d-%m-%Y %H:%M:%S" -->
IP del servidor:  <!--#echo var="SERVER_ADDR" -->
IP del cliente:   <!--#echo var="REMOTE_ADDR" -->
Fecha y hora:     <!--#echo var="DATE_LOCAL" -->
```

La IP del cliente que se ve es la del equipo desde el que se pide, no la del router, porque el DNAT solo cambia el destino y mantiene el origen.

### Qué crea Docker automáticamente (ejercicio 2.4)
Al levantar el stack `nginx-whoami` en DevOps, Docker crea solo lo necesario para que el servicio sea accesible: una red propia, un puente con su subred, una interfaz virtual por contenedor, un DNS interno y reglas de `iptables`. Se comprueba cada elemento (las direcciones de Docker se muestran como `172.X.0.0/16`):

```bash
cd /stacks/nginx-whoami
docker ps                                          # nginx-whoami publica 8888->80; whoami solo expone el 80
docker network ls                                  # aparece nginx-whoami_default (tipo bridge)
docker network inspect nginx-whoami_default | head -40   # subred 172.X.0.0/16, puerta de enlace y la IP de cada contenedor
ip -br a                                           # puente br-IDENTIFICADOR con la IP de la puerta de enlace, y un veth por contenedor
iptables -t nat -L DOCKER -n                       # DNAT automático: puerto 8888 -> IP del contenedor nginx:80
iptables -t nat -L POSTROUTING -n                  # un MASQUERADE por cada subred de Docker
docker exec nginx-whoami getent hosts whoami       # el DNS interno resuelve el nombre del contenedor
```

| Elemento | Qué crea Docker | Cómo se ve |
|---|---|---|
| Red | Una red `bridge` por proyecto, con el nombre del proyecto y el sufijo `_default` | `docker network ls` |
| Subred y IPs | Una subred `172.X.0.0/16`; la primera IP es la puerta de enlace y cada contenedor recibe otra | `docker network inspect` |
| Puente e interfaces | Un puente `br-IDENTIFICADOR` y una interfaz `veth` por contenedor que lo une al puente | `ip -br a` |
| Publicación del puerto | Un `DNAT` en la cadena `DOCKER` de la tabla `nat` | `iptables -t nat -L DOCKER -n` |
| Salida a Internet | Un `MASQUERADE` por subred en `POSTROUTING` | `iptables -t nat -L POSTROUTING -n` |
| DNS interno | Cada red propia resuelve los contenedores por su nombre | `docker exec ... getent hosts whoami` |

Por eso `proxy_pass http://whoami:80` funciona sin escribir ninguna IP. Y una petición desde fuera pasa por **dos DNAT**: el del router, que la lleva a DevOps:8888, y el de Docker, que la lleva al contenedor nginx.

**Qué pasa al parar y levantar el stack.** `docker compose down` elimina los contenedores y también la red del proyecto, y desaparecen el puente y las interfaces `veth`. `docker compose up -d` vuelve a crear la red, el puente (con **otro identificador**) y las interfaces. `docker0`, la red por defecto, aparece caída si no tiene contenedores.

### Analizar el tráfico
```bash
tcpdump -i ens38 -n icmp                       # LAN: origen = IP privada de DevOps
tcpdump -i ens33 -n icmp and host 8.8.8.8      # WAN: origen = IP del router (SNAT)
tcpdump -i ens39 -n port 80                    # DMZ: el destino ya es leia:80 (DNAT)
iptables -t nat -L POSTROUTING -n -v           # contadores de SNAT y MASQUERADE
traceroute -n 8.8.8.8
```

## Definiciones: NAT, iptables y términos de la práctica

### Conceptos

| Término | Qué es |
|---|---|
| NAT | Traducción de direcciones de red: un router cambia la IP de origen o de destino de un paquete al pasar. Sirve para que una red privada salga a Internet y para publicar un servicio interno |
| PAT (NAPT) | NAT que además traduce el **puerto**. Permite que muchos equipos compartan una sola IP exterior: cada conexión se distingue por su puerto. En Linux, SNAT y MASQUERADE ya lo hacen cuando hace falta |
| SNAT (NAT de origen) | Cambia la IP de **origen** de lo que sale. Va en `POSTROUTING` y hay que indicar la IP de salida con `--to-source`. Es la opción si la IP es fija |
| MASQUERADE | Un SNAT que toma la IP de la interfaz de salida en cada paquete. Sirve si la IP puede cambiar (DHCP); a cambio, es algo menos eficiente |
| DNAT (NAT de destino) | Cambia la IP y el puerto de **destino**. Va en `PREROUTING` y se indica con `--to-destination`. Es lo que permite publicar un servicio interno |
| Port forwarding (reenvío de puertos) | Publicar un puerto de la IP exterior hacia un equipo y puerto internos. En Linux se hace con DNAT (y su `ACCEPT` en `FORWARD`). En la práctica: el 2222 de fuera va al 22 de DevOps |
| LAN, WAN y DMZ | LAN: red interna de confianza. WAN: red exterior. DMZ: red intermedia para servidores que se publican hacia fuera, separada de la LAN |
| Router y `ip_forward` | Un router reenvía paquetes entre redes. En Linux hay que activar `net.ipv4.ip_forward=1`; sin eso el kernel descarta lo que no es para él |
| Cortafuegos con estado | Recuerda las conexiones (`conntrack`). Estados: `NEW` (primer paquete), `ESTABLISHED` (ya en marcha), `RELATED` (relacionada con otra) e `INVALID` (no encaja). Permite aceptar las respuestas sin abrir puertos de entrada |
| SSI | Server Side Includes: directivas dentro de un HTML que Apache sustituye al servirlo, con el módulo `mod_include`. Se usa en ficheros `.shtml` |
| Política por defecto | Qué se hace con lo que ninguna regla trata. Con `DROP` todo está cerrado salvo lo que se permite expresamente |
| ICMP y `echo-request` | ICMP es el protocolo de control (capa 3, sin puertos). El ping es un `echo-request` (tipo 8) y su respuesta, un `echo-reply` |

### Tablas y cadenas

| Dónde | Qué es |
|---|---|
| Tabla `filter` | La de por defecto: decide si el paquete pasa. Cadenas `INPUT`, `OUTPUT` y `FORWARD` |
| Tabla `nat` | Traducción de direcciones. Cadenas `PREROUTING`, `POSTROUTING` y `OUTPUT`. Solo se consulta con el primer paquete de cada conexión; el resto se traduce solo |
| Tabla `mangle` | Modifica o marca paquetes. Aquí se usa `CONNMARK` para marcar conexiones |
| `PREROUTING` | Nada más llegar el paquete, antes de decidir por dónde va. Aquí va el DNAT |
| `INPUT` | Paquetes dirigidos al propio router |
| `FORWARD` | Paquetes que atraviesan el router de una red a otra |
| `OUTPUT` | Paquetes que genera el propio router |
| `POSTROUTING` | Justo antes de salir. Aquí van SNAT y MASQUERADE |

**Orden que sigue un paquete.** Entra por una interfaz y pasa por `PREROUTING` (aquí se aplica el DNAT). Después el kernel decide: si va dirigido al router, pasa por `INPUT`; si va a otra red, por `FORWARD`. Los que salen del router pasan por `OUTPUT`. Al final, todos los que salen pasan por `POSTROUTING` (aquí se aplican SNAT y MASQUERADE). En cada cadena, las reglas se evalúan **en orden** y gana la primera que coincide; si ninguna coincide, se aplica la política.

### Destinos (`-j`)

| Destino | Qué hace |
|---|---|
| `ACCEPT` | Deja pasar el paquete |
| `DROP` | Lo descarta **sin avisar**: el cliente se queda esperando hasta que se agota el tiempo |
| `REJECT` | Lo descarta y **avisa** al origen (por ejemplo, con un error de puerto inaccesible) |
| `RETURN` | Sale de la cadena actual y sigue en la que la llamó |
| `LOG` | Escribe el paquete en el registro y sigue con la siguiente regla |
| `DNAT`, `SNAT`, `MASQUERADE` | Traducen direcciones (tabla `nat`) |
| `CONNMARK` | Marca la conexión para usarla después, por ejemplo con `ip rule` |

Sobre `DROP` frente a `REJECT`: `DROP` no contesta, por lo que el ping bloqueado se ve como «tiempo de espera agotado», no como un error inmediato.

### Opciones de `iptables`

| Opción | Qué hace |
|---|---|
| `-A cadena` | Añade la regla **al final** de la cadena |
| `-I cadena [n]` | Inserta la regla en la posición `n` (la primera si no se indica) |
| `-D cadena` | Borra una regla, por su número o por su contenido |
| `-F` | *Flush*: vacía **todas las reglas** de la cadena o de la tabla. No cambia las políticas ni borra cadenas. Por defecto actúa sobre `filter`; para `nat` o `mangle` hay que indicar `-t nat -F` o `-t mangle -F` |
| `-X` | Borra las cadenas propias (las que se crean con `-N`), que deben estar vacías |
| `-Z` | Pone a cero los contadores de paquetes y bytes |
| `-N cadena` | Crea una cadena propia (como `DOCKER-USER`) |
| `-P cadena política` | Fija la política por defecto de la cadena (`-P INPUT DROP`) |
| `-L` | Lista las reglas. Con `-n` no resuelve nombres (más rápido), con `-v` muestra contadores e interfaces y con `--line-numbers` numera las reglas |
| `-S` | Muestra las reglas escritas como comandos (`iptables -S`) |
| `-t tabla` | Elige la tabla: `filter` (por defecto), `nat` o `mangle` |
| `-s` y `-d` | Origen y destino (IP o red, como `192.168.X.0/24`) |
| `-i` y `-o` | Interfaz de entrada y de salida |
| `-p` | Protocolo: `tcp`, `udp` o `icmp` |
| `--dport` y `--sport` | Puerto de destino y de origen (con `-p tcp` o `-p udp`) |
| `--icmp-type` | Tipo de ICMP (por ejemplo, `echo-request`) |
| `-m módulo` | Carga una extensión: `state` o `conntrack` (estado), `multiport` (varios puertos) |
| `--state` y `--ctstate` | Estados de la conexión: `NEW`, `ESTABLISHED`, `RELATED`, `INVALID` |
| `-j destino` | Qué hacer con el paquete (*jump*): `ACCEPT`, `DROP`, `DNAT`... |
| `!` | Niega la condición que le sigue |

### Guardar y rutas

| Comando | Para qué |
|---|---|
| `iptables-save` y `iptables-restore` | Vuelcan las reglas a un fichero y las cargan desde él |
| `netfilter-persistent save` | Guarda las reglas en `/etc/iptables/rules.v4` (paquete `iptables-persistent`) para que se carguen al arrancar |
| `ip rule` y `ip route` | Reglas de política de rutas y tablas de rutas. Con ellas, la tabla 124 devuelve las respuestas por ens37 |

## Problemas y soluciones
- **Perder el SSH al cambiar las reglas de salida de OCI:** la regla antigua era «todos los protocolos». Primero añadí las dos nuevas (TCP y UDP) y después borré la antigua.
- **El ping de los contenedores no pasaba por `OUTPUT`:** el tráfico reenviado de Docker no usa esa cadena. Hizo falta una regla en `DOCKER-USER`, que Docker consulta antes que las suyas.
- **Dos tarjetas en la misma red:** sin ajustes, ambas respondían por las dos IP. Con `arp_ignore` y `arp_announce` cada una responde solo por la suya.
- **Respuestas por otra tarjeta:** con DNAT también en la segunda WAN, la respuesta salía por la primera. La marca `CONNMARK` y la tabla de rutas 124 la devuelven por la tarjeta por la que entró.
- **`SERVER_PORT` devolvía el 8880:** Apache lo toma de la cabecera `Host` que envía el cliente, que lleva el puerto publicado en el router. En la página de la DMZ el puerto se escribió fijo (80).
- **Aviso AH00558 de Apache:** desaparece añadiendo `ServerName` a la configuración.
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
- **En el aula, por las dos IP de la WAN:** ssh al 2222 (entra en DevOps) y al 2200 (entra en la DMZ), webs por el 8880 y el 8888, con `curl` y con el navegador. En la respuesta de `whoami`, `Host` es la IP usada y `X-Real-Ip` es la del equipo cliente.
- **Ruta de vuelta:** `ip rule` muestra las reglas de la tabla 124 (marca y origen) e `ip route show table 124`, que la respuesta de la segunda tarjeta sale por esa misma tarjeta.
- **Contadores de los DNAT:** `iptables -t nat -L PREROUTING -n -v` muestra conexiones en los ocho DNAT, cuatro por cada WAN.
- **Salida a Internet desde la LAN:** `ping` y `curl -sI` a un servidor externo responden.
- **Página de la DMZ:** `curl` local y desde fuera por el 8880 enseña la IP del cliente y la fecha.
- **Persistencia:** tras reiniciar el router siguen cargados los cuatro DNAT, existe `/etc/iptables/rules.v4` y `ip_forward` vale 1.
- **Docker en DevOps:** con `docker compose down` desaparecen la red, el puente y los `veth`; con `up -d` se crean de nuevo, con otro identificador de puente. `ip -br a` e `iptables -t nat -L DOCKER -n` lo muestran.

## Resultado
La parte 1 queda cerrada: la web se sirve en el 8888, el ping está prohibido y las reglas aguantan el reinicio. La parte 2 funciona en casa y en el aula: la LAN y la DMZ salen a Internet, desde fuera solo se llega a los cuatro puertos con DNAT, por las dos IP de la WAN, y la DMZ no responde al ping. La web de la DMZ muestra los datos de la conexión con SSI.

## Lo aprendido
- Un servicio en la nube se protege en **dos capas** independientes (Security List e `iptables`) y conviene probar cada una por separado.
- La política por defecto cerrada obliga a pensar qué hace falta de verdad: DNS, NTP, metadatos de la nube y el propio SSH.
- Docker **no pasa por `OUTPUT` ni por `INPUT`** para el tráfico de sus contenedores: para filtrarlos hay que usar `DOCKER-USER`.
- En un router, el orden de las reglas importa y el **estado de la conexión** (`ESTABLISHED,RELATED`) es lo que permite que las respuestas vuelvan.
- `tcpdump` en dos interfaces a la vez es la forma más clara de **ver** el NAT.
- Docker crea por su cuenta red, puente, DNS interno y reglas de `iptables`: conviene saber dónde mirarlas para no pisarlas.
- En un script de cortafuegos, las políticas se dejan abiertas mientras se configura y se cierran al final, para no perder la sesión ssh.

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
- **¿Para qué sirven `CONNMARK` y la tabla de rutas 124?** Cuando dos tarjetas están en la misma red, la respuesta de una conexión que entra por la segunda saldría por la de la puerta de enlace. Se marca la conexión y las `ip rule` mandan lo marcado a una tabla que sale por la segunda tarjeta.
- **¿Qué es SSI y cómo se activa?** Server Side Includes: Apache sustituye directivas del HTML (`<!--#echo var="REMOTE_ADDR" -->`) al servir un `.shtml`. Se activa con `a2enmod include`, `Options +Includes` y `AddOutputFilter INCLUDES .shtml`.
- **¿Por qué la IP del cliente es la del equipo y no la del router?** Porque el DNAT cambia solo el destino; el origen se mantiene.
- **¿Y el DNAT?** Cambia la IP y el puerto de **destino** (en `PREROUTING`) para reenviar a una máquina interna. Necesita además una regla `ACCEPT` en `FORWARD`.
- **¿Qué es una DMZ?** Una red intermedia para servidores que se publican hacia fuera, separada de la LAN: si cae un servidor de la DMZ, la LAN sigue protegida.
- **¿Por qué la LAN llega a la DMZ y la DMZ no llega a la LAN?** Se permite `FORWARD` de la LAN a la DMZ; en sentido contrario solo pasan las respuestas (`ESTABLISHED,RELATED`).
- **¿Por qué `arp_ignore` y `arp_announce`?** Cuando dos tarjetas están en la misma red, evitan que cada una conteste por las IP de la otra.
- **¿Qué pasa con el SNAT si cambia la IP de la WAN?** Deja de traducir bien: hay que volver a ejecutar el script. El `MASQUERADE` no tiene ese problema.
- **¿Por qué `router.sh` empieza en `ACCEPT` y termina en `DROP`?** Porque tras `-F` no queda ninguna regla: con la política en `DROP` se cortaría la sesión ssh. Se crean las reglas con la política abierta y al final se cierra; desde ahí, solo pasa lo que tiene un `ACCEPT`.
- **¿Qué crea Docker al levantar un stack con Compose?** Una red `bridge` propia (`<proyecto>_default`), un puente con su subred, un `veth` por contenedor, un DNS interno y reglas de `iptables` (DNAT para publicar puertos y MASQUERADE para la salida).
- **¿Cómo resuelve nginx el nombre `whoami`?** Con el DNS interno de la red de Docker, que resuelve los contenedores por su nombre.
- **¿Qué pasa con la red de Docker al hacer `docker compose down`?** Se eliminan los contenedores y la red del proyecto, con su puente y sus `veth`. Con `up -d` se crean otra vez, con otro identificador de puente.
- **¿Por qué una petición pasa por dos DNAT?** El del router (Chewaka) la lleva a DevOps:8888 y el de Docker la lleva al contenedor nginx.
- **¿Cómo compruebo que una regla se está usando?** Con los contadores: `iptables -L -n -v` y `iptables -t nat -L -n -v`.

## Fuentes
- [Netfilter: documentación de `iptables`](https://www.netfilter.org/documentation/)
- [Debian Wiki: iptables](https://wiki.debian.org/iptables)
- [Docker: filtrado de paquetes y cortafuegos (`DOCKER-USER`)](https://docs.docker.com/engine/network/packet-filtering-firewalls/)
- [Oracle Cloud: Security Lists](https://docs.oracle.com/en-us/iaas/Content/Network/Concepts/securitylists.htm)
- [tcpdump: manual](https://www.tcpdump.org/manpages/tcpdump.1.html)
- [Apache: `mod_include` (SSI)](https://httpd.apache.org/docs/2.4/mod/mod_include.html)
- [Apache: introducción a SSI](https://httpd.apache.org/docs/2.4/howto/ssi.html)
