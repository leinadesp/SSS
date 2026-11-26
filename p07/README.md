# P7. Guacamole con Docker en OCI
<!-- etiquetas: Docker, Compose, Guacamole, OCI, túnel SSH -->

## Objetivo
Desplegar Apache Guacamole con Docker Compose en una instancia de Oracle Cloud y llegar al panel **solo por un túnel SSH**, sin exponer ningún puerto web a Internet.

## Cómo funciona
```mermaid
flowchart TB
    PC["PC"] -->|"ssh -L 8080:127.0.0.1:8080<br/>puerto 22: el único abierto"| SSH["sshd"]
    subgraph OCI["Instancia OCI (Ubuntu ARM)"]
        SSH --> W["guacamole<br/>127.0.0.1:8080"]
        W --> G["guacd"]
        W --> P[("postgres")]
        subgraph NR["Red Docker «destino»"]
            DS["destino-ssh<br/>sin puertos publicados"]
        end
        G -->|"SSH :2222"| DS
    end
```

Tres servicios: `guacd` (habla SSH con el destino), PostgreSQL (usuarios y conexiones) y la aplicación web. El panel solo escucha en `127.0.0.1`, así que desde fuera no existe: se llega por el puerto 22 con un túnel local.

## Qué hice
1. Instalé Docker y Compose desde el repositorio oficial con un script.
2. Creé el proyecto en `/stacks/guacamole` (en la raíz, no en el home) con los tres servicios.
3. Saqué las credenciales a un `.env` con permisos 600; el YAML solo usa variables.
4. Generé el esquema de la base de datos con la propia imagen y lo monté para que PostgreSQL lo aplique al crearla.
5. Publiqué el panel solo en `127.0.0.1:8080` y entré con un túnel local.
6. Creé un usuario propio y deshabilité el inicio de sesión del administrador por defecto.
7. **Ejercicio adicional:** una conexión SSH desde Guacamole a un contenedor en **otra red de Docker**.

## Comandos y configuración clave
```bash
docker compose up -d ; docker compose ps
ss -tlnp                                   # el 8080 solo en 127.0.0.1
ssh -L 8080:127.0.0.1:8080 usuario@IP_DEL_SERVIDOR
docker buildx imagetools inspect guacamole/guacamole:1.6.0     # ¿hay imagen para arm64?
```

```yaml
guacamole:
  image: guacamole/guacamole:1.6.0
  depends_on: [guacd, postgres]
  environment:
    GUACD_HOSTNAME: guacd
    POSTGRESQL_HOSTNAME: postgres
    POSTGRESQL_DATABASE: ${POSTGRES_DB}          # vienen del .env (permisos 600)
    POSTGRESQL_USER: ${POSTGRES_USER}
    POSTGRESQL_PASSWORD: ${POSTGRES_PASSWORD}
  ports:
    - "127.0.0.1:8080:8080"                      # solo accesible desde el propio servidor
```

Aislamiento de redes para el ejercicio adicional:

```bash
docker exec guacamole getent hosts destino-ssh   # código 2: no resuelve
docker exec guacd getent hosts destino-ssh       # devuelve la IP: guacd sí llega
```

`guacd` es el único conectado a las dos redes, y es **él** quien abre la conexión SSH, no el contenedor web. Los demás servicios no tienen ruta hasta el destino.

## Problemas y soluciones
| Problema | Causa | Solución |
|---|---|---|
| `exec format error` | La imagen `latest` era para x86 y la instancia es ARM | Fijar una versión con soporte arm64 |
| Puerto accesible desde fuera pese al cortafuegos | Docker inserta sus propias reglas y se salta `ufw` con `0.0.0.0` | Publicar solo en `127.0.0.1` |
| El usuario de la base no cambiaba | PostgreSQL solo aplica usuario y contraseña al inicializar un volumen nuevo | `docker compose down -v` antes de recrear |
| El esquema SQL no se repetía | Solo se ejecuta al crear la base | Igual: `down -v` |
| «Inicio fallido» en la conexión al destino | La contraseña del `.env` tenía un carácter con tilde que no se copió igual | Corregirla y `up -d --force-recreate` del destino |
| El túnel con otro cliente no usaba mi clave | No deja elegirla en ese diálogo | Convertirla a `.ppk` y cargarla en el agente |

## Cómo lo comprobé
- Con el túnel cerrado, `curl -m 5` a la IP pública da **timeout**, y el navegador `ERR_CONNECTION_TIMED_OUT`.
- La lista de seguridad de OCI solo abre el 22 a Internet; el 8080 no aparece.
- Con el túnel abierto, el panel carga en `http://localhost:8080/guacamole`.
- El aislamiento de redes se comprobó con los dos `getent` de arriba.

## Resultado
Un Guacamole accesible solo a través del puerto 22 del servidor, con un destino SSH aislado en otra red de Docker.

## Lo aprendido
- Un puerto publicado en Docker no se protege como uno normal: conviene limitarlo a `127.0.0.1`.
- Cada servicio debería estar solo en las redes que necesita.
- Las credenciales van en un `.env` con permisos restringidos, no en el YAML.
- Hay que comprobar que la imagen tiene soporte para la arquitectura de la máquina.

## Preguntas que pueden salir
| Pregunta | Respuesta corta |
|---|---|
| ¿Por qué Guacamole publica `127.0.0.1:8080` y no `8080`? | Para que solo sea accesible desde el propio servidor. Docker se salta el cortafuegos del equipo al publicar en `0.0.0.0`. |
| ¿Qué es `localhost` en `localhost:8080` del navegador? | Tu propio PC, donde el proceso `ssh` abre el puerto. El `127.0.0.1` del túnel es el del servidor. |
| ¿Por qué se fija la versión de la imagen? | La `latest` era para x86 y la instancia es ARM: daba `exec format error`. |
| ¿Por qué hace falta `down -v` para repetir el esquema? | PostgreSQL solo ejecuta el contenido de `initdb` al crear un volumen vacío. |
| ¿Quién abre la conexión SSH al destino? | `guacd`, no el contenedor web. Por eso es el único conectado a las dos redes. |
| ¿Por qué las credenciales van en un `.env`? | Para no dejar usuarios ni contraseñas por defecto en el YAML, y limitarlas con permisos 600. |

## Fuentes
- [Guacamole en Docker](https://guacamole.apache.org/doc/gug/guacamole-docker.html) · [Docker Compose](https://docs.docker.com/compose/) · [Docker y cortafuegos](https://docs.docker.com/engine/network/packet-filtering-firewalls/)
