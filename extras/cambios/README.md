# Aplicar cambios sin reiniciar y hacerlos permanentes
<!-- etiquetas: systemd, sshd, red, ufw, firewalld, Docker -->

En casi todas las prácticas hay que cambiar una configuración y que se aplique sin reiniciar la máquina, y que además **sobreviva a un reinicio**. Esta tabla junta, servicio a servicio, cómo se aplica el cambio y dónde queda guardado.

| Qué se cambia | Cómo se aplica sin reiniciar la máquina | Dónde queda permanente |
|---|---|---|
| `sshd` | `sshd -t && systemctl restart ssh` (también vale `reload`) y `sshd -T \| grep -i opción` | `/etc/ssh/sshd_config.d/*.conf` |
| Red con `systemd-networkd` | `systemctl restart systemd-networkd` y `networkctl status ens33` | `/etc/systemd/network/10-*.network` |
| Red con NetworkManager | `nmcli con reload` y `nmcli con up perfil` | `/etc/NetworkManager/system-connections/*.nmconnection` |
| Red con `ifupdown` | `ifdown ens33; ifup ens33` | `/etc/network/interfaces` |
| Cambiar de perfil aula o casa | Un script propio, desde la consola de la máquina virtual | El perfil activo queda guardado |
| `ufw` | Cada regla es inmediata y permanente | `/etc/ufw/user.rules` |
| `firewalld` | `firewall-cmd --permanent ...` y `firewall-cmd --reload` | `/etc/firewalld/zones/public.xml` |
| Unidad de systemd nueva | `systemctl daemon-reload` y `systemctl enable --now unidad` | `/etc/systemd/system/` y el enlace en `multi-user.target.wants` |
| `rc.local` | `chmod 755`, `systemctl daemon-reload` y `systemctl start rc-local.service` | `/etc/rc.local` |
| `journald` persistente | `systemctl restart systemd-journald` y `journalctl --flush` | `/etc/systemd/journald.conf.d/persistente.conf` |
| `knockd` | `systemctl restart knockd` | `/etc/knockd.conf` |
| Tomcat y Guacamole | `systemctl restart tomcat10` | `/etc/guacamole/guacamole.properties` |
| `guacd` compilado | `systemctl daemon-reload` y `systemctl enable --now guacd` | `/etc/systemd/system/guacd.service` |
| Docker Compose | `docker compose up -d` solo recrea lo modificado; `--force-recreate servicio` fuerza uno | `docker-compose.yaml` y `.env` en `/stacks/proyecto` |
| Nombre del equipo | `hostnamectl set-hostname nombre` | `/etc/hostname` y `/etc/hosts` |
| Zona horaria | `timedatectl set-timezone Europe/Madrid` | Queda guardada |
| Parámetros del kernel | `sysctl -p` | `/etc/sysctl.conf` |
| Modo texto o gráfico | `systemctl set-default graphical.target` (el cambio se ve al arrancar) | Enlace `default.target` |
| Túnel SSH | `ssh -f -N alias` o `Start-Process ssh ... -WindowStyle Hidden` | `~/.ssh/config` |

## Reglas que se repiten
- **Validar antes de aplicar:** `sshd -t`, `systemd-analyze verify`, `nginx -t`, `apachectl configtest`. Un error de sintaxis puede dejarte sin servicio o sin acceso.
- **`daemon-reload` después de tocar una unidad,** y `enable` para que arranque con el sistema. `--now` hace las dos cosas a la vez: arrancar ya y en cada arranque.
- **`reload` frente a `restart`:** `reload` relee la configuración sin cortar las conexiones; `restart` para y arranca de nuevo.
- **Cambios de red:** mejor desde la consola de la máquina que por SSH, porque la sesión se puede cortar.
- **Con Docker, el contenedor no guarda nada:** los cambios en la configuración van en el `docker-compose.yaml` o en volúmenes, y se aplican con `up -d`.
