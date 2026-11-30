# P12. SRI & SAD, qué bonita unión
<!-- etiquetas: Docker, Compose, Nginx Proxy Manager, Let's Encrypt, certbot, Apache, nginx, WebDAV, Dockerfile, Docker Hub, osTicket, Uptime Kuma -->

> **Estado:** práctica terminada. Están hechos todos los puntos, del 1 al 15, más la publicación con dominio de mis propias imágenes.

## Objetivo
Unir las dos asignaturas. En **SRI** se publican servicios con nombre de dominio, certificado y proxy inverso; en **SAD** se asegura lo que se publica y se aprende a empaquetarlo en Docker. La práctica va de lo clásico a lo moderno:

1. Servicio web **on-premise** (instalado con `apt`) con certificado y proxy inverso.
2. WebDAV sobre ese mismo Apache, detrás del proxy.
3. Docker a fondo: volúmenes, comandos, Dockerfile propio, Docker Hub, puertos, Compose y el direccionamiento de la red `bridge`.
4. Todo **dockerizado**: Nginx Proxy Manager delante de Uptime Kuma y osTicket, con otro dominio.
5. Ejercicio adicional: Dockerfiles de Debian + PHP y de un LAMP completo, y publicar mis propias imágenes con dominio y HTTPS detrás de npm.

## Cómo funciona
Hay dos montajes en el mismo servidor (el VPS `sauron`, Debian 13). El primero, on-premise, se enciende y se apaga para dejar los puertos 80 y 443 al segundo.

**Montaje on-premise (puntos 3 y 4):** nginx es la única entrada. Apache solo escucha en local.

```mermaid
flowchart TB
    N["Navegador"]
    subgraph S["Servidor sauron"]
        NG["nginx<br/>80 redirige a HTTPS<br/>443 con certificado"]
        AP["Apache :8888<br/>solo 127.0.0.1"]
        DV["Apache WebDAV :8889<br/>solo 127.0.0.1"]
    end
    N -->|"http o https, sin puertos"| NG
    NG -->|"proxy_pass /"| AP
    NG -->|"proxy_pass /crypta"| DV
    N -.-x|"8888 cerrado desde fuera"| AP
```

**Montaje dockerizado (punto 12):** solo Nginx Proxy Manager (npm) publica puertos. El resto viven en la red de Docker `proxy` y npm los encuentra por el nombre del contenedor.

```mermaid
flowchart TB
    N["Navegador"]
    subgraph S["Servidor sauron"]
        subgraph P["Red Docker proxy"]
            NPM["npm<br/>80 y 443"]
            UK["ukuma :3001"]
            OS["osticket :80"]
        end
        DB[("osticket-db<br/>MariaDB")]
    end
    N -->|"HTTPS"| NPM
    NPM -->|"ukuma.trixieando.es"| UK
    NPM -->|"ostickets.trixieando.es"| OS
    NPM -->|"npm.trixieando.es"| NPM
    OS --- DB
```

La idea clave: **los servicios no publican ningún puerto en el servidor**. La base de datos de osTicket está en una red interna a la que npm ni siquiera llega.

## Qué hice
1. **Teoría:** monolitos frente a microservicios y qué es Docker (imagen, contenedor, Dockerfile, registro, volumen, red, Compose).
2. **Punto 3, on-premise:** dominio `trixieando.com` con registro A hacia el servidor, Apache en el 8888, certificado con **certbot**, nginx como proxy inverso, renovación automática y Apache limitado a `127.0.0.1`.
3. **Reload frente a restart** en Apache, demostrado con el PID y con un error de sintaxis a propósito.
4. **Punto 4, WebDAV:** Apache con `dav` y `dav_fs` en el 8889, usuario con bcrypt, publicado por nginx en la ruta `/crypta`.
5. **Punto 5:** comprobar los puertos con `ss` y parar y deshabilitar nginx y Apache para liberar el 80 y el 443.
6. **Puntos 6 y 7:** volúmenes y bind mounts (con `docker run` y con Compose), y 19 comandos de la CLI de Docker.
7. **Puntos 8, 9 y 10:** Dockerfile propio, publicación en Docker Hub, `EXPOSE` frente a publicar puertos y despliegue con Compose.
8. **Punto 11:** cómo cambiar el direccionamiento de la red `bridge` (global con `daemon.json` o con una red propia, que sí probé).
9. **Punto 12:** dominio `trixieando.es` con tres subdominios, stacks de npm, Uptime Kuma y osTicket, hosts con SSL en npm, cierre del puerto 81 y recorrido de un ticket.
10. **Punto 14 (investigación):** certificados comodín y qué pasa con el DNS de Nominalia.
11. **Punto 15:** tres Dockerfiles extra (Apache + PHP, servidor integrado de PHP y un LAMP en un solo contenedor).
12. **Ejercicios D y E:** empaquetar esta misma web de resúmenes en una imagen y publicarla, junto con `apache-php` y `lamp`, con subdominio y certificado detrás de npm.

