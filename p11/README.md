# P11. El misterio de la Cripta Digital
<!-- etiquetas: WebDAV, Apache, MariaDB, túneles SSH, CTF, Python -->

## Objetivo
Un mini-CTF de sistemas: montar un servidor **WebDAV** con autenticación, resolver retos con comandos WebDAV, auditar y endurecer el servidor, y llegar a una base de datos que no está expuesta a Internet usando **túneles SSH**.

## Cómo funciona
Hay tres equipos. La base de datos vive en un servidor privado que nunca abre un puerto de entrada:

```text
  PC (cliente)                 Servidor intermedio              Servidor de base de datos
 ┌──────────────┐  túnel -L   ┌──────────────────────┐ túnel -R ┌──────────────────────┐
 │ 127.0.0.1    │ ══════════▶ │ 127.0.0.1:3307       │ ◀═══════ │ 127.0.0.1:3306       │
 │   :3307      │   (SSH 22)  │ (extremo del inverso)│  (sale   │ MariaDB en Docker    │
 │ exorcismo.py │             │ Apache + WebDAV      │   desde  │ publicada solo en    │
 │ DBeaver      │ ══ -D 1080  │ «La Cripta»          │   aquí)  │ el loopback          │
 └──────────────┘   SOCKS5    └──────────────────────┘          └──────────────────────┘
```

El túnel **inverso** lo inicia el servidor de la base de datos, hacia fuera, y abre un puerto en el intermedio. Por eso no hace falta abrir ningún puerto de entrada en el cortafuegos ni en las listas de la nube.

## Qué hice
1. **Base de datos:** MariaDB en Docker con DDL, DML y DCL. Una cuenta de solo lectura que solo puede insertar en una tabla de registro (mínimo privilegio).
2. **Servidor WebDAV** con Apache en el intermedio: módulos `dav` y `dav_fs`, usuarios con `htpasswd` (bcrypt) y autenticación Basic.
3. **Clientes:** `cadaver` y Cyberduck.
4. **Retos:** descargar y unir ficheros, bloquear un recurso con `LOCK` y subir ficheros a una carpeta.
5. **Auditoría y endurecimiento:** leer los métodos HTTP en `access.log` y limitarlos con `<Limit>` y `<LimitExcept>`.
6. **Túneles:** inverso, local y dinámico (SOCKS5) hasta la base de datos, que consulto con un script de Python y con DBeaver.

## Comandos y configuración clave
WebDAV amplía HTTP con `PROPFIND` (listar), `MKCOL` (crear carpeta), `COPY`, `MOVE`, `LOCK` y `UNLOCK`. Los comandos de `cadaver` se corresponden con esos métodos:

| Orden | Método | Qué hace |
|---|---|---|
| `ls` | PROPFIND | Lista el remoto |
| `put` / `get` | PUT / GET | Sube / baja un fichero |
| `mkcol` | MKCOL | Crea una carpeta (201 Created) |
| `lock` / `unlock` | LOCK / UNLOCK | Bloquea / libera (200 / 204) |

Endurecimiento: los usuarios normales solo leen y un administrador escribe.

```apache
<Directory /var/www/webdav/cripta>
    DAV On
    AuthType Basic
    AuthName "La Cripta Digital"
    AuthUserFile /etc/apache2/.htpasswd-cripta        # fuera del DocumentRoot
    AuthzSendForbiddenOnFailure On                    # 403 en lugar de 401
    <Limit GET HEAD OPTIONS PROPFIND>
        Require valid-user
    </Limit>
    <LimitExcept GET HEAD OPTIONS PROPFIND>           # todos los demás: PUT, MKCOL, LOCK...
        Require user administrador
    </LimitExcept>
</Directory>
```

Túnel inverso, lanzado desde el servidor de la base de datos y mantenido por un servicio de systemd:

```bash
ssh -N -i /root/.ssh/clave_tunel -o ExitOnForwardFailure=yes -o ServerAliveInterval=30 \
    -R 127.0.0.1:3307:127.0.0.1:3306 tunel@IP_DEL_SERVIDOR
```

Y el bloque del cliente, en `~/.ssh/config`:

