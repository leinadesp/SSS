# P5. Apache Guacamole y Cockpit

## Objetivo
Instalar a mano Apache Guacamole, una pasarela para llegar por el navegador a máquinas por SSH, RDP o VNC, y probar Cockpit como otra solución de administración web.

## Qué hice
- Compilé `guacamole-server` (el demonio `guacd`) desde el código fuente.
- Instalé Tomcat 10 con la aplicación web y MariaDB como almacén de usuarios, conexiones y permisos (extensión JDBC).
- Creé un usuario administrador propio y dos conexiones SSH de prueba.
- Probé **Cockpit** como alternativa.

## Cómo encaja
Navegador → Tomcat (aplicación web, puerto 8080) → `guacd` (puerto 4822, solo local) → equipo de destino. La base de datos decide quién puede conectarse a qué.

## Comandos y conceptos clave
```
./configure --with-systemd-dir=/etc/systemd/system && make && make install
systemctl enable --now guacd
javax2jakarta guacamole.war /var/lib/tomcat10/webapps/guacamole.war
```

## Incidencias y soluciones
| Incidencia | Causa | Solución |
|---|---|---|
| `make install` no instala `guacd` | FreeRDP 3 marca una función como obsoleta | Compilar con `-Wno-error=deprecated-declarations` |
| La aplicación no funciona en Tomcat 10 | Usa `javax.*` y Tomcat 10 usa `jakarta.*` | Convertir con `javax2jakarta` |
| Error al abrir Guacamole | MariaDB exige TLS con certificado propio | `mysql-ssl-mode: disabled` (conexión local) |
| Error al abrir una conexión | `guacd` escucha en IPv6 y Tomcat probaba IPv4 | `guacd-hostname: ::1` |
| «Inicio fallido» | El SSH tenía las contraseñas desactivadas | Fichero `.d` que las permite solo para esta prueba |

## Resultado
Un panel web que abre terminales SSH de dos máquinas desde el navegador.

## Lo aprendido
- Las dependencias entre versiones (Java, Tomcat, FreeRDP) son lo que más tiempo lleva.
- Los errores de red entre componentes suelen venir de IPv4 frente a IPv6.
- Guacamole se parece a un túnel SSH, pero con interfaz y permisos por usuario.

## Fuentes
- [Manual de Apache Guacamole](https://guacamole.apache.org/doc/gug/) · [Cockpit](https://cockpit-project.org/documentation.html)
