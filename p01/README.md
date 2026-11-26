# P1. Llaves SSH
<!-- etiquetas: SSH, RSA, Debian, PostgreSQL -->

## Objetivo
Preparar un servidor Linux al que solo se pueda entrar por SSH con llave, sin contraseña, y dejar instalado PostgreSQL en local.

## Cómo funciona
Con llaves, la contraseña no viaja nunca. El servidor guarda la parte **pública** de la llave y el usuario demuestra que tiene la **privada** firmando un reto.

```text
  PC del usuario                               Servidor Debian
 ┌────────────────────┐                       ┌───────────────────────────┐
 │ llave PRIVADA      │  1. «soy el usuario»  │ ~/.ssh/authorized_keys    │
 │ (no sale del PC)   │ ────────────────────▶ │ (llaves PÚBLICAS)         │
 │                    │  2. reto aleatorio    │                           │
 │ firma el reto      │ ◀──────────────────── │ comprueba la firma con    │
 │                    │  3. firma             │ la pública                │
 │                    │ ────────────────────▶ │ y deja entrar             │
 └────────────────────┘                       └───────────────────────────┘
```

Si alguien roba el servidor o su disco, solo se lleva llaves públicas, que no sirven para entrar.

## Qué hice
1. Creé una máquina virtual **Debian 13** (sin escritorio) en VMware, con la red en modo puente a la Wi-Fi del aula. Allí no hay DHCP, así que le puse **IP fija** en `/etc/network/interfaces`.
2. Arreglé `sources.list`, que solo tenía la línea del DVD, y actualicé el sistema.
3. Instalé el servidor SSH y comprobé que escucha en el puerto 22.
4. Creé un usuario (`frodo`) y generé su par de llaves **RSA de 4096 bits** desde Windows.
5. Probé **dos formas** de autorizar su llave: la sube el propio usuario, o la pega el administrador.
6. Quité el acceso por contraseña y comprobé que sin llave se rechaza la conexión.
7. Entré con llave desde PowerShell y desde Bitvise.
8. Instalé **PostgreSQL 17** y comprobé servicio, arranque, parada y puerto.

## Comandos y configuración clave
Red y comprobaciones básicas:

```bash
ip a ; ip r                          # interfaces, IP y rutas (la línea default es la puerta de enlace)
ss -tlnp | grep :22                  # quién escucha en el 22 (-t TCP, -l escuchando, -n números, -p proceso)
sshd -t                              # comprueba la sintaxis de sshd_config; sin salida = correcto
```

Generar la llave (en el PC del usuario) y probar:

```powershell
ssh-keygen -t rsa -b 4096 -C "usuario@maquina"
ssh -v -i llave_privada usuario@IP_DEL_SERVIDOR   # -v enseña «Offering public key» y «Server accepts key»
```

Método 1, el usuario sube su llave (hace lo mismo que `ssh-copy-id`, que no existe en Windows):

```powershell
type llave.pub | ssh usuario@IP_DEL_SERVIDOR "mkdir -p ~/.ssh && chmod 700 ~/.ssh && cat >> ~/.ssh/authorized_keys && chmod 600 ~/.ssh/authorized_keys"
```

Método 2, la pega el administrador y **arregla propietario y permisos**:

```bash
chown -R usuario:usuario /home/usuario/.ssh
chmod 700 /home/usuario/.ssh
chmod 600 /home/usuario/.ssh/authorized_keys
```

Solo llave, en `/etc/ssh/sshd_config`:

```text
PubkeyAuthentication yes
PasswordAuthentication no
KbdInteractiveAuthentication no     # por PAM podría volver a pedir la contraseña
```

```bash
grep -ri passwordauthentication /etc/ssh/sshd_config.d/   # que ningún fichero .d lo sobrescriba
sshd -t && systemctl restart ssh
```

## Problemas y soluciones
| Problema | Causa | Solución |
|---|---|---|
| `apt update` no encontraba nada | `sources.list` solo tenía la línea del DVD | Poner los repositorios de Debian |
| La llave pegada por el administrador no funcionaba | Los ficheros eran de `root` y SSH ignora llaves con otro propietario o permisos abiertos | `chown -R` y permisos 700 / 600 |
| Miedo a quedarme fuera | Si quitas las contraseñas sin una llave para el administrador, nadie entra | Probar primero el acceso con llave y desactivar las contraseñas después |
| `postgresql.service` sale como `active (exited)` | Es un envoltorio; el trabajo lo hace `postgresql@17-main` | Mirar `pg_lsclusters` y ese servicio |

## Cómo lo comprobé
- Sin llave: `Permission denied (publickey)`, y ni siquiera pregunta la contraseña.
- Con llave: entra directamente, y `ssh -v` muestra que el servidor acepta la llave.
- PostgreSQL: `pg_lsclusters` muestra el clúster 17 *online* en el 5432, y `ss -tlnp | grep 5432` confirma que solo escucha en `127.0.0.1` y `::1`.

## Resultado
Un servidor al que solo se entra con llave y con PostgreSQL 17 activo, escuchando únicamente en local.

## Lo aprendido
- La llave privada no sale nunca del equipo del usuario; en el servidor solo va la pública.
- Los permisos y el propietario de `~/.ssh` importan: si están mal, SSH ignora la llave sin avisar.
- Se prueba siempre antes de cerrar la puerta.
- Un servicio de base de datos en local no se expone a la red por defecto.

## Fuentes
- [sshd_config (OpenSSH)](https://man.openbsd.org/sshd_config) · [PostgreSQL en Debian](https://wiki.debian.org/PostgreSql)
