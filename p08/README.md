# P8. Bastionado con MariaDB
<!-- etiquetas: MariaDB, TLS, roles, auditoría, copias, restic, Docker -->

## Objetivo
Instalar una base de datos y dejarla segura para producción: menos superficie de ataque, cifrado, permisos por roles, auditoría y copias de seguridad que se hayan restaurado de verdad.

## Cómo funciona
Cada capa reduce un riesgo distinto:

```mermaid
flowchart TB
    C["Cliente"] --> F["Cortafuegos ufw<br/>solo la IP del cliente"]
    F --> T["TLS con CA propia<br/>IP en el SAN"]
    T --> A["Cuenta usuario@host<br/>ed25519 · REQUIRE SSL"]
    A --> R["Rol con<br/>mínimo privilegio"]
    R --> D[("Tabla o vista")]
    D -.-> L["server_audit: cada conexión<br/>y cada cambio queda registrado"]
```

Y las copias salen del servidor:

```mermaid
flowchart LR
    CT["Máquina de control<br/>programa la tarea"] -->|"orden por SSH"| DB["Servidor MariaDB<br/>vuelca, cifra y envía"]
    DB -->|"copia cifrada<br/>clave SSH con restrict"| EX[("Servidor externo<br/>solo recibe")]
```

## Qué hice
1. **MariaDB nativa** en una máquina Debian y otra en **Docker** con Compose en una segunda máquina.
2. Bastionado de red y parámetros en un fichero propio y cortafuegos con `ufw`.
3. **TLS** con una CA propia y un certificado que incluye la IP en el SAN.
4. **Roles** (lectura, escritura, administración), usuarios con contraseña caducable y cifrado obligatorio, vistas seguras y auditoría.
5. **Copias de seguridad** lógicas, físicas y con herramientas externas, enviadas cifradas a otro servidor.
6. Optimización con índices y `EXPLAIN`, triggers y un script de administración.

## Comandos y configuración clave
Los parámetros van en `/etc/mysql/mariadb.conf.d/99-hardening.cnf`. MariaDB lee esa carpeta por orden alfabético y gana el último, así que no se toca el fichero original.

| Parámetro | Qué hace |
|---|---|
| `bind-address` | IP por la que escucha. **Si la IP no existe en la máquina, MariaDB no arranca** |
| `max_connections = 100` | Evita agotar conexiones (denegación de servicio) |
| `max_connect_errors = 10` | Bloquea el equipo tras 10 fallos seguidos (error 1129) |
| `wait_timeout = 300` | Cierra sesiones inactivas a los 5 minutos |
| `idle_transaction_timeout = 60` | Cierra transacciones abiertas sin actividad |
| `skip_name_resolve = ON` | No resuelve DNS de los clientes: las cuentas se definen con IP |
| `local_infile = 0` | Desactiva `LOAD DATA LOCAL` |

TLS con CA propia:

```bash
openssl genrsa -out ca-key.pem 4096
openssl req -new -x509 -nodes -days 3650 -key ca-key.pem -out ca-cert.pem -subj "/CN=CA-MariaDB"
openssl req -newkey rsa:4096 -nodes -keyout server-key.pem -out server-req.pem \
        -subj "/CN=servidor" -addext "subjectAltName=DNS:servidor,IP:IP_DEL_SERVIDOR"
openssl x509 -req -in server-req.pem -days 825 -CA ca-cert.pem -CAkey ca-key.pem -CAcreateserial \
        -out server-cert.pem -copy_extensions copy
```

Roles y cuentas:

```sql
CREATE ROLE app_readonly;  GRANT SELECT ON base.tabla TO app_readonly;
CREATE ROLE app_readwrite; GRANT app_readonly TO app_readwrite;
                           GRANT INSERT, UPDATE, DELETE ON base.tabla TO app_readwrite;

CREATE USER 'usuario'@'192.168.%' IDENTIFIED VIA ed25519 USING PASSWORD('CONTRASEÑA')
  REQUIRE SSL WITH MAX_USER_CONNECTIONS 5 PASSWORD EXPIRE INTERVAL 90 DAY;
GRANT app_readonly TO 'usuario'@'192.168.%';
SET DEFAULT ROLE app_readonly FOR 'usuario'@'192.168.%';   -- sin esto el rol no está activo
```

