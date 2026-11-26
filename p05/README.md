# P5. Apache Guacamole y Cockpit
<!-- etiquetas: Guacamole, Tomcat, MariaDB, Cockpit, SSH -->

## Objetivo
Instalar a mano Apache Guacamole, una pasarela para llegar por el navegador a otras máquinas por SSH, RDP o VNC, y probar Cockpit como otra solución de administración web.

## Cómo funciona
Guacamole es una pasarela «sin cliente»: no hay que instalar nada en el PC, basta un navegador. Se parece a un túnel SSH porque da acceso a servicios internos por un único punto de entrada.

```mermaid
flowchart LR
    NAV["Navegador"] --> TC["Tomcat 10<br/>aplicación web :8080"]
    TC --> GD["guacd :4822<br/>solo local"]
    GD --> DST["Equipo de destino<br/>SSH · RDP · VNC"]
    TC --> DB[("MariaDB<br/>usuarios, conexiones<br/>y permisos")]
```

| Componente | Función | Puerto |
|---|---|---|
| `guacd` (guacamole-server) | Habla SSH, RDP o VNC con el destino y lo traduce al protocolo de Guacamole | 4822, solo local |
| `guacamole.war` en Tomcat 10 | Cliente HTML5 y API REST | 8080, ruta `/guacamole` |
| MariaDB + extensión JDBC | Guarda quién puede conectarse a qué | 3306, solo local |

## Qué hice
1. Instalé las dependencias y **compilé `guacamole-server`** desde el código fuente.
2. Instalé **Tomcat 10** con la aplicación web y **MariaDB** como almacén (extensión JDBC).
3. Creé la base de datos, su usuario con permisos mínimos y las tablas con el esquema que trae la extensión.
4. Cambié la contraseña del administrador inicial y creé un usuario administrador propio.
5. Creé dos conexiones SSH de prueba y las abrí desde el navegador.
6. Instalé **Cockpit** en una máquina Rocky y lo comparé con Guacamole.

## Comandos y configuración clave
Compilar `guacd` y activarlo como servicio:

```bash
CFLAGS="-Wno-error=deprecated-declarations" ./configure --with-systemd-dir=/etc/systemd/system
make -j2 && make install && ldconfig
systemctl daemon-reload ; systemctl enable --now guacd
ss -tlpn | grep 4822                      # guacd escucha
```

Tomcat 10 usa `jakarta.*` y Guacamole trae `javax.*`, así que hay que convertir la aplicación y la extensión:

```bash
javax2jakarta guacamole.war /var/lib/tomcat10/webapps/guacamole.war
javax2jakarta guacamole-auth-jdbc-mysql.jar /etc/guacamole/extensions/guacamole-auth-jdbc-mysql.jar
```

`/etc/guacamole/guacamole.properties` (propietario `root:tomcat`, permisos 640):

```ini
guacd-hostname: ::1               # guacd escucha en IPv6; si se pone localhost, Tomcat prueba IPv4
guacd-port: 4822
mysql-driver: mariadb
mysql-hostname: 127.0.0.1
mysql-database: guacamole_db
mysql-username: usuario_guac
mysql-password: CONTRASEÑA
mysql-ssl-mode: disabled          # conexión local; con TLS y certificado propio Java daba error PKIX
```

## Problemas y soluciones
| Problema | Causa | Solución |
|---|---|---|
| `make install` no instala `guacd` | FreeRDP 3 marca una función como obsoleta y Guacamole compila con `-Werror` | `make distclean` y `-Wno-error=deprecated-declarations` |
| La aplicación no funciona en Tomcat 10 | `javax.*` frente a `jakarta.*` | Convertir con `javax2jakarta` |
| Pantalla de error al abrir Guacamole | MariaDB exige TLS y su certificado propio no es de confianza para Java | `mysql-ssl-mode: disabled` (conexión local) |
| Error interno al abrir una conexión | `guacd` escucha en `::1` y Tomcat probaba IPv4 | `guacd-hostname: ::1` |
| «Inicio fallido» en la conexión SSH | El destino tenía las contraseñas desactivadas | Un fichero `00-guacamole.conf` en `sshd_config.d` que las permite solo para la prueba |

El prefijo `00-` importa: sshd conserva el primer valor que lee de cada directiva. En un entorno real sería mejor dejar las contraseñas desactivadas y pegar la llave privada en la propia conexión.

## Cockpit, la otra solución
Interfaz web para administrar el servidor donde está instalada. Usa los usuarios reales del sistema (PAM), va por HTTPS en el puerto 9090 y se activa por socket de systemd: el servicio solo arranca cuando alguien entra.

```bash
dnf install -y cockpit
systemctl enable --now cockpit.socket
firewall-cmd --permanent --add-service=cockpit ; firewall-cmd --reload
```

| | Apache Guacamole | Cockpit |
|---|---|---|
| Objetivo | Llegar a muchas máquinas desde un punto | Administrar el servidor donde está |
| Usuarios | Propios, en base de datos | Los del sistema (PAM) |
| Instalación | Compleja: `guacd`, Tomcat y base de datos | Un paquete y un servicio |

## Cómo lo comprobé
- `ss -tlpn` para ver `guacd` en el 4822 y Tomcat en el 8080.
- Entrar en `/guacamole`, abrir las dos conexiones SSH y escribir en la terminal desde el navegador.
- Entrar en Cockpit con un usuario del sistema y ver los servicios y los logs.

## Resultado
Un panel web que abre terminales SSH de dos máquinas desde el navegador, y Cockpit funcionando en otra.

## Lo aprendido
- Las dependencias entre versiones (Java, Tomcat, FreeRDP) son lo que más tiempo lleva.
- Los errores de red entre componentes suelen venir de IPv4 frente a IPv6.
- Guacamole se parece a un túnel SSH, pero con interfaz y permisos por usuario.

## Preguntas que pueden salir
| Pregunta | Respuesta corta |
|---|---|
| ¿Por qué falló `make install` de `guacd`? | FreeRDP 3 declara obsoleta una función y Guacamole compila con `-Werror`. Se desactivó solo ese aviso como error. |
| ¿Por qué hay que convertir el WAR con `javax2jakarta`? | Tomcat 10 usa el espacio de nombres `jakarta.*` y Guacamole está compilado con `javax.*`. |
| ¿Para qué sirve la extensión JDBC? | Para guardar usuarios, grupos, conexiones y permisos en una base de datos en lugar de en un fichero. |
| ¿Por qué `guacd-hostname: ::1`? | `guacd` escucha en IPv6 y Tomcat resolvía `localhost` a IPv4. |
| ¿En qué se parece Guacamole a un túnel SSH? | Los dos dan acceso a servicios internos por un único punto de entrada. Guacamole añade interfaz web y permisos por usuario. |
| ¿Qué diferencia hay entre Guacamole y Cockpit? | Guacamole sirve para llegar a muchas máquinas desde un punto; Cockpit administra el servidor donde está instalado. |

## Fuentes
- [Manual de Apache Guacamole](https://guacamole.apache.org/doc/gug/) · [Cockpit](https://cockpit-project.org/documentation.html)