## Docker en pocas palabras

**Docker** es una plataforma que ejecuta aplicaciones en **contenedores**: procesos aislados que comparten el núcleo del sistema anfitrión, pero llevan su propio sistema de ficheros, sus dependencias y su red. Una máquina virtual arranca un sistema operativo entero; un contenedor arranca en segundos y gasta mucho menos.

| | Máquina virtual | Contenedor |
|---|---|---|
| Qué lleva | Sistema operativo completo con su propio núcleo | Solo la aplicación y sus dependencias; usa el núcleo del anfitrión |
| Arranque | Minutos | Segundos |
| Tamaño | Gigas | Megas |
| Aislamiento | Fuerte (hipervisor) | Menor (comparte núcleo; namespaces y cgroups) |

| Concepto | Qué es |
|---|---|
| **Imagen** | Plantilla de solo lectura con la aplicación y sus dependencias. Se construye por **capas** |
| **Contenedor** | Instancia en ejecución de una imagen (con una capa de escritura encima) |
| **Dockerfile** | Fichero con las instrucciones para construir una imagen |
| **Registro** | Almacén de imágenes; el público por defecto es Docker Hub |
| **Etiqueta (tag)** | Versión de una imagen: `nginx:alpine`, `web-propia:1.0`. Sin etiqueta es `latest` |
| **Volumen / bind mount** | Datos que sobreviven al contenedor |
| **Red** | Conexión entre contenedores; en una red definida por el usuario se resuelven por nombre |
| **Docker Compose** | Describe varios servicios en un YAML y los levanta con un comando |
| **Docker Engine** | El servicio (`dockerd`) que construye y ejecuta; `docker` es solo el cliente |

### Qué es un Dockerfile y cómo se usa
Es la receta de una imagen: cada instrucción crea una **capa** (o solo añade metadatos). Se construye con `docker build` desde una carpeta, el **contexto de construcción**, y las capas que no cambian se reutilizan de la **caché**, por eso las instrucciones que cambian menos van arriba.

| Instrucción | Para qué |
|---|---|
| `FROM` | Imagen base (siempre la primera) |
| `RUN` | Ejecuta un comando **al construir** y guarda el resultado como capa |
| `COPY` / `ADD` | Copia ficheros al contexto de la imagen. `ADD` además descomprime y admite URL; se prefiere `COPY` |
| `WORKDIR` | Directorio de trabajo para lo siguiente |
| `ENV` / `ARG` | Variable de entorno que también existe al ejecutar / variable solo durante la construcción |
| `EXPOSE` | Documenta el puerto; no lo publica |
| `CMD` | Comando por defecto **al arrancar el contenedor** (se puede sustituir al hacer `docker run`) |
| `ENTRYPOINT` | Ejecutable fijo del contenedor; `CMD` pasa a ser sus argumentos por defecto |
| `HEALTHCHECK` | Comando que Docker repite para saber si el servicio funciona |
| `LABEL` | Metadatos (autor, versión) |
| `USER` | Usuario con el que se ejecuta (mejor que `root`) |
| `VOLUME` | Declara un punto de montaje para datos |

Buenas prácticas: imágenes base pequeñas (`alpine`, `slim`), un proceso por contenedor, juntar los `RUN` de `apt` con `apt-get clean` para no engordar capas, un `.dockerignore` para no copiar ficheros de más y **no guardar contraseñas en la imagen** (se leen con `docker history`).

### `docker run` frente a Docker Compose

La diferencia de fondo es de **cantidad**: `docker run` crea **un** contenedor; un `docker-compose.yml` describe **varios servicios** (por ejemplo `nginx` y `php`) y los levanta juntos, con una red propia donde se ven por su nombre.

| | `docker run` / `stop` | `docker compose up` / `down` |
|---|---|---|
| Qué gestiona | Un contenedor | Todos los servicios del fichero |
| Configuración | En flags (`-p`, `-v`, `--name`, `--network`...) | En el YAML, que se puede versionar y repetir |
| Si repites el comando | Con el mismo `--name` falla: ya existe | `up -d` deja lo que no ha cambiado y recrea lo que sí |
| Al parar | `stop` solo para; el contenedor sigue existiendo (`docker ps -a`) | `stop` solo para; `down` además **borra** contenedores y redes del Compose |
| Volúmenes | Se quedan | Se quedan, salvo con `down -v` |