- MariaDB no tiene `pg_hba.conf`: el control es usuario + host + plugin + cortafuegos.
- `root` entra con `sudo mariadb` sin contraseña porque su cuenta usa `unix_socket`: solo vale el root del sistema.
- No hay seguridad por fila nativa: se emula con una vista `SQL SECURITY DEFINER` que filtra por `USER()`.
- Contra la inyección SQL: sentencias preparadas (`PREPARE ... EXECUTE ... USING`) y cuentas de aplicación sin privilegios globales.

Auditoría con `server_audit` (equivale a `pgaudit`):

```ini
plugin_load_add = server_audit
server_audit_logging = ON
server_audit_events = CONNECT,QUERY_DDL,QUERY_DCL,QUERY_DML_NO_SELECT
server_audit_file_path = /var/log/mysql/audit.log
```

Los accesos denegados no salen en el log de errores, sino en la auditoría como `FAILED_CONNECT` (códigos 1045, 1044 y 1142).

## Copias de seguridad
| | `backup.py` (lógica) | `mariadb-backup` (física) | `restic` |
|---|---|---|---|
| Guarda | Sentencias SQL de una base | Ficheros de datos de toda la instancia | Cualquier fichero, aquí el volcado |
| Incremental | No | Sí | Sí, por deduplicación |
| Cifrado | GPG, OpenSSL o 7-Zip | No lo trae | AES-256 integrado |
| Restaurar | Cargar el SQL (lento si es grande) | Sustituir la carpeta de datos (rápido) | Recuperar el fichero y cargarlo |

- **Incremental:** cambios desde la copia anterior, y hacen falta todas en orden. **Diferencial:** cambios desde la última completa, y bastan dos copias.
- La copia lógica comprueba el **SHA-256** antes de restaurar y se programa con un *timer* de systemd con `Persistent=true`, que la lanza al encender si la máquina estaba apagada.
- La copia sale a otro servidor con una **clave SSH propia** y la opción `restrict` (sin terminal, reenvíos ni agente). Una tarea automática no debe usar la clave personal.
- Con `restic`, de un volcado de 22,3 MiB solo se subieron 1,03 MiB. **Sin la contraseña del repositorio no se recupera nada.**

## Optimización y triggers
```sql
CREATE INDEX idx_usuario_estado ON registros_acceso (usuario, estado);
EXPLAIN SELECT ... ;      -- type=ALL recorre toda la tabla; ref y range usan índice
```

- Los índices **no son gratis**: ocupan espacio y cada `INSERT`, `UPDATE` o `DELETE` los mantiene.
- `ANALYZE TABLE` actualiza estadísticas; `OPTIMIZE TABLE` reconstruye y devuelve espacio (de 65,2 MB a 47,0 MB tras borrar filas).
- `innodb_flush_log_at_trx_commit = 1` se mantiene: cada confirmación queda en disco (ACID).
- **Triggers:** cinco sobre una tabla, dos `BEFORE` que validan y tres `AFTER` que anotan el cambio. Una sentencia inválida se rechaza con `SIGNAL`.

## En Docker
- La imagen oficial `mariadb:11.8` con toda la configuración en el `docker-compose.yml`.
- El puerto se publica como `127.0.0.1:3306:3306`: Docker se salta el cortafuegos del equipo con `0.0.0.0`.
- No hay TLS dentro del contenedor, así que las cuentas no llevan `REQUIRE SSL` y se acceden con un túnel SSH.
- Los datos van en un **volumen**: sin él, se pierden al borrar el contenedor.

