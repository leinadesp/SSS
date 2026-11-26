# P4. Exprimiendo SSH
<!-- etiquetas: SSH, sshd, port knocking, túneles, ufw -->

## Objetivo
Endurecer un servidor SSH opción a opción y practicar agente, `known_hosts`, port knocking y los tres tipos de túnel.

## Cómo funciona
Los cambios no van en `sshd_config`, sino en un fichero propio. En Debian el fichero principal empieza con `Include /etc/ssh/sshd_config.d/*.conf` y en sshd **vale la primera aparición** de cada opción, así que el `.d` manda y el original queda intacto.

```text
 /etc/ssh/sshd_config              ◀── no se toca
   └─ Include sshd_config.d/*.conf
         └─ 10-p4.conf             ◀── aquí van mis cambios (se leen primero)
```

Después de cada cambio:

```bash
sshd -t && systemctl restart ssh          # validar y aplicar
sshd -T | grep -i '^permitrootlogin '     # ver el valor que está en vigor
```

## Qué hice
1. **Endurecí `sshd`** punto por punto y probé cada uno de forma negativa (que lo prohibido falla).
2. Probé el **agente** (`ssh-agent`) y qué hace falta cuando cambia la clave de un servidor (`known_hosts`).
3. Cambié el puerto y fijé `ListenAddress` para que cada puerto escuche solo donde toca.
4. Configuré **port knocking** con `knockd`.
5. Probé los **tres túneles**: local, inverso y dinámico.

## Comandos y configuración clave
| Directiva | Qué hace | Cómo lo probé |
|---|---|---|
| `PermitRootLogin no` | Root no entra por SSH | Rechazado aunque escriba bien la clave |
| `PasswordAuthentication no` | Solo llave | `-o PubkeyAuthentication=no` falla sin pedir contraseña |
| `MaxAuthTries 4` | Máximo de intentos por conexión | Con 5 claves falsas: *Too many authentication failures* |
| `LoginGraceTime 30` | 30 s para autenticarse | Conexión cerrada tras esperar sin escribir la frase |
| `ClientAliveInterval 60` + `ClientAliveCountMax 5` | Cierra sesiones congeladas | `kill -STOP` al cliente |
| `AllowGroups sshusers` | Lista blanca por grupo | Un usuario fuera del grupo es rechazado con la contraseña correcta |
| `DenyUsers usuario@IP` | Bloquea a un usuario solo desde un origen | La misma llave deja de servir desde ese equipo |
| `Match Address 127.0.0.1,::1` | Reglas distintas en local | `sshd -T -C user=u,addr=IP,host=h` |
| `KexAlgorithms`, `Ciphers`, `MACs` | Solo algoritmos modernos | `ssh -v` y forzando uno antiguo |

- Los bloques **Match** van al final del fichero: lo que viene detrás de un Match pertenece a ese bloque.
- **Orden de evaluación:** `DenyUsers`, `AllowUsers`, `DenyGroups`, `AllowGroups`. Una denegación gana a la lista blanca.
- Con lista blanca, un usuario nuevo no tiene acceso hasta que se le da.
- `/etc/services` es solo una tabla informativa: lo que decide el puerto es `Port`.
- `ListenAddress` fija la IP en el fichero: al cambiar de red hay que actualizarla, o sshd no arranca.

El agente y `known_hosts`:

```bash
eval "$(ssh-agent -s)" ; ssh-add ; ssh-add -l      # frase una sola vez; listar las claves
ssh-add -t 3600                                    # la clave caduca en el agente a la hora
ssh-keygen -y -f ~/.ssh/clave > regenerada.pub     # la pública sale de la privada; al revés es imposible
ssh-keygen -R servidor                             # borrar la entrada antigua de known_hosts
```

Si se reinstala o clona un servidor, sale `REMOTE HOST IDENTIFICATION HAS CHANGED!`. Primero se comprueba la huella nueva por otro canal (la consola) y solo después se borra la antigua.

## Port knocking
El puerto 22 está cerrado en `ufw`. El demonio `knockd` vigila los paquetes SYN y, si una IP llama a la secuencia secreta en orden, abre el 22 solo para ella durante 30 segundos.

```ini
[abrirSSH]
  sequence      = PUERTO1,PUERTO2,PUERTO3
  seq_timeout   = 5
  tcpflags      = syn
  start_command = /usr/sbin/ufw insert 1 allow from %IP% to any port 22 proto tcp
  cmd_timeout   = 30
  stop_command  = /usr/sbin/ufw delete allow from %IP% to any port 22 proto tcp
```

```bash
knock -v IP_DEL_SERVIDOR PUERTO1 PUERTO2 PUERTO3 && ssh usuario@IP_DEL_SERVIDOR
```

- Funciona aunque los puertos de la secuencia estén cerrados, porque `knockd` captura los paquetes con libpcap **antes** de que el cortafuegos los descarte.
- Las conexiones abiertas dentro de los 30 s siguen vivas, porque `ufw` deja pasar las ya establecidas.
- Es **seguridad por ocultación**: la secuencia viaja en claro. Es una capa más, no sustituye a la llave.

## Túneles
```text
 Local  -L   PC ══════ túnel ══════▶ servidor ──▶ servicio solo local
 Inverso -R  servidor ◀═══ túnel ═══ PC            (el servidor entra en el cliente)
 Dinámico -D PC (proxy SOCKS 1080) ═══ túnel ═══▶ servidor ──▶ cualquier destino
```

| Túnel | Opción | Para qué |
|---|---|---|
| Local | `-L 4200:127.0.0.1:4200` | Llegar a un servicio que solo escucha en local, como una terminal web |
| Inverso | `-R 2200:localhost:22` | Que el servidor entre en el cliente |
| Dinámico | `-D 1080` | Proxy SOCKS: el tráfico sale desde el servidor |

## Problemas y soluciones
| Problema | Causa | Solución |
|---|---|---|
| sshd no arrancaba al cambiar de red | `ListenAddress` con una IP que la máquina ya no tiene | Actualizar la IP en el fichero |
| El puerto nuevo no respondía | El cortafuegos no lo permitía | Abrirlo en `ufw` antes de reiniciar sshd |
| Una terminal web seguía accesible con el SSH cerrado | No pasa por sshd, así que no le afecta nada de lo anterior | Limitarla a `127.0.0.1` y llegar con un túnel |
| `known_hosts` rompía la conexión | La clave del servidor cambió | `ssh-keygen -R` tras verificar la huella |

## Resultado
Un servidor SSH con el 22 cerrado que solo se abre con la secuencia correcta, con las medidas de endurecimiento comprobadas una a una y los tres túneles funcionando.

## Lo aprendido
- Cada medida se prueba de forma negativa: comprobar que lo prohibido falla.
- Cerrar un puerto no siempre basta: otro servicio puede seguir accesible por otra vía.
- Los túneles son la forma más sencilla de llegar a servicios sin exponerlos.
- Para cambiar el puerto o la IP de escucha hay que abrir el cortafuegos **antes**, o te quedas fuera.

## Fuentes
- [sshd_config (OpenSSH)](https://man.openbsd.org/sshd_config) · [knockd](https://linux.die.net/man/1/knockd) · [ssh-agent](https://man.openbsd.org/ssh-agent)