Equivalencias:

| `docker` | `docker compose` |
|---|---|
| `docker run -d` | `docker compose up -d` |
| `docker stop` | `docker compose stop` |
| `docker start` | `docker compose start` |
| `docker stop` + `docker rm` | `docker compose down` |

Lo que más confunde es que `down` **no es** `stop`: borra el contenedor. Los datos de un volumen o de un bind mount no se pierden, pero lo que estuviera solo dentro del contenedor, sí.

Un ejemplo con dos servicios, nginx delante y PHP detrás:

```yaml
services:
  web:
    image: nginx:alpine
    ports:
      - "127.0.0.1:8080:80"
    volumes:
      - ./web:/var/www/html:ro
      - ./default.conf:/etc/nginx/conf.d/default.conf:ro
    depends_on:
      - php
  php:
    image: php:8-fpm-alpine
    volumes:
      - ./web:/var/www/html
```

En `default.conf`, nginx pasa los `.php` al otro contenedor **por el nombre del servicio**:

```nginx
server {
    listen 80;
    root /var/www/html;
    index index.php index.html;
    location ~ \.php$ {
        fastcgi_pass php:9000;
        include fastcgi_params;
        fastcgi_param SCRIPT_FILENAME $document_root$fastcgi_script_name;
    }
}
```

Con `docker run` habría que crear la red a mano y lanzar dos comandos, cada uno con sus flags:

```bash
docker network create mired
docker run -d --name php --network mired -v "$PWD/web:/var/www/html" php:8-fpm-alpine
docker run -d --name web --network mired -p 127.0.0.1:8080:80 \
  -v "$PWD/web:/var/www/html:ro" -v "$PWD/default.conf:/etc/nginx/conf.d/default.conf:ro" nginx:alpine
```

Compose resuelve lo mismo con un fichero y un comando: crea la red, resuelve el nombre `php` y arranca los dos servicios.

## Comandos y configuración clave

### Certificado y proxy (on-premise)
```bash
# Certificado con el puerto 80 libre; antes una simulación
certbot certonly --standalone -d trixieando.com --dry-run
certbot certonly --standalone -d trixieando.com -m TU_CORREO --agree-tos

# Con nginx ocupando el 80, la renovación pasa a webroot
certbot reconfigure --cert-name trixieando.com \
  --authenticator webroot --webroot-path /var/www/letsencrypt

# Apache solo en local
echo "Listen 127.0.0.1:8888" > /etc/apache2/ports.conf
```