## Problemas y soluciones
| Problema | Causa | Solución |
|---|---|---|
| MariaDB no arrancaba tras cambiar de red | `bind-address` con una IP que no existía | Script que cambia `bind-address`, certificado y regla de `ufw` a la vez |
| El usuario parecía no tener permisos | Rol concedido pero no activo | `SET DEFAULT ROLE` |
| La copia acababa en `/root` | Con `sudo`, `~` es `/root` | `sudo -H` y rutas absolutas |
| Un cliente gráfico no conectaba | Su conector no trae el plugin `ed25519` | Usar DBeaver con el controlador de MariaDB |
| El certificado no coincidía tras cambiar de IP | La IP va en el SAN | Reemitirlo con la misma CA y la misma clave |

## Cómo lo comprobé
- Conexión sin cifrar (`--skip-ssl`) rechazada, y con `--ssl-ca` correcta.
- Contraseña errónea y `DELETE` sin permiso: aparecen en `audit.log`.
- Restauración real: se borran tres filas (quedan 23), se restaura y vuelven las 26.
- Copia física: la incremental recupera hasta su punto, la diferencial el suyo y la completa solo el inicial.

## Resultado
Una base de datos que solo acepta conexiones cifradas desde los equipos permitidos, con permisos mínimos, auditoría y copias restauradas con éxito.

## Lo aprendido
- Una copia que no se ha restaurado no se puede considerar una copia.
- Una copia en el mismo servidor no protege de un fallo de disco ni de un ataque que lo cifre todo.
- Cada capa (red, cifrado, permisos, auditoría) reduce un riesgo distinto.
- Nativa para la base principal; Docker para el entorno de apoyo y las pruebas.

## Preguntas que pueden salir
| Pregunta | Respuesta corta |
|---|---|
| ¿Qué es el bastionado? | Reducir la superficie de ataque: cerrar puertos, quitar lo que no se usa y lo que viene por defecto, mínimo privilegio, cifrado y registro de la actividad. |
| ¿Por qué `root` de MariaDB no tiene contraseña? | Entra por `unix_socket`: solo vale el usuario root del sistema. Su contraseña es `invalid`. |
| ¿Por qué `ed25519` y no `mysql_native_password`? | `ed25519` usa curva elíptica (equivale a scram-sha-256). El otro guarda un doble SHA-1, equivalente a md5. |
| ¿Para qué sirve `SET DEFAULT ROLE`? | Para que el rol esté activo al iniciar sesión. Sin él el usuario tiene el rol concedido pero sin permisos efectivos. |
| ¿Cómo se hace seguridad por fila en MariaDB? | No existe de forma nativa. Se emula con una vista `SQL SECURITY DEFINER` que filtra por `USER()`. |
| ¿Dónde se ven los accesos fallidos? | En `audit.log` como `FAILED_CONNECT` (1045, 1044, 1142), no en el log de errores. |
| ¿Qué pasa si cambias de red y no tocas nada? | MariaDB no arranca (`bind-address` con una IP que no existe), el certificado no coincide y la regla de `ufw` no deja pasar al cliente. |
| ¿Diferencia entre copia incremental y diferencial? | Incremental: cambios desde la copia anterior, y hacen falta todas. Diferencial: cambios desde la última completa, y bastan dos. |
| ¿Por qué `restic` y no solo `backup.py`? | Deduplica, cifra y comprime, y las instantáneas no necesitan cadenas de copias. `backup.py` es un volcado lógico, portable pero completo cada vez. |
| ¿Por qué un *timer* de systemd mejor que cron? | Con `Persistent=true` lanza la copia al encender si la máquina estaba apagada, espera la red y registra en el diario. |
| ¿Qué hace `OPTIMIZE TABLE`? | Reconstruye la tabla y los índices y devuelve el espacio libre. Borrar filas por sí solo no reduce el fichero. |
| ¿Por qué `innodb_flush_log_at_trx_commit = 1`? | Cada confirmación queda en disco (ACID). Bajarlo acelera, pero se pueden perder transacciones. |

## Fuentes
- [Documentación de MariaDB](https://mariadb.com/kb/en/) · [mariadb-backup](https://mariadb.com/kb/en/mariabackup-overview/) · [restic](https://restic.readthedocs.io/) · [Duplicati](https://docs.duplicati.com/)
