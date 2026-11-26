# P9. Docker en instancias OCI

## Objetivo
Llevar a una instancia de Oracle Cloud lo que antes se hacía con máquinas virtuales, y desplegar un servidor web con Docker.

## Qué hice
- Elegí la **región principal** (permanente) y activé la **verificación en dos pasos**.
- Usé la red virtual (VCN) y la subred pública existentes, con su lista de seguridad.
- Trabajé con una instancia Ubuntu ARM de la capa gratuita (Always Free). La segunda no se pudo crear por falta de capacidad, y un script la reintenta cada 5 minutos con la CLI de Oracle.
- Conexión SSH con clave desde PowerShell y Bitvise, y un usuario adicional con su propia clave.
- Instalé Docker y Compose y lancé **nginx** con `docker run` y con Compose en `/stacks/nginx`.

## Comandos y conceptos clave
```
ssh -i ~/.ssh/clave usuario@IP_DEL_SERVIDOR
ssh-keygen -R IP_DEL_SERVIDOR               # repetir la primera conexión
sudo usermod -aG docker usuario             # se aplica en una sesión nueva
docker run -d --name nginx-prueba -p 80:80 nginx
docker compose up -d && docker compose ps
```
- **Fingerprint:** hash de la clave pública del servidor. SSH avisa si cambia (posible intermediario o servidor reinstalado).
- **VCN:** red virtual privada. La subred es pública si su ruta sale por la puerta de enlace de Internet; la lista de seguridad filtra por puerto y origen.
- **MFA:** otra prueba además de la contraseña (app móvil, TOTP, llave FIDO…).
- **Autenticación de instancia:** la propia instancia se identifica ante Oracle, sin guardar claves de API.

## Incidencias
- `permission denied` en el socket de Docker: la sesión conserva los grupos con los que entró. Se resuelve cerrando sesión y volviendo a entrar.
- `port is already allocated`: otro contenedor ya usaba el puerto 80.

## Resultado
Un servidor web nginx accesible desde Internet, desplegado con Docker, en una instancia a coste cero.

## Lo aprendido
- Una instancia en la nube es una máquina virtual más, pero con otra red y otras reglas de acceso.
- La capacidad no está garantizada ni en la capa gratuita.
- Los grupos del usuario se leen al iniciar sesión.

## Fuentes
- [Oracle Cloud Always Free](https://www.oracle.com/cloud/free/) · [Docker Engine en Ubuntu](https://docs.docker.com/engine/install/ubuntu/)