Bloque principal de nginx (el 80 solo redirige y deja pasar el reto de Let's Encrypt):

```nginx
server {
  listen 80;
  server_name trixieando.com;
  location /.well-known/acme-challenge/ { root /var/www/letsencrypt; }
  location / { return 301 https://$host$request_uri; }
}
server {
  listen 443 ssl;
  server_name trixieando.com;
  ssl_certificate     /etc/letsencrypt/live/trixieando.com/fullchain.pem;
  ssl_certificate_key /etc/letsencrypt/live/trixieando.com/privkey.pem;
  location / {
    proxy_pass https://127.0.0.1:8888;
    proxy_set_header Host $host;
    proxy_set_header X-Forwarded-Proto $scheme;
  }
}
```

### Reload frente a restart

| | `systemctl restart apache2` | `systemctl reload apache2` |
|---|---|---|
| Qué hace | Para y arranca de nuevo | Relee la configuración sin parar |
| Peticiones en curso | Se cortan | Terminan con normalidad |
| PID principal | Cambia | No cambia |
| Cuándo | Módulos nuevos y `Listen` nuevos | Sitios, configuraciones y certificados |

Siempre antes: `apache2ctl configtest`. Si falla, no se recarga y el servidor sigue con la configuración anterior.

### WebDAV detrás de nginx
```bash
a2enmod dav dav_fs
htpasswd -B -c /etc/apache2/.htpasswd-webdav USUARIO   # bcrypt
chown -R www-data: /var/www/webdav/crypta
```
```nginx
location ^~ /crypta {
  proxy_pass https://127.0.0.1:8889;
  proxy_set_header Host $host;
  client_max_body_size 0;      # sin límite de subida
}
```
La ruta pública y la interna son **la misma** (`/crypta`). Si nginx la reescribiese, la cabecera `Destination` de `COPY` y `MOVE` no coincidiría con lo que ve Apache.

### Volúmenes y bind mounts

| | Volumen | Bind mount |
|---|---|---|
| Qué es | Almacén que gestiona Docker | Carpeta concreta del servidor |
| Sintaxis | `-v nombre:/ruta` | `-v /ruta:/ruta[:ro]` |
| Contenido inicial | Docker copia el de la imagen si está vacío | Lo del servidor oculta lo de la imagen |
| Para qué | Datos de la aplicación | Configuración y ficheros que se editan a mano |


El mismo caso con **Docker Compose** (ejemplo C, en `/stacks/p6-compose`): dos servicios, uno con bind mount de solo lectura y otro con un volumen con nombre.

```yaml
services:
  web-bind:
    image: nginx:alpine
    ports: ["127.0.0.1:8083:80"]
    volumes: ["./web:/usr/share/nginx/html:ro"]
  web-vol:
    image: nginx:alpine
    ports: ["127.0.0.1:8085:80"]
    volumes: ["p6c-datos:/usr/share/nginx/html"]
volumes:
  p6c-datos:
```
Compose antepone el nombre de la carpeta, así que el volumen se llama `p6-compose_p6c-datos`. `docker compose down` borra contenedores y red, pero **no los volúmenes** (solo con `-v`), y por eso el dato sigue ahí al volver a levantar.

### Dockerfile propio
Imagen `leinadesp/web-propia` (nginx sobre Alpine) con una instrucción de cada tipo:

```dockerfile
FROM nginx:alpine
ARG VERSION=1.0
LABEL version="${VERSION}"
ENV AUTOR=leinadesp
WORKDIR /usr/share/nginx/html
COPY web/ .
RUN echo "${VERSION}" > version.txt
EXPOSE 80
HEALTHCHECK --interval=30s CMD wget -qO- http://localhost/ || exit 1
CMD ["nginx", "-g", "daemon off;"]
```
Solo `WORKDIR`, `COPY` y `RUN` crean capas con contenido; el resto son metadatos.

```bash
docker build -t leinadesp/web-propia:1.0 -t leinadesp/web-propia:latest .
docker login            # con un token de acceso, no con la contraseña
docker push leinadesp/web-propia:1.0
```

### EXPOSE frente a publicar
`EXPOSE` solo **declara** el puerto en la imagen. Publicar (`-p`, `-P` o `ports:` en Compose) es lo que lo abre en el servidor.

| Caso | Resultado |
|---|---|
| Sin `-p` | Solo se llega por la IP interna del contenedor |
| `-p 127.0.0.1:8085:80` | Accesible solo desde el propio servidor |
| `-P` o `-p 8085:80` | Puerto aleatorio o fijo en **todas** las interfaces, y Docker se salta `ufw` |

### Direccionamiento de la red bridge (punto 11)
Por defecto, la red `bridge` (la interfaz `docker0`) usa **172.17.0.0/16** con puerta de enlace 172.17.0.1. Hay dos formas de cambiarlo:

| | Opción 1: global | Opción 2: red propia |
|---|---|---|
| Cómo | Clave `bip` en `/etc/docker/daemon.json` y `systemctl restart docker` | `docker network create --subnet ... --gateway ...` (o `ipam` en Compose) |
| Efecto | Cambia la red por defecto de todo Docker | Solo los contenedores que se conecten a ella |
| Reinicio | Sí: los contenedores se paran y vuelven los que tengan `restart` | No |
| En esta práctica | Solo explicada (el servidor tiene servicios en marcha) | Probada de verdad |

```bash
# Opción 1 (daemon.json):  { "bip": "172.30.0.1/24" }
# Opción 2
docker network create --driver bridge --subnet 172.31.0.0/24 --gateway 172.31.0.1 red-propia
docker run -d --name prueba-red --network red-propia nginx
docker inspect prueba-red --format "{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}"
```
Con `bip`, los contenedores que ya existían conservan su dirección hasta que se recrean, y la subred nueva no debe chocar con ninguna red del servidor ni con una VPN. `default-address-pools` solo afecta a las redes nuevas, no a la `bridge` por defecto.

### Compose de npm
```yaml
services:
  npm:
    image: jc21/nginx-proxy-manager:latest
    restart: unless-stopped
    ports: ["80:80", "443:443"]      # el 81 se quita al terminar
    volumes: [./data:/data, ./letsencrypt:/etc/letsencrypt]
    networks: [proxy]
networks:
  proxy:
    external: true                   # docker network create proxy
```

Host de ejemplo en npm: `ukuma.trixieando.es` → http, contenedor `ukuma`, puerto 3001, con WebSockets, Force SSL y HTTP/2. La raíz de osTicket se lleva al panel de agentes con una configuración avanzada:

```nginx
location = / { return 301 https://$host/scp/; }
```

**Recorrido de un ticket de osTicket (con datos de prueba):** el cliente abre el ticket en `/open.php`; el agente lo ve en `/scp` con su estado, prioridad, departamento y SLA, lo responde con *Post Reply* y lo cierra (*Closed*). En *Source* sale una IP interna de Docker y no la del cliente, porque las peticiones llegan a osTicket a través de npm. La consulta del cliente por *Check Ticket Status* manda un enlace por correo, y **como el correo no está configurado, esa parte no se puede comprobar**.

Las contraseñas de la base de datos de osTicket se generan con `openssl rand -hex 16`, van en un `.env` con `chmod 600` y no se escriben a mano.

### Publicar mis imágenes con dominio (ejercicios D y E)
Para aprovechar todo lo anterior, la web de resúmenes que estás leyendo se empaquetó en una imagen y se publicó también en el servidor, además de en GitHub Pages. Es una web estática: el script `web/build.py` genera el HTML desde los `README.md` del repositorio y la imagen solo copia el resultado dentro de nginx.

```dockerfile
FROM nginx:alpine
LABEL org.opencontainers.image.title="web-resumenes"
COPY web/ /usr/share/nginx/html/
EXPOSE 80
HEALTHCHECK --interval=30s --timeout=3s CMD wget -qO /dev/null http://127.0.0.1/ || exit 1
```
```bash
docker build -t leinadesp/web-resumenes:1.0 -t leinadesp/web-resumenes:latest .
docker push leinadesp/web-resumenes:1.0 && docker push leinadesp/web-resumenes:latest
dig +short trixieando.trixieando.es        # antes de crear el host: el DNS ya apunta al servidor
docker compose up -d                       # ports: ["127.0.0.1:8090:80"]
docker network connect proxy web-resumenes # para que npm lo encuentre por nombre
```
Al subir la imagen, las capas que ya estaban en `web-propia` (la base de nginx) no se vuelven a subir: Docker las reutiliza (*Mounted from*) y solo sube las nuevas.

Luego, en npm, un Proxy Host con el dominio, `http`, destino `web-resumenes:80`, *Block Common Exploits*, *Websockets Support* y, en SSL, certificado nuevo con *Force SSL* y *HTTP/2*. El método es el mismo para `apache-php` y `lamp`: un registro A en Nominalia, `docker network connect proxy ...`, y un host que apunta al **puerto 80 del contenedor** (el 8089 y el 8087 son solo el puerto publicado en local).

> **Aviso:** `docker network connect` se hace a mano y se **pierde si se recrea el contenedor**. Para que sea permanente hay que declarar la red `proxy` como externa en el `docker-compose.yml`, como en los demás stacks del punto 12.

Para actualizar la web: regenerar el sitio con `web/build.py`, reconstruir la imagen con una etiqueta nueva (por ejemplo `1.1`) y repetir `docker compose up -d`.

## Chuleta de comandos de Docker

| Para qué | Comando |
|---|---|
| Versión y estado | `docker version`, `docker info` |
| Bajar una imagen | `docker pull imagen:etiqueta` |
| Listar imágenes | `docker images` |
| Construir una imagen | `docker build -t usuario/imagen:1.0 .` |
| Ver las capas | `docker history imagen` |
| Crear y arrancar | `docker run -d --name nombre -p 127.0.0.1:8080:80 imagen` |
| Contenedor temporal | `docker run --rm -it alpine sh` |
| Listar contenedores | `docker ps` (con `-a`, también los parados) |
| Registros | `docker logs --tail 20 -f nombre` |
| Entrar o ejecutar dentro | `docker exec -it nombre sh` |
| Detalles | `docker inspect nombre` (con `-f` para sacar un campo) |
| Puertos publicados | `docker port nombre` |
| Consumo | `docker stats --no-stream` |
| Parar, arrancar, reiniciar | `docker stop`, `docker start`, `docker restart` |
| Borrar un contenedor | `docker rm nombre` (con `-f`, aunque esté en marcha) |
| Borrar una imagen | `docker rmi imagen` |
| Redes | `docker network create`, `ls`, `connect`, `inspect`, `rm` |
| Volúmenes | `docker volume create`, `ls`, `inspect`, `rm` |
| Docker Hub | `docker login`, `docker push`, `docker logout` |
| Copiar ficheros | `docker cp nombre:/ruta/fichero .` |
| Limpieza (con cuidado) | `docker system prune`, `docker volume prune` |

**Docker Compose** (desde la carpeta del `docker-compose.yml`):

| Para qué | Comando |
|---|---|
| Validar el fichero | `docker compose config -q` |
| Levantar en segundo plano | `docker compose up -d` |
| Estado y registros | `docker compose ps`, `docker compose logs -f` |
| Parar sin borrar | `docker compose stop` |
| Borrar contenedores y red (no los volúmenes) | `docker compose down` |
| Borrar también los volúmenes | `docker compose down -v` |
| Actualizar imágenes | `docker compose pull && docker compose up -d` |
| Recrear un servicio | `docker compose up -d --force-recreate servicio` |

Antes de cualquier comando de borrado (`rm`, `rmi`, `volume rm`, `prune`, `down -v`), mira con `docker ps -a`, `docker images` y `docker volume ls` qué se va a perder. En un servidor con servicios en marcha, un `prune` descuidado se lleva por delante datos e imágenes.

## Los stacks de la práctica

| Stack | Carpeta | Cómo se llega |
|---|---|---|
| npm | `/stacks/npm` | `https://npm.trixieando.es` |
| ukuma (Uptime Kuma 2) | `/stacks/ukuma` | `https://ukuma.trixieando.es` |
| osticket (+ MariaDB) | `/stacks/osticket` | `https://ostickets.trixieando.es` |
| dockerfile | `/stacks/dockerfile` | Compose con `web-propia`, solo en `127.0.0.1:8086` |
| p6-compose | `/stacks/p6-compose` | Ejemplo C del punto 6, en `127.0.0.1:8083` y `:8085` |
| lamp | `/stacks/lamp`, imagen `leinadesp/lamp` | `https://lamp.trixieando.es` |
| apache-php | `/stacks/apache-php`, imagen `leinadesp/apache-php` | `https://apache.trixieando.es` |
| web-resumenes | `/stacks/web-resumenes`, imagen `leinadesp/web-resumenes` | `https://trixieando.trixieando.es` |
| portainer | Portainer, gestión web de Docker | `https://portainer.trixieando.es` |
| debian-php | `/stacks/debian-php` | Solo local, `127.0.0.1:8088`, con túnel SSH |

## Problemas y soluciones
- **Certificado antes que el proxy:** el guion los pide al revés, pero nginx necesita los ficheros del certificado para arrancar con HTTPS. Pedí el certificado primero, con `--standalone`, mientras el 80 estaba libre.
- **Renovación rota por nginx:** `--standalone` necesita el 80 libre y nginx ya lo ocupa. Lo cambié a `--webroot` con `certbot reconfigure` y añadí un *hook* que recarga nginx y Apache tras renovar.
- **El 8888 seguía abierto desde Internet:** se saltaba el proxy. Lo limité a `127.0.0.1` y lo comprobé desde fuera.
- **Un `Listen` nuevo no se aplicaba con `reload`:** hizo falta `restart`. Lo anoté en la tabla de reload frente a restart.
- **MOVE en WebDAV:** funciona porque nginx conserva la ruta y la cabecera `Host`.
- **`docker inspect` sin la IP:** el campo antiguo ya no existe; se lee de `NetworkSettings.Networks`.
- **Puertos 80 y 443 ocupados al desplegar npm:** paré y deshabilité nginx y Apache sin desinstalarlos. Para el punto 4 hay que pararlos al revés y volver a levantar npm después.
- **`docker network connect` no es permanente:** conecté a mano `apache-php`, `lamp` y `web-resumenes` a la red `proxy`, y esa conexión se pierde si se recrea el contenedor. Lo correcto es declarar la red como externa en el Compose.
- **Imagen de osTicket sin mantenimiento:** el repositorio se archivó en mayo de 2026. Vale para la práctica, pero en producción habría que elegir otra.
- **Contraseña por defecto de osTicket:** se cambia en el primer acceso.
- **Correo de osTicket sin configurar:** el ticket se abre, se ve, se responde y se cierra, pero no llegan avisos por correo.

## Cómo lo comprobé
- **Puertos:** `ss -tlnp` muestra nginx en 80 y 443 y Apache en `127.0.0.1:8888`.
- **Desde fuera:** `Test-NetConnection` al 8888 da `False`; al 80 y al 443, `True`.
- **Redirección y cabeceras:** `curl -I http://dominio` devuelve 301, y `curl -I https://dominio` devuelve 200 con `server: nginx`.
- **Certificado:** `openssl s_client` muestra Let's Encrypt y las fechas de validez; `certbot renew --dry-run` simula bien.
- **WebDAV con `curl`:** 401 sin credenciales, 207 al listar, 201 al subir y mover, 204 al borrar.
- **Reload:** el PID de Apache no cambia con `reload` y sí con `restart`.
- **Docker:** `docker ps`, `docker port`, `docker inspect` y `docker history` para ver puertos, redes y capas.
- **Docker Hub:** borrar contenedor e imágenes locales y volver a lanzar; la imagen se descarga sola.
- **npm:** `nslookup` de los subdominios, host en estado *Online*, candado en el navegador y rechazo de conexión al puerto 81 cerrado.

## Resultado
Dos formas de publicar el mismo tipo de servicio, comparadas en la práctica: a mano con nginx y certbot, y con npm, que pide y renueva certificados desde su panel. Imágenes propias publicadas en Docker Hub (`web-propia`, `apache-php`, `debian-php` y `lamp`) y servicios de monitorización y tickets con HTTPS.

## Lo aprendido
- Un proxy inverso no esconde el contenido, solo la forma de llegar a él: una sola entrada, un certificado y los servicios internos solo en local.
- Publicar un puerto en Docker lo abre en todas las interfaces y se salta `ufw`; conviene fijar siempre `127.0.0.1`.
- `EXPOSE` documenta; `-p` abre.
- En una red definida por el usuario los contenedores se encuentran por nombre; en la `bridge` por defecto no.
- Con Compose todo queda en un fichero y se repite igual en cualquier servidor.
- Antes de borrar nada en Docker (`prune`, `volume rm`, `down -v`), mirar qué se va a perder.
- Un contenedor, una responsabilidad: el LAMP en un solo contenedor funciona, pero es peor que tres separados.

## Preguntas que pueden salir
- **¿Qué es Docker?** Una plataforma que ejecuta aplicaciones en contenedores: procesos aislados que comparten el núcleo del anfitrión pero llevan sus propias dependencias, sistema de ficheros y red.
- **¿Diferencia entre una máquina virtual y un contenedor?** La VM arranca un sistema operativo completo con su núcleo; el contenedor comparte el del anfitrión, por eso arranca en segundos y pesa megas. A cambio, el aislamiento es menor.
- **¿Diferencia entre imagen y contenedor?** La imagen es la plantilla de solo lectura; el contenedor es una instancia en ejecución, con una capa de escritura encima. De una imagen salen muchos contenedores.
- **¿Qué es un Dockerfile?** La receta para construir una imagen: una instrucción por línea, cada una crea una capa o añade metadatos. Se construye con `docker build`.
- **¿Qué son las capas y la caché?** Cada instrucción que cambia el sistema de ficheros crea una capa. Si no cambia, Docker la reutiliza, por eso lo que menos cambia va arriba.
- **¿`CMD` o `ENTRYPOINT`?** `CMD` es el comando por defecto y se sustituye al hacer `docker run imagen otro-comando`; `ENTRYPOINT` es el ejecutable fijo y `CMD` pasa a ser sus argumentos.
- **¿`RUN` o `CMD`?** `RUN` se ejecuta al construir la imagen y deja una capa; `CMD` se ejecuta al arrancar el contenedor.
- **¿`COPY` o `ADD`?** `ADD` también descomprime y admite URL; se prefiere `COPY` por ser más predecible.
- **¿`ARG` o `ENV`?** `ARG` solo existe al construir; `ENV` también existe dentro del contenedor en marcha.
- **¿Qué es Docker Hub?** El registro público de imágenes por defecto. El nombre de usuario forma parte de la imagen (`leinadesp/web-propia`).
- **¿Qué significa `latest`?** Es la etiqueta por defecto; no tiene por qué ser la última versión, solo es la que se llama así. En producción conviene fijar una versión.
- **¿Qué hace `docker run -d --name x -p 127.0.0.1:8080:80 imagen`?** Crea y arranca en segundo plano un contenedor llamado `x` y publica su puerto 80 en el 8080 del servidor, solo en local.
- **¿Qué diferencia hay entre `docker stop` y `docker rm`?** `stop` para el contenedor, que sigue existiendo; `rm` lo borra (y solo si está parado, salvo `-f`).
- **¿Cómo ver qué ocurre dentro de un contenedor?** `docker logs`, `docker exec -it nombre sh`, `docker inspect` y `docker stats`.
- **¿Para qué sirve `restart: unless-stopped`?** El contenedor vuelve a arrancar solo con el servidor o si falla, salvo que se haya parado a mano.
- **¿Diferencia entre `docker run` y `docker compose up`?** `run` crea un único contenedor con sus flags; `compose up` levanta todos los servicios del YAML (por ejemplo nginx y php) con una red propia donde se ven por nombre.
- **¿`docker compose stop` o `docker compose down`?** `stop` solo para los contenedores; `down` los para y los borra junto con la red, pero no los volúmenes (salvo con `-v`).
- **¿Qué es `docker compose` y qué ventaja tiene?** Describe varios servicios en un YAML versionable y los levanta con un comando, con una red propia y resolución de nombres.
- **¿Qué es `HEALTHCHECK`?** Un comando que Docker repite para saber si el servicio responde; el estado pasa de `starting` a `healthy` o `unhealthy`.
- **¿Por qué no es seguro ejecutar como root dentro del contenedor?** Si alguien escapa del contenedor, lo hace con ese usuario. Se prefiere `USER` con uno sin privilegios.
- **¿Qué pasa con los datos al borrar un contenedor?** Los de su capa de escritura se pierden; los de un volumen o un bind mount no.
- **¿Diferencia entre monolito y microservicios?** El monolito se despliega y escala entero; los microservicios, por separado, a costa de más complejidad operativa.
- **¿Por qué Apache en el 8888 y no en el 80?** Porque el 80 y el 443 son del proxy, y el 80 lo necesita Let's Encrypt.
- **¿Por qué el certificado va antes que nginx?** Porque nginx necesita los ficheros del certificado para escuchar en el 443.
- **¿`standalone` o `webroot`?** `standalone` levanta un servidor temporal y necesita el 80 libre; `webroot` deja el fichero de validación en un servidor que ya funciona.
- **¿`reload` o `restart`?** `reload` relee sin cortar; `restart` para y arranca, y es necesario con módulos o `Listen` nuevos.
- **¿Volumen o bind mount?** Volumen para datos que gestiona Docker; bind mount para ficheros del servidor que se editan a mano.
- **¿`EXPOSE` abre el puerto?** No, solo lo declara.
- **¿Por qué `-p 127.0.0.1:8085:80`?** Para que no sea accesible desde Internet.
- **¿Qué es un Proxy Host de npm?** Una regla: peticiones para este nombre, reenviadas a este contenedor y puerto.
- **¿Por qué el puerto 81 se cierra al final?** Porque es el panel por HTTP sin cifrar; se publica antes con su propio subdominio y certificado.
- **¿Por qué el host de npm apunta al puerto 80 y no al 8087 o al 8089?** Porque npm llega al contenedor por la red `proxy` y su puerto interno es el 80; el 8087 o el 8089 es solo el puerto publicado en el servidor.
- **¿Qué pasa con la conexión a la red `proxy` si recreo el contenedor?** Se pierde si se hizo con `docker network connect`. Hay que declarar la red como externa en el Compose.
- **¿Por qué `docker push` no sube toda la imagen otra vez?** Porque las capas que ya existen en Docker Hub se reutilizan (*Mounted from*) y solo se suben las nuevas.
- **¿Cómo se actualiza una web empaquetada en una imagen?** Se regenera el contenido, se construye la imagen con una etiqueta nueva y se vuelve a hacer `docker compose up -d`.
- **¿Cómo se cambia la subred de la red bridge por defecto?** Con la clave `bip` de `/etc/docker/daemon.json` y reiniciando Docker; afecta a todo. Sin tocar Docker: una red propia con `--subnet` y `--gateway`.
- **¿Qué hace `docker compose down` con los volúmenes?** Borra contenedores y red, pero no los volúmenes; solo `down -v` los borra.
- **¿Se puede tener un certificado comodín con Nominalia?** Hace falta el reto DNS-01 y una API de DNS; Nominalia no figura entre los proveedores de npm. Alternativas: mover el DNS a un proveedor con API (como Cloudflare), usar ACME-DNS con un CNAME o hacerlo a mano cada 90 días.
- **¿Por qué no meter las contraseñas en la imagen?** Porque la imagen es pública y se leen con `docker history`; se pasan con `-e` al crear el contenedor.

## Fuentes
- [Let's Encrypt: tipos de reto (HTTP-01 y DNS-01)](https://letsencrypt.org/docs/challenge-types/)
- [Certbot: documentación y manual de comandos](https://eff-certbot.readthedocs.io/en/stable/man/certbot.html)
- [NGINX: proxy inverso](https://docs.nginx.com/nginx/admin-guide/web-server/reverse-proxy/)
- [Apache: `mod_dav`](https://httpd.apache.org/docs/2.4/mod/mod_dav.html)
- [RFC 4918: WebDAV](https://www.rfc-editor.org/rfc/rfc4918)
- [Nginx Proxy Manager: instalación](https://nginxproxymanager.com/setup/)
- [Docker: volúmenes](https://docs.docker.com/engine/storage/volumes/) y [bind mounts](https://docs.docker.com/engine/storage/bind-mounts/)
- [Docker: publicar puertos](https://docs.docker.com/engine/network/port-publishing/)
- [Docker: referencia del Dockerfile](https://docs.docker.com/reference/dockerfile/)
- [Docker Compose: documentación](https://docs.docker.com/compose/)
- [Uptime Kuma](https://github.com/louislam/uptime-kuma) y [osTicket](https://docs.osticket.com/)
- Mis imágenes en [Docker Hub](https://hub.docker.com/u/leinadesp)
