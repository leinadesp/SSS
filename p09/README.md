# P9. Docker en instancias OCI
<!-- etiquetas: Oracle Cloud, OCI, Docker, Compose, nginx, SSH -->

## Objetivo
Llevar a una instancia de Oracle Cloud lo que antes se hacía con máquinas virtuales (acceso, red, instancia, SSH con clave) y desplegar encima un servidor web con Docker y Docker Compose.

## Cómo funciona
```mermaid
flowchart TB
    I(("Internet")) --> IGW["Puerta de enlace<br/>de Internet"]
    subgraph VCN["VCN: red virtual privada"]
        IGW --> SL["Lista de seguridad<br/>filtra puerto y origen"]
        SL --> SUB["Subred pública"]
        SUB --> INS["Instancia Ubuntu ARM"]
        INS --> SSH["SSH :22"]
        INS --> DK["Docker: nginx :80"]
    end
```

La **VCN** es la red virtual privada de OCI. Una subred es **pública** si su ruta `0.0.0.0/0` sale por la puerta de enlace de Internet. La **lista de seguridad** filtra por puerto y origen: es el primer cortafuegos, antes del de la máquina.

## Qué hice
1. Elegí la **región principal** (es permanente y contiene el dominio de identidad), la más cercana y dentro de la UE, y activé la **verificación en dos pasos** con la app móvil.
2. Usé la VCN y la subred pública existentes, con una lista de seguridad que solo abre SSH, HTTP y el puerto de la VPN.
3. Trabajé con una instancia Ubuntu ARM de la capa gratuita (**Always Free**). La segunda no se pudo crear por falta de capacidad: un script la reintenta cada 5 minutos.
4. Entré por SSH con clave desde PowerShell y Bitvise, y creé un usuario adicional con su propia clave.
5. Instalé Docker y Compose desde el repositorio oficial y lancé **nginx** con `docker run` y con Compose en `/stacks/nginx`.

## Comandos y configuración clave
```bash
ssh -i ~/.ssh/clave usuario@IP_DEL_SERVIDOR
ssh-keygen -R IP_DEL_SERVIDOR                   # borrar la huella para repetir la primera conexión
sudo usermod -aG docker usuario                 # solo se aplica en una sesión NUEVA
docker run -d --name nginx-prueba -p 80:80 nginx ; curl -I http://localhost
cd /stacks/nginx && docker compose up -d && docker compose ps && docker compose logs -f
```

Usuario adicional con su propia clave:

```bash
sudo adduser --disabled-password --gecos "" usuario2
sudo install -d -m 700 -o usuario2 -g usuario2 /home/usuario2/.ssh
echo "ssh-ed25519 AAAA... usuario2@instancia" | sudo tee /home/usuario2/.ssh/authorized_keys
sudo chown usuario2:usuario2 /home/usuario2/.ssh/authorized_keys ; sudo chmod 600 /home/usuario2/.ssh/authorized_keys
```

El reintento de la instancia que falta, desde la propia instancia, sin guardar claves de API:

```text
 bucle cada 5 min ──▶ OCI CLI con «instance principal» ──▶ ¿capacidad? sí: crea · no: espera
 (candado flock para que no haya dos a la vez)
```

- **Fingerprint:** hash SHA-256 de la clave pública del **servidor**. SSH la guarda en `known_hosts` y avisa si cambia (servidor reinstalado o intermediario). Cada tipo de clave tiene la suya.
- **Instance principal:** la propia instancia se identifica ante Oracle mediante un grupo dinámico y una política, y no hay claves de API en el disco.
- **MFA:** otra prueba además de la contraseña: app móvil, TOTP, SMS o correo, o llave FIDO (la más resistente).
- **Always Free:** hasta 4 OCPU y 24 GB en la serie A1, pero el límite real de esta cuenta era 2 núcleos y 12 GB.
- **YAML:** sangría con espacios (nunca tabuladores), pares `clave: valor` y listas con `-`.

## Problemas y soluciones
| Problema | Causa | Solución |
|---|---|---|
| «Capacidad insuficiente» al crear la segunda instancia | No hay capacidad A1 y la región solo tiene un dominio de disponibilidad | Script que reintenta cada 5 minutos |
| `permission denied` en el socket de Docker | La sesión conserva los grupos con los que entró | `exit` y volver a entrar, o `newgrp docker` |
| `port is already allocated` | Otro contenedor ya usaba el puerto 80 | `docker ps --filter publish=80`, `docker rm -f` y `docker compose down` |
| No se podía repetir la primera conexión SSH | La huella ya estaba guardada | `ssh-keygen -R IP_DEL_SERVIDOR` |
| Dos servicios queriendo el 80 | Solo uno puede escuchar en un puerto | Parar uno antes de arrancar el otro |

## Cómo lo comprobé
- `ssh` con clave a la instancia, y dentro `nproc` y `free -h` para ver los recursos.
- `http://IP_DEL_SERVIDOR` muestra «Welcome to nginx!».
- `groups` incluye `docker` y `docker ps` funciona sin `sudo`.
- El registro del script de reintento muestra «Sin capacidad» hasta que se crea.

## Resultado
Un servidor web nginx accesible desde Internet, desplegado con Docker, en una instancia a coste cero.

## Lo aprendido
- Una instancia en la nube es una máquina virtual más, pero con otra red y otras reglas de acceso.
- La capacidad no está garantizada ni en la capa gratuita.
- Los grupos del usuario se leen al iniciar sesión.
- `docker run` lanza un contenedor con opciones a mano; Compose describe uno o varios en un YAML versionable.

## Preguntas que pueden salir
| Pregunta | Respuesta corta |
|---|---|
| ¿Por qué la región principal es permanente y cómo se elige? | Contiene el dominio de identidad del arrendamiento. Se elige por latencia, hardware disponible, normativa (UE) y dominios de disponibilidad. |
| ¿Qué es MFA y qué métodos hay? | Otra prueba además de la contraseña: app móvil, TOTP, SMS o correo, llave FIDO y códigos de recuperación. |
| ¿Qué es una VCN, una subred pública y una lista de seguridad? | Red virtual privada en OCI. La subred es pública si sus rutas salen por la puerta de enlace de Internet. La lista de seguridad filtra por puerto y origen. |
| ¿Qué es el fingerprint? | Hash de la clave pública del servidor, para comprobar que es el que dice ser. |
| ¿Por qué no se pudo crear la segunda instancia? | No hay capacidad Ampere A1 y la región solo tiene un dominio de disponibilidad. Un script la reintenta. |
| ¿Por qué `usermod -aG docker` no funciona al momento? | Los grupos se leen al iniciar la sesión: hay que salir y volver a entrar. |
| ¿Qué diferencia hay entre `docker run` y Compose? | `run` lanza un contenedor con opciones a mano. Compose describe uno o varios en un YAML versionable y los gestiona con `up`, `down`, `ps` y `logs`. |

## Fuentes
- [Oracle Cloud Always Free](https://www.oracle.com/cloud/free/) · [Docker Engine en Ubuntu](https://docs.docker.com/engine/install/ubuntu/) · [Docker Compose](https://docs.docker.com/compose/)
