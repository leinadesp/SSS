# P1. Llaves SSH

## Objetivo
Preparar un servidor Linux al que solo se pueda entrar por SSH con llave, sin contraseña, y dejar instalado PostgreSQL en local.

## Qué hice
- Creé una máquina virtual Debian 13 (sin escritorio) en VMware, con la red en modo puente a la Wi-Fi del aula (VMnet1). En el aula no hay DHCP, así que le puse **IP fija**.
- Configuré los repositorios de Debian y actualicé el sistema.
- Instalé el servidor SSH y comprobé que escucha en el puerto 22.
- Creé un usuario (`frodo`) y su carpeta, y le generé un par de llaves RSA de 4096 bits desde Windows.
- Probé **dos formas** de autorizar su llave: la sube el propio usuario, o la configura el administrador.
- Quité el acceso por contraseña y comprobé que sin llave se rechaza la conexión.
- Probé el acceso con llave desde PowerShell y desde Bitvise.
- Instalé PostgreSQL (versión 17) y comprobé el servicio, el arranque y el puerto.

## Comandos y conceptos clave
```
ip a ; ip r                          # interfaces y rutas
ss -tlnp | grep :22                  # quién escucha en el 22
ssh-keygen -t rsa -b 4096 -C "usuario@maquina"   # par de llaves (en el cliente)
chmod 700 ~/.ssh ; chmod 600 ~/.ssh/authorized_keys
chown -R usuario:usuario /home/usuario/.ssh
sshd -t                              # comprueba la sintaxis de sshd_config
systemctl restart ssh
ssh -v -i llave_privada usuario@IP_DEL_SERVIDOR   # -v enseña qué método se usa
```

Configuración de `sshd_config` para solo llave:
```
PasswordAuthentication no
KbdInteractiveAuthentication no
PubkeyAuthentication yes
```

- La **llave privada** no sale nunca del equipo del usuario. En el servidor solo va la **pública**, en `authorized_keys`.
- Si los permisos de `.ssh` (700) y `authorized_keys` (600) son más abiertos, SSH ignora la llave.
- Antes de desactivar las contraseñas hay que dejar lista una llave para el administrador. Si no, te quedas fuera.

## Resultado
Entrar como el usuario sin llave da `Permission denied (publickey)` y ni siquiera pregunta la contraseña. Con la llave se entra directamente. PostgreSQL 17 queda activo y escuchando solo en local (puerto 5432).

## Lo aprendido
- Una llave se puede autorizar de dos maneras, pero los permisos y el propietario de los ficheros tienen que quedar bien en las dos.
- Se prueba siempre antes de cerrar la puerta: primero se verifica el acceso con llave y después se desactivan las contraseñas.
- Un servicio de base de datos en local no se expone a la red por defecto.