```text
Host tunel-bd
    HostName IP_DEL_SERVIDOR
    LocalForward 3307 127.0.0.1:3307      # base de datos
    LocalForward 8088 127.0.0.1:80        # WebDAV sin abrir el 80 al exterior
    DynamicForward 1080                   # proxy SOCKS5
    ExitOnForwardFailure yes
    ServerAliveInterval 30
```

| Túnel | Opción | En esta práctica |
|---|---|---|
| Local | `-L` | El PC abre el 3307 y el 8088, que salen por el intermedio |
| Inverso | `-R` | El servidor de la base de datos abre un puerto en el intermedio que vuelve a su MariaDB |
| Dinámico | `-D` | Proxy SOCKS5 en el 1080: cada conexión elige destino y lo resuelve el intermedio |

## Seguridad del túnel inverso
- El usuario del túnel no tiene shell (`nologin`) ni contraseña.
- Su clave en `authorized_keys` lleva `restrict,port-forwarding,permitlisten="127.0.0.1:3307"`: no da terminal ni agente y **solo** puede abrir ese puerto.
- `sshd` necesita `AllowTcpForwarding yes` y `GatewayPorts no`, para que el puerto quede solo en `127.0.0.1`.
- El servicio se reinicia solo (`Restart=always`).

## Problemas y soluciones
| Problema | Causa | Solución |
|---|---|---|
| Las escrituras daban 403 | WebDAV escribe con los permisos de Apache y la carpeta era de `root` | Propietario `www-data` |
| Un usuario sin permiso recibía 401 y `cadaver` pedía la contraseña otra vez | Apache responde 401 por defecto a quien se autentica pero no cumple un `Require user` | `AuthzSendForbiddenOnFailure On` para devolver 403 |
| Otra sesión no podía borrar ni subir un fichero | Estaba bloqueado: **423 Locked** | Un bloqueo exige el token en la cabecera `If` |
| `cadaver` no liberaba los bloqueos al salir | No lo hace solo | Recuperar el token con un `PROPFIND` de `lockdiscovery` y hacer `unlock` |
| Cyberduck decía «completada» tras un error | La ventana de transferencias no lo refleja | Actualizar y ver que el fichero no está |
| Dos servicios querían el 80 | Apache y otro contenedor | Parar el contenedor (`stop`, no `rm`) |
| No se veía la IP del PC en el servidor | El servidor ve la puerta de enlace de la red de Docker | Es la prueba de que el tráfico llega por el túnel |

## Cómo lo comprobé
- `curl -i` al WebDAV sin credenciales devuelve **401**; con un usuario correcto y `PROPFIND`, **207**.
- Nueve pruebas con `curl` tras endurecer: los usuarios normales leen y no escriben; el administrador escribe.
- `grep "PROPFIND\|MKCOL\|LOCK\|PUT" access.log` muestra qué hizo cada usuario. El registro va en **UTC**.
- Con el túnel abierto, un script de Python con **PyMySQL** consulta la base y, con **PySocks**, lo hace también por el proxy SOCKS5. DBeaver conecta a `127.0.0.1` y un `DELETE` da el error **1142**.
- Cada consulta del script queda en un registro local y en la tabla de registro de la base de datos.

## Resultado
La base de datos nunca se expone a Internet y se consulta desde el PC por el túnel. El servidor WebDAV deja rastro de cada operación en el registro.

## Lo aprendido
- Un túnel inverso saca un servicio de una red privada sin tocar el cortafuegos de entrada.
- El control de acceso por método HTTP es una forma sencilla de aplicar el mínimo privilegio.
- El registro de accesos permite reconstruir qué hizo cada usuario.
- Un socket SOCKS se puede entregar a una librería de base de datos que no lo trae de serie.

## Fuentes
- [RFC 4918 (WebDAV)](https://datatracker.ietf.org/doc/html/rfc4918) · [Apache mod_dav](https://httpd.apache.org/docs/2.4/mod/mod_dav.html) · [ssh_config](https://man.openbsd.org/ssh_config) · [PyMySQL](https://pymysql.readthedocs.io/)
