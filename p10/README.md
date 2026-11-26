# P10. VPS en la nube y dominio

## Objetivo
Contratar un servidor privado virtual a otro proveedor, preparar Docker, desplegar servicios con Compose y asociarle un dominio propio.

## Qué hice
- Contraté un VPS (2 vCPU, 4 GB de RAM) con Debian 13, sin panel de control.
- Lo preparé: actualización, nombre de equipo, acceso SSH con llave para `root` y un usuario con `sudo`.
- Instalé Docker y Compose con un script (`instala-docker.sh`).
- Probé un contenedor **nginx** y sus operaciones: logs, entrar con `exec`, parar, arrancar y borrar.
- Con `stacks.sh` creé en `/stacks` dos proyectos: **Nextcloud con PostgreSQL** y **Uptime Kuma**.
- Contraté un dominio y creé un **registro A** que apunta al servidor (`trixieando.online`).

## Comandos y conceptos clave
```
./nginx-demo.sh 8081                      # docker run -d -p 8081:80 nginx
docker exec -it nginx-p10 bash ; docker logs nginx-p10 ; docker inspect nginx-p10
docker compose down        # conserva los datos
docker compose down -v     # borra también los volúmenes
nslookup trixieando.online ; dig +short trixieando.online
```
- El contenedor recibe una IP interna de la red `bridge` de Docker; desde fuera se llega por la IP pública y el puerto publicado.
- **Registro A:** relaciona un nombre con una IPv4. El **TTL** es el tiempo que los resolvedores guardan la respuesta.
- PostgreSQL no publica ningún puerto: solo lo ve Nextcloud, dentro de su red.

## Incidencias
- Nextcloud rechazaba el dominio hasta añadirlo a `trusted_domains`.
- Uptime Kuma estaba en una rama sin mantenimiento (1.x): se pasó a la 2.x, que al arrancar pide elegir la base de datos (SQLite).

## Resultado
Dos aplicaciones accesibles por el dominio y por el puerto de cada una, con datos en volúmenes y contraseñas en un `.env`.

## Lo aprendido
- Un servicio web sin HTTPS no debería quedar abierto: lo normal es un proxy inverso con certificado.
- Los datos viven en volúmenes, no en el contenedor: borrar el contenedor no los pierde.
- Un dominio con renovación manual evita cobros por sorpresa.

## Fuentes
- [Nextcloud en Docker](https://hub.docker.com/_/nextcloud) · [Uptime Kuma](https://github.com/louislam/uptime-kuma) · [Docker Compose](https://docs.docker.com/compose/)
