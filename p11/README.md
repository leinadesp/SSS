# P11. El misterio de la Cripta Digital

## Objetivo
Un mini-CTF de sistemas: montar un servidor **WebDAV** con autenticación, resolver retos con comandos WebDAV, auditar y endurecer el servidor, y llegar a una base de datos con **túneles SSH**.

## Qué hice
- **Base de datos:** MariaDB en Docker en un servidor privado, con DDL, DML y permisos mínimos (solo lectura y un `INSERT` en la bitácora).
- **Servidor WebDAV** con Apache en otro servidor: módulos `dav` y `dav_fs`, usuarios con `htpasswd` (bcrypt) y autenticación Basic.
- **Clientes:** `cadaver` y Cyberduck.
- **Retos:** descargar y unir ficheros, bloquear un recurso con `LOCK` y subir ficheros a una carpeta.
- **Auditoría:** leer los métodos HTTP en `access.log` y **endurecer** con `<Limit>` y `<LimitExcept>`: los usuarios normales solo leen y un administrador escribe.
- **Túneles:** inverso desde el servidor de base de datos hacia el intermedio, local desde el PC y dinámico (SOCKS5).
- Un script en Python y DBeaver consultan la base de datos; y un diagrama en **Mermaid** resume la infraestructura.

## Comandos y conceptos clave
```
cadaver http://IP_DEL_SERVIDOR/cripta        # ls, put, get, mkcol, lock, unlock
ssh -N -R 127.0.0.1:3307:127.0.0.1:3306 usuario@IP_DEL_SERVIDOR      # túnel inverso
ssh -N alias-tunel                           # -L (base de datos), -L (web) y -D (SOCKS)
```
```apache
<Limit GET HEAD OPTIONS PROPFIND>   Require valid-user      </Limit>
<LimitExcept GET HEAD OPTIONS PROPFIND>   Require user administrador   </LimitExcept>
```
- **WebDAV** amplía HTTP con `PROPFIND`, `MKCOL`, `COPY`, `MOVE`, `LOCK` y `UNLOCK`.
- Un `LOCK` devuelve un token; sin él, otra sesión recibe **423 Locked**.
- La carpeta publicada debe ser de `www-data`, o las escrituras dan 403.
- Por defecto Apache da 401 a un usuario autenticado sin permiso; con `AuthzSendForbiddenOnFailure On` da **403**.
- **Túnel inverso:** el servidor de base de datos, en red privada, inicia la conexión saliente y abre un puerto en el intermedio. No se abre ningún puerto de entrada.
- La clave del túnel inverso está limitada (`restrict`, `permitlisten`) y el usuario no tiene shell.

## Resultado
La base de datos nunca se expone a Internet y se consulta desde el PC por el túnel. El servidor WebDAV deja rastro de cada operación en el registro.

## Lo aprendido
- Un túnel inverso permite sacar un servicio de una red privada sin tocar el cortafuegos de entrada.
- El control de acceso por método HTTP es una forma sencilla de aplicar el mínimo privilegio.
- El registro de accesos permite reconstruir qué hizo cada usuario.

## Fuentes
- [RFC 4918 (WebDAV)](https://datatracker.ietf.org/doc/html/rfc4918) · [Apache mod_dav](https://httpd.apache.org/docs/2.4/mod/mod_dav.html) · [Mermaid](https://mermaid.js.org/)
