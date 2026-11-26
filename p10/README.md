# P10. VPS en la nube y dominio
<!-- etiquetas: VPS, Docker, Nextcloud, Uptime Kuma, DNS, dominio -->

## Objetivo
Contratar un servidor privado virtual a otro proveedor, prepararlo con SSH por llave y Docker, desplegar servicios con Compose y asociarle un dominio propio.

## Cómo funciona
```mermaid
flowchart LR
    DNS["trixieando.online<br/>registro A"] --> IP["IP pública del VPS"]
    IP --> N["nginx :8081<br/>docker run"]
    IP --> NC["Nextcloud :8080<br/>Compose"]
    IP --> UK["Uptime Kuma :3001<br/>Compose"]
    NC --> PG[("PostgreSQL<br/>sin puerto publicado")]
```

Un **registro A** relaciona un nombre con una IPv4. El **TTL** es el tiempo que los resolvedores guardan la respuesta: cuanto más bajo, antes se nota un cambio.

## Qué hice
1. Contraté un VPS (2 vCPU, 4 GB de RAM, Debian 13, KVM) sin panel de control.
2. Lo preparé: actualización, nombre de equipo, acceso SSH con llave para `root` y un usuario con `sudo`.
3. Instalé Docker y Compose con un script.
4. Lancé un contenedor **nginx** y practiqué sus operaciones: logs, `exec`, parar, arrancar y borrar.
5. Con otro script creé en `/stacks` dos proyectos: **Nextcloud con PostgreSQL** y **Uptime Kuma**.
6. Contraté un dominio con renovación manual y creé el **registro A** hacia el servidor.

## Comandos y configuración clave
```bash
./nginx-demo.sh 8081                  # = docker run -d --name nginx-p10 -p 8081:80 nginx
docker exec -it nginx-p10 bash ; docker logs nginx-p10 ; docker inspect nginx-p10
docker stop nginx-p10 ; docker start nginx-p10 ; docker rm nginx-p10

cd /stacks/nextcloud-postgresql && docker compose ps
docker compose down        # borra contenedores y red, CONSERVA los datos
docker compose down -v     # borra también los volúmenes: se pierden los datos

nslookup trixieando.online ; dig +short trixieando.online
nslookup trixieando.online 8.8.8.8     # con otro resolvedor, para descartar una caché
```

- `-p 8081:80` publica el puerto 80 del contenedor en el 8081 del servidor.
- El contenedor recibe una IP interna de la red `bridge` de Docker (`docker0`); desde fuera se llega por la IP pública y el puerto publicado.
- **PostgreSQL no publica ningún puerto:** solo lo ve Nextcloud, dentro de la red de su stack.
- Los datos viven en **volúmenes**, no en el contenedor: borrar el contenedor no los pierde.
- Las contraseñas de los stacks van en un `.env` con permisos 600.

## Problemas y soluciones
| Problema | Causa | Solución |
|---|---|---|
| Nextcloud decía «dominio del que no se confía» | Solo `localhost` estaba en `trusted_domains` | Añadir el dominio con `NEXTCLOUD_TRUSTED_DOMAINS` |
| Uptime Kuma estaba obsoleto | La rama 1.x ya no tiene mantenimiento | Pasar a la imagen `:2` |
| El formulario de Uptime Kuma 2 no funcionaba (`Socket.io connect_error`) | Al arrancar pide elegir la base de datos | Elegir **SQLite**, o fijar `UPTIME_KUMA_DB_TYPE: sqlite` |
| El dominio apuntaba a otra IP | El proveedor pone una IP por defecto | Sustituirla por la del servidor en el registro A |
| Servicios abiertos sin cifrar | Van por HTTP | Proxy inverso con HTTPS, o publicarlos en `127.0.0.1` y entrar con túnel |

## Cómo lo comprobé
- `nslookup` y `dig +short` devuelven la IP del servidor, con dos resolvedores distintos.
- `ssh usuario@trixieando.online` entra por el dominio.
- `docker ps` y `ls /stacks` muestran los contenedores y los proyectos.
- Si un servicio responde `Connection refused`, es que el contenedor está parado, no roto.

## Resultado
Dos aplicaciones accesibles por el dominio y por el puerto de cada una, con datos en volúmenes y contraseñas en un `.env`.

## Lo aprendido
- Un servicio web sin HTTPS no debería quedar abierto: lo normal es un proxy inverso con certificado.
- Los datos viven en volúmenes: `down` los conserva y `down -v` no.
- Un dominio con renovación manual evita cobros por sorpresa.
- Los cambios de DNS se comprueban con más de un resolvedor.

## Preguntas que pueden salir
| Pregunta | Respuesta corta |
|---|---|
| ¿Qué es un VPS? | Un servidor virtual privado en la nube: una máquina con su propia IP pública, que se administra por SSH. |
| ¿Qué IP tiene el contenedor nginx y por qué no se ve desde fuera? | Una interna de la red `bridge` de Docker. Se llega por la IP pública y el puerto publicado. |
| ¿Qué hace `-p 8081:80`? | Publica el puerto 80 del contenedor en el 8081 del servidor. |
| ¿Diferencia entre `docker compose down` y `down -v`? | `down` conserva los volúmenes y `down -v` los borra, con pérdida de datos. |
| ¿Por qué PostgreSQL no tiene puerto publicado? | Solo lo usa Nextcloud, dentro de la red interna de su stack. |
| ¿Qué es `trusted_domains` en Nextcloud? | La lista de nombres con los que se puede acceder. Sin el dominio, Nextcloud rechaza el acceso. |
| ¿Qué es un registro A y qué es el TTL? | El registro A asocia un nombre con una IPv4. El TTL es el tiempo que los resolvedores guardan la respuesta en caché. |
| ¿Qué hace Uptime Kuma? | Monitoriza webs y servicios cada cierto tiempo y avisa si caen. |

## Fuentes
- [Nextcloud en Docker](https://hub.docker.com/_/nextcloud) · [Uptime Kuma](https://github.com/louislam/uptime-kuma) · [Docker Compose](https://docs.docker.com/compose/)
