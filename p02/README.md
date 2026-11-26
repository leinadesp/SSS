# P2. Configuración de red

## Objetivo
Repasar la red en Linux con dos máquinas de familias distintas (Debian y Rocky), configurarla de forma temporal y permanente, y poner un cortafuegos.

## Qué hice
- Configuré la red **a mano y de forma volátil** con la suite `ip` (se pierde al reiniciar).
- La dejé **persistente** con el gestor de cada máquina: `systemd-networkd` en Debian, `NetworkManager` en Rocky Linux 10 (cada perfil es un fichero en `system-connections`).
- Preparé dos perfiles por máquina, **aula** (IP fija) y **casa**, y un script para cambiar entre ellos.
- Usé plantillas de máquina virtual «limpias» y clones completos para no repetir instalaciones.
- Puse un cortafuegos en cada una: **ufw** en Debian y **firewalld** en Rocky.
- Opcional: convertí un servidor en escritorio.

## Comandos y conceptos clave
```
ip addr add 192.168.X.X/24 dev ens33     # volátil
ip route add default via 192.168.X.1
nmcli connection modify "perfil" ipv4.method manual ipv4.addresses 192.168.X.X/24 ipv4.gateway 192.168.X.1
networkctl status ens33 ; resolvectl status
ufw default deny incoming ; ufw allow 22/tcp ; ufw enable
firewall-cmd --permanent --add-port=8080/tcp ; firewall-cmd --reload
```

| | ufw | firewalld |
|---|---|---|
| Modelo | Reglas simples de permitir o denegar | Zonas con servicios y puertos |
| Puerto cerrado | DROP: el cliente espera al timeout | REJECT: error inmediato |
| Cambios | Inmediatos y permanentes | En memoria o `--permanent` y `--reload` |

- Con NetworkManager activo, un `ip addr flush` provoca que vuelva a pedir IP por DHCP. Hay que marcar la tarjeta como no gestionada antes de probar a mano.
- `netstat` e `ifconfig` son del paquete obsoleto `net-tools`. Se sustituyen por `ss` e `ip`.
- El cambio de perfil de red se lanza desde la consola de la máquina virtual, no por SSH, porque la conexión se cortaría.

## Resultado
Dos máquinas con red persistente y dos perfiles intercambiables, y un cortafuegos que bloquea un servicio de prueba (`python3 -m http.server`) hasta que se abre su puerto.

## Lo aprendido
- Cada distribución guarda la red en un sitio distinto, y conviene saber cuál usa antes de tocar nada.
- Un cortafuegos se prueba siempre con un servicio real: primero cerrado y luego abierto.
- Antes de activar ufw hay que permitir el SSH, o te quedas fuera.

## Fuentes
- [Documentación de ufw (Ubuntu)](https://help.ubuntu.com/community/UFW) · [firewalld](https://firewalld.org/documentation/) · [NetworkManager](https://networkmanager.dev/docs/)
