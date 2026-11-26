# P2. Configuración de red
<!-- etiquetas: ip, systemd-networkd, NetworkManager, ufw, firewalld -->

## Objetivo
Repasar la red en Linux con dos máquinas de familias distintas (Debian y Rocky), configurarla de forma temporal y permanente, y poner un cortafuegos en cada una.

## Cómo funciona
Hay dos formas de configurar la red, y hay que saber cuál se está usando:

```mermaid
flowchart TB
    V["Volátil<br/>suite ip"] --> P0["Se pierde<br/>al reiniciar"]
    subgraph PER["Persistente: lo guarda el gestor de red de cada máquina"]
        D1["Debian server<br/>ifupdown"] --> F1["/etc/network/interfaces"]
        D2["Debian<br/>systemd-networkd"] --> F2["/etc/systemd/network/*.network"]
        R1["Rocky 10<br/>NetworkManager"] --> F3["system-connections/*.nmconnection"]
        U1["Ubuntu server<br/>Netplan"] --> F4["/etc/netplan/*.yaml"]
    end
```

Cada distribución guarda la red en un sitio distinto. Antes de tocar nada, se mira qué gestor está activo.

## Qué hice
1. Configuré la red **a mano y de forma volátil** con la suite `ip`: IP, ruta por defecto y DNS.
2. La dejé **persistente** con el gestor de cada máquina: `systemd-networkd` en Debian y `NetworkManager` en Rocky Linux 10.
3. Preparé dos perfiles por máquina, **aula** (IP fija) y **casa**, y un script que detecta el gestor y cambia de uno a otro.
4. Usé plantillas de máquina virtual «limpias» y clones completos, con un script que cambia nombre, IP, claves SSH y `machine-id` del clon.
5. Puse un cortafuegos en cada máquina: **ufw** en Debian y **firewalld** en Rocky. Probé ambos con un servidor web de prueba, primero con el puerto cerrado y luego abierto.
6. Opcional: convertí un servidor Rocky en escritorio.

## Comandos y configuración clave
Red volátil:

```bash
ip link set ens33 up
ip addr add 192.168.X.X/24 dev ens33
ip route add default via 192.168.X.1 dev ens33
echo "nameserver 8.8.8.8" > /etc/resolv.conf
ip a show ens33 ; ip route ; ping -c 3 google.com
```

Red persistente con `systemd-networkd` (fichero `10-aula.network`):

```text
[Match]
Name=ens33

[Network]
Address=192.168.X.X/24
Gateway=192.168.X.1
DNS=8.8.8.8
DNS=1.1.1.1
```

```bash
systemctl restart systemd-networkd systemd-resolved
networkctl status ens33 ; resolvectl status      # qué perfil se aplica y qué DNS se usa
```

Red persistente con NetworkManager:

```bash
nmcli connection modify "perfil" ipv4.method manual ipv4.addresses 192.168.X.X/24 \
      ipv4.gateway 192.168.X.1 ipv4.dns "1.1.1.1 8.8.8.8" ipv4.ignore-auto-dns yes
nmcli connection down "perfil" && nmcli connection up "perfil"
```

Cortafuegos, con el mismo ejemplo en los dos:

```bash
# ufw (Debian)
ufw default deny incoming ; ufw default allow outgoing
ufw allow 22/tcp                 # ANTES de activarlo, o se pierde la sesión SSH
ufw enable ; ufw status numbered
ufw allow from 192.168.X.X to any port 22 proto tcp     # solo desde una IP

# firewalld (Rocky)
firewall-cmd --list-all
firewall-cmd --permanent --add-port=8080/tcp ; firewall-cmd --reload
```

| | ufw | firewalld |
|---|---|---|
| De serie | Instalado pero inactivo | Instalado y activo |
| Modelo | Reglas simples de permitir o denegar | Zonas, cada una con servicios y puertos |
| Puerto cerrado | DROP: el cliente espera hasta el timeout | REJECT: error inmediato |
| Cambios | Inmediatos y permanentes | En memoria, o `--permanent` y `--reload` |

Los dos acaban generando reglas de `nftables` en el kernel.

