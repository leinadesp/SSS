# P7. Guacamole con Docker en OCI

## Objetivo
Desplegar Apache Guacamole con Docker Compose en una instancia de Oracle Cloud y llegar al panel **solo por un túnel SSH**, sin exponer ningún puerto web.

## Qué hice
- Instalé Docker y Compose desde el repositorio oficial con un script.
- Monté el proyecto en `/stacks/guacamole` con tres servicios: `guacd`, PostgreSQL y la aplicación web.
- Saqué las credenciales a un `.env` con permisos 600 y generé el esquema de la base de datos con la propia imagen.
- Publiqué el panel solo en `127.0.0.1:8080` y accedí con un túnel local.
- Ejercicio adicional: una conexión SSH desde Guacamole a un contenedor en **otra red de Docker**.

## Comandos y conceptos clave
```
docker compose up -d ; docker compose ps
ss -tlnp                                  # el 8080 solo en 127.0.0.1
ssh -L 8080:127.0.0.1:8080 usuario@IP_DEL_SERVIDOR
docker exec guacd getent hosts destino-ssh
```
```yaml
ports:
  - "127.0.0.1:8080:8080"     # solo accesible desde el propio servidor
```

## Decisiones e incidencias
- **`exec format error`:** la imagen `latest` era para x86 y la instancia es ARM. Se fijó una versión con soporte arm64.
- **Publicar en `127.0.0.1`:** Docker inserta sus propias reglas y puede saltarse el cortafuegos del equipo con `0.0.0.0`.
- **El esquema SQL solo se aplica al crear la base:** para repetirlo hay que usar `docker compose down -v`.
- **Redes de Docker:** `guacd` es el único conectado a las dos redes, así que es el único que llega al contenedor de destino. Los demás servicios no tienen ruta hasta él.

## Resultado
Un Guacamole accesible solo a través del puerto 22 del servidor, con un destino SSH aislado en otra red.

## Lo aprendido
- Un puerto publicado en Docker no se protege como uno normal: conviene limitarlo a `127.0.0.1`.
- Cada servicio solo debería estar en las redes que necesita.
- Las credenciales van en un `.env`, no en el YAML.

## Fuentes
- [Guacamole en Docker](https://guacamole.apache.org/doc/gug/guacamole-docker.html) · [Docker Compose](https://docs.docker.com/compose/)
