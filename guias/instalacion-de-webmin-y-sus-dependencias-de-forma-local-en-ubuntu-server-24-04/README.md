# Instalación de Webmin y sus dependencias de forma local en Ubuntu Server 24.04
<!-- etiquetas: Webmin, Ubuntu Server, dpkg, VirtualBox, SSH, Bitvise -->
<!-- fecha: 2025-11-15 17:23 -->

## Objetivo
Actividad 2.1.A. Ver el papel que tienen las fases de instalación de aplicaciones en los sistemas actuales (implantación, actualización, parches, controladores y registro del sistema) instalando un Ubuntu Server 24.04 y, en él, **Webmin con sus dependencias de forma local**, con `dpkg` y sin repositorio.

## Cómo funciona
`dpkg` instala un paquete `.deb` que ya está en el equipo, pero **no resuelve dependencias**: si faltan, la instalación falla. `apt` sí las busca y las descarga. Aquí se combinan los dos: se sube el `.deb` de Webmin, `dpkg` se queja de lo que falta, `apt-get download` baja esos paquetes sin instalarlos y un último `dpkg -i` instala todo junto.

```mermaid
flowchart TB
    H["Equipo anfitrión<br/>descarga el .deb de Webmin"] -- "SFTP con Bitvise" --> S["Ubuntu Server<br/>carpeta sinapt"]
    S --> D1["sudo dpkg -i webmin_2.600_all.deb"]
    D1 -- "faltan dependencias" --> G["sudo apt-get download<br/>los 5 paquetes que faltan"]
    G --> D2["sudo dpkg -i *.deb"]
    D2 --> W["Webmin instalado<br/>se abre desde el navegador"]
```

## Qué hice
1. Creé una máquina virtual en VirtualBox con la ISO de **Ubuntu Server 24.04** en la unidad óptica y el adaptador de red en **Adaptador puente**.
2. **Iniciar** y recorrí el instalador:
   - Idioma (español).
   - Aviso de que hay una versión nueva: le digo que no, porque la práctica es con la 24.04.
   - Teclado y tipo de instalación.
   - Tarjeta de red por defecto (la del adaptador puente) y proxy en blanco.
   - Disco único por defecto (con el tabulador hasta *Hecho*) y resumen de particiones, que se confirma.
   - Credenciales: nombre de la máquina, usuario y contraseña.
   - OpenSSH: **sin instalarlo en el asistente**, se hace luego por comando. Sin interfaz gráfica: todo por consola.
3. Entré con las credenciales, apagué la máquina y tomé **dos instantáneas**.
4. Arranqué de nuevo y ejecuté `sudo apt update`, instalé `openssh-server` y miré la IP con `ip a`.
5. Abrí **Bitvise SSH Client** para acceder en remoto y poder copiar y pegar.
6. Descargué el paquete Debian de **Webmin** de su página oficial en el equipo anfitrión y lo subí por SFTP (Bitvise) a una carpeta llamada **sinapt**, creada en el servidor.
7. Intenté instalarlo con `sudo dpkg -i webmin_2.600_all.deb`: **falla por dependencias**.
8. Descargué las dependencias con `apt-get download` (muestra un mensaje de error, pero los paquetes quedan descargados en la carpeta) y lancé `sudo dpkg -i *.deb`, que instala dependencias y Webmin.
9. Entré en Webmin desde el navegador del anfitrión, con la IP del servidor.
10. Tomé otra instantánea.

## Comandos y configuración clave
```bash
sudo apt update
sudo apt install openssh-server
ip a                                          # IP de la máquina: IP_DEL_SERVIDOR
sudo dpkg -i webmin_2.600_all.deb             # falla: faltan dependencias
sudo apt-get download perl-openssl-defaults
sudo apt-get download libauthen-pam-perl
sudo apt-get download libnet-ssleay-perl
sudo apt-get download libio-pty-perl
sudo apt-get download unzip
sudo dpkg -i *.deb                            # dependencias y Webmin a la vez
```

| Elemento | Valor |
|---|---|
| Red de la VM | Adaptador puente |
| Carpeta en el servidor | `sinapt` |
| Paquete | `webmin_2.600_all.deb` |
| Dependencias que faltaban | `perl-openssl-defaults`, `libauthen-pam-perl`, `libnet-ssleay-perl`, `libio-pty-perl`, `unzip` |

Webmin se abre desde el navegador con la IP del servidor y su puerto; por defecto escucha en el 10000 con HTTPS (`https://IP_DEL_SERVIDOR:10000`).

## Problemas y soluciones
| Problema | Causa | Solución |
|---|---|---|
| `dpkg -i` no instala Webmin | Faltan dependencias y `dpkg` no las resuelve | Descargarlas con `apt-get download` y reinstalar |
| `apt-get download` muestra un error | Mensaje del propio comando, pero la descarga funciona | Comprobar que los `.deb` están en la carpeta y seguir |
| Buscar y subir cada dependencia por SFTP es lento | Hay que localizar cada paquete a mano | Bajarlas directamente en el servidor con `apt-get download` |
| OpenSSH no está tras la instalación | No lo instalé en el asistente | `sudo apt install openssh-server` |

## Cómo lo comprobé
- Tras `dpkg -i *.deb` se instalan las dependencias y Webmin.
- Desde el navegador del anfitrión, con la IP del servidor, carga Webmin.
- Las instantáneas permiten volver al estado anterior.

## Resultado
Webmin instalado y funcionando en Ubuntu Server 24.04 sin usar repositorios, con sus dependencias descargadas y reinstaladas.

## Lo aprendido
- `dpkg` instala lo que se le da; `apt` resuelve dependencias. Cuando se trabaja con paquetes sueltos, hay que traerlas a mano.
- Bitvise facilita copiar y pegar comandos y subir ficheros al servidor.
- Las instantáneas antes y después de cada actividad dejan puntos de retorno.

## Preguntas que pueden salir
| Pregunta | Respuesta corta |
|---|---|
| ¿Qué diferencia hay entre `dpkg` y `apt`? | `dpkg` instala paquetes `.deb` locales sin resolver dependencias; `apt` las busca, las descarga y las instala |
| ¿Por qué falló la primera instalación? | Faltaban dependencias de Webmin |
| ¿Qué hace `apt-get download`? | Descarga el `.deb` de un paquete a la carpeta actual sin instalarlo |
| ¿Para qué las instantáneas? | Para volver al estado de la máquina antes de una actividad |
| ¿Por qué el adaptador puente? | Da a la VM una IP de la red local y permite acceder a ella desde el anfitrión |
| ¿Para qué Bitvise? | Para entrar por SSH, copiar y pegar comandos y subir archivos por SFTP |

## Fuentes
- [Webmin](https://www.webmin.com/) · [Ubuntu Server](https://ubuntu.com/server)