## Problemas y soluciones
| Problema | Causa | Solución |
|---|---|---|
| Tras `ip addr flush` la tarjeta tenía dos IP | NetworkManager volvía a pedir DHCP | `nmcli dev set ens160 managed no` antes de probar a mano |
| No existía `ifcfg-*` en Rocky 10 | Ya no se usa: cada perfil es un *keyfile* en `system-connections` (permisos 600) | Editar con `nmcli` o con el fichero `.nmconnection` |
| `resolv.conf` se sobrescribía | Era un enlace simbólico gestionado por el sistema | Borrar el enlace, crear un fichero real y fijarlo con `chattr +i` |
| Un clon no arrancaba SSH en Rocky | SELinux no dejaba leer las claves nuevas | `restorecon` en el script de preparación |
| Se cortaba la conexión al cambiar de perfil | El cambio de IP mata la sesión SSH | Lanzar el script desde la consola de la máquina virtual |

## Cómo lo comprobé
- `ip a`, `ip r` y `resolvectl status` tras cada cambio, y un `ping` por nombre para confirmar el DNS.
- Reiniciar la máquina para comprobar que la configuración **persistente** sigue ahí y la volátil no.
- Cortafuegos: `python3 -m http.server 8080` en una máquina y `curl` desde la otra, con el puerto cerrado (falla) y abierto (responde).

## Resultado
Dos máquinas con red persistente y dos perfiles intercambiables con un solo comando, y un cortafuegos que bloquea el servicio de prueba hasta que se abre su puerto.

## Lo aprendido
- Conviene saber qué gestor de red usa cada máquina antes de tocar nada.
- `netstat` e `ifconfig` son del paquete obsoleto `net-tools`; se sustituyen por `ss` e `ip`.
- Un cortafuegos se prueba siempre con un servicio real, y antes de activar ufw se permite el SSH.
- Con plantillas y clones se evita repetir instalaciones, pero cada clon necesita identidad propia.

## Otras pruebas del repaso
- **`sudo` de dos formas:** `usermod -aG sudo usuario` o un fichero en `/etc/sudoers.d/`.
- **Hora:** `timedatectl set-timezone Asia/Tokyo` y de vuelta a `Europe/Madrid`; `timedatectl` para comprobar.
- **Logs:** `tail -n 15 /var/log/dpkg.log` (`-f` para seguirlo en vivo).
- **Búsqueda:** `which`, `find /etc -name "resolv.conf"`, `dpkg -s sudo`, `apt list --installed | grep -i x`.
- **Diagnóstico de red:** `traceroute`, `tcpdump -i ens33 -c 5 -w captura.pcap`, `nmap -sV`, `iftop`, `dig +short`, `ethtool`, `ip route get destino`.
- **Actualizar Debian 12 a 13:** cambiar `bookworm` por `trixie` en `sources.list`, `apt update && apt full-upgrade -y` y reiniciar.
- **Servidor a escritorio:** `dnf groupinstall "Server with GUI"` y `systemctl set-default graphical.target`. Antes, una instantánea para poder volver.

## Preguntas que pueden salir
| Pregunta | Respuesta corta |
|---|---|
| ¿Qué diferencia hay entre configuración volátil y persistente? | La volátil (`ip`) vive en memoria y se pierde al reiniciar. La persistente se guarda en ficheros del gestor de red. |
| ¿Qué gestor de red usa cada máquina? | Debian server: `ifupdown`. Debian con `systemd-networkd`. Rocky y los escritorios: `NetworkManager`. Ubuntu server: Netplan. |
| ¿Por qué ufw hace DROP y firewalld REJECT? | Con DROP el cliente espera hasta el *timeout*; con REJECT recibe un error inmediato. |
| ¿Qué se usa en lugar de `ifconfig` y `netstat`? | `ip` y `ss`. Los otros son del paquete obsoleto `net-tools`. |
| ¿Para qué sirven `/etc/hostname` y `/etc/hosts`? | El primero guarda el nombre del equipo; el segundo es la tabla local de resolución de nombres. |
| ¿Qué decide si un sistema arranca en texto o en gráfico? | El *target* de systemd: `multi-user.target` es texto y `graphical.target` añade el escritorio. |
| ¿Por qué un clon completo y no uno enlazado? | Para que la máquina sea independiente de la plantilla y se pueda mover sola. |
| ¿Para qué sirve `/etc/services`? | Es una tabla informativa nombre a puerto. No decide en qué puerto escucha un servicio. |

## Fuentes
- [ufw (Ubuntu)](https://help.ubuntu.com/community/UFW) · [firewalld](https://firewalld.org/documentation/) · [NetworkManager](https://networkmanager.dev/docs/) · [systemd-networkd](https://www.freedesktop.org/software/systemd/man/latest/systemd.network.html)
