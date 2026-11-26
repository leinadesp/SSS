# P8. Bastionado con MariaDB

## Objetivo
Instalar una base de datos y dejarla segura para producción: menos superficie de ataque, cifrado, permisos por roles, auditoría y copias de seguridad.

## Qué hice
- **MariaDB nativa** en una máquina Debian y otra en **Docker** con Compose en una segunda máquina.
- Bastionado de red y parámetros en un fichero propio (`99-hardening.cnf`) y cortafuegos con `ufw`.
- **TLS** con una CA propia y un certificado que incluye la IP en el SAN.
- **Roles** (solo lectura, escritura y administración), usuarios con contraseña caducable y cifrado obligatorio, vistas y auditoría (`server_audit`).
- **Copias de seguridad**: lógicas con scripts Python, físicas con `mariadb-backup` (completa, incremental y diferencial), `restic` y Duplicati. Enviadas cifradas a un servidor externo.
- Optimización con índices y `EXPLAIN`, triggers y un script de administración.

## Comandos y conceptos clave
```
mariadb-secure-installation
ss -tlnp | grep mariadbd                  # en qué IP escucha
openssl req -newkey rsa:4096 -nodes -keyout server-key.pem -out server-req.pem -addext "subjectAltName=IP:IP_DEL_SERVIDOR"
```
```sql
CREATE ROLE app_readonly;
GRANT SELECT ON base.tabla TO app_readonly;
CREATE USER 'usuario'@'192.168.%' IDENTIFIED VIA ed25519 USING PASSWORD('...') REQUIRE SSL;
SET DEFAULT ROLE app_readonly FOR 'usuario'@'192.168.%';
```
- Si `bind-address` apunta a una IP que la máquina no tiene, **MariaDB no arranca**.
- `SET DEFAULT ROLE` es imprescindible: sin él el rol está concedido pero no activo.
- MariaDB no tiene `pg_hba.conf`: el control es usuario + host + plugin + cortafuegos.
- Una copia en el mismo servidor no protege de un fallo de disco: se guarda también fuera, con la cuenta de destino limitada (`restrict`).
- En Docker el puerto se publica solo en `127.0.0.1` y se llega por túnel SSH.

## Resultado
Una base de datos que solo acepta conexiones cifradas desde los equipos permitidos, con permisos mínimos, auditoría y copias que se han restaurado con éxito.

## Lo aprendido
- Una copia que no se ha restaurado no se puede considerar una copia.
- Cada capa (red, cifrado, permisos, auditoría) reduce un riesgo distinto.
- Nativa para la base principal; Docker para el entorno de apoyo y las pruebas.

## Fuentes
- [Documentación de MariaDB](https://mariadb.com/kb/en/) · [restic](https://restic.readthedocs.io/) · [Duplicati](https://docs.duplicati.com/)
