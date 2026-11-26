# P11. El misterio de la Cripta Digital
<!-- etiquetas: WebDAV, Apache, MariaDB, túneles SSH, CTF, Python -->

## Objetivo
Un mini-CTF de sistemas: montar un servidor **WebDAV** con autenticación, resolver retos con comandos WebDAV, auditar y endurecer el servidor, y llegar a una base de datos que no está expuesta a Internet usando **túneles SSH**.

## Cómo funciona
Hay tres equipos. La base de datos vive en un servidor privado que nunca abre un puerto de entrada:

```mermaid
flowchart TB
    subgraph PC["PC (cliente)"]
        PY["Script de Python<br/>PyMySQL + PySocks"]
        GUI["DBeaver"]
        BR["Navegador y cadaver"]
        LF["127.0.0.1:3307 · :8088 · :1080<br/>ssh -N tunel-bd"]
    end
    subgraph V1["Servidor intermedio"]
        SSHD["sshd :22<br/>único puerto abierto"]
        EXT["127.0.0.1:3307<br/>extremo del túnel inverso"]
        APA["Apache + WebDAV<br/>127.0.0.1:80 /cripta"]
    end
    subgraph V2["Servidor de la base de datos (red privada)"]
        SVC["Servicio systemd<br/>ssh -N -R 127.0.0.1:3307:127.0.0.1:3306"]
        DB[("MariaDB en Docker<br/>127.0.0.1:3306")]
    end
    NET{{"Internet"}}
    PY --> LF
    GUI --> LF
    BR --> LF
    LF -->|"① túnel SSH directo (-L / -D)"| SSHD
    SVC ==>|"② inicia el túnel inverso (-R), saliente por el 22"| SSHD
    SSHD --- EXT
    SSHD --- APA
    EXT -.->|"③ el tráfico vuelve por el túnel inverso"| SVC
    SVC --> DB
    NET -.-x|"3306 cerrado: no hay acceso directo"| DB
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

## Preguntas que pueden salir
| Pregunta | Respuesta corta |
|---|---|
| ¿Qué es WebDAV y qué métodos añade a HTTP? | Una extensión de HTTP (RFC 4918) que convierte el servidor en un almacén de ficheros: PROPFIND, PROPPATCH, MKCOL, COPY, MOVE, LOCK y UNLOCK. |
| ¿Qué comando de `cadaver` lista el remoto y cuál el local? | `ls` el remoto y `lls` el local, sin salir de la sesión. |
| ¿Qué significa un 423 y cómo se evita? | *Locked*: el recurso tiene un bloqueo y hay que mandar su token en la cabecera `If`. |
| ¿Por qué la carpeta publicada es de `www-data`? | Porque Apache escribe en disco con ese usuario. Con `root`, los PUT, MKCOL y MOVE darían 403. |
| ¿Por qué `htpasswd -B` y dónde se guarda el fichero? | Para usar bcrypt, no un hash débil. Fuera del DocumentRoot y con permisos 640 `root:www-data`. |
| ¿Diferencia entre `<Limit>` y `<LimitExcept>`? | `<Limit>` aplica la regla a los métodos listados; `<LimitExcept>` a todos los demás. |
| ¿Qué lleva `access.log` y en qué zona horaria? | IP, usuario autenticado, fecha, petición, código y agente. Va en UTC, una hora menos que en España en invierno. |
| ¿Para qué sirve el túnel inverso aquí? | El servidor de la base de datos está en red privada: inicia una conexión saliente y «saca» el 3306 abriendo un puerto en el intermedio. |
| ¿Por qué no hace falta abrir puertos de entrada? | La conexión es saliente, desde el servidor de la base de datos por el 22. Solo se necesita el 22 del intermedio. |
| ¿Qué IP de origen ve MariaDB? | La puerta de enlace de la red de Docker. No ve la IP del PC. |
| ¿Qué es SOCKS5 y cuándo hace falta PySocks? | Con `-D` no hay un puerto asignado a la base de datos: el script elige el destino y lo resuelve el intermedio. Con `-L` basta PyMySQL. |
| ¿Por qué DBeaver y no Cyberduck para la base de datos? | Cyberduck transfiere ficheros (SFTP, WebDAV); no habla SQL. |

## Fuentes
- [RFC 4918 (WebDAV)](https://datatracker.ietf.org/doc/html/rfc4918) · [Apache mod_dav](https://httpd.apache.org/docs/2.4/mod/mod_dav.html) · [ssh_config](https://man.openbsd.org/ssh_config) · [PyMySQL](https://pymysql.readthedocs.io/)
