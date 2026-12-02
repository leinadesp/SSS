# Instalación de una nueva versión del kernel Linux en Ubuntu Server 24.04
<!-- etiquetas: Kernel, Ubuntu Server, dpkg, wget -->
<!-- fecha: 2025-11-16 18:26 -->

## Objetivo
Actividad 2.1.C. Instalar una nueva versión del kernel en Ubuntu Server 24.04 y comprobar que el sistema arranca con ella.

## Cómo funciona
El kernel puede encontrarse en versión bruta u oficial (*vanilla*), sin parches y sin adaptar a la distribución. Compilarlo es un proceso bastante complejo, así que aquí se usa la versión ya adaptada a la distribución, con sus parches aplicados, en forma de paquetes `.deb`.

```mermaid
flowchart LR
    A["uname -a<br/>lsb_release -a"] --> B["Web de kernels de Ubuntu<br/>elegir versión"]
    B --> C["wget<br/>los 4 ficheros .deb"]
    C --> D["sudo dpkg -i linux-*.deb"]
    D --> E["Reiniciar"]
    E --> F["uname -a<br/>kernel nuevo"]
```

El kernel se carga al arrancar, por eso hace falta reiniciar para empezar a usar el nuevo.

## Qué hice
1. Partí de la **instantánea original** de la primera actividad y creé una nueva colgando directamente de ella.
2. Arranqué y ejecuté `sudo apt update`, y volví a instalar el servidor SSH para usar Bitvise y pegar comandos con comodidad.
3. Miré la versión del kernel con `uname -a` y la de la distribución con `lsb_release -a`.
4. En la [web de kernels de Ubuntu](https://kernel.ubuntu.com/~kernel-ppa/mainline/) busqué la **penúltima versión disponible**, sin tener en cuenta las que llevan `rc` en el nombre.
5. Descargué con `wget` los **4 ficheros necesarios**, los correspondientes a la arquitectura de mi VM.
6. En la carpeta de descarga instalé todos con `sudo dpkg -i linux-*.deb`.
7. Comprobé que no aparecían mensajes de error y reinicié.
8. Con `uname -a` verifiqué la versión nueva y tomé una instantánea final.

## Comandos y configuración clave
```bash
sudo apt update
sudo apt install openssh-server
uname -a                                     # versión del kernel instalado
lsb_release -a                               # versión de la distribución
wget URL_DEL_PAQUETE.deb                     # los 4 ficheros del kernel elegido
sudo dpkg -i linux-*.deb
sudo reboot
uname -a                                     # kernel nuevo
```

Los cuatro ficheros de un kernel de esa web son normalmente las cabeceras (dos paquetes), la imagen del kernel y los módulos.

| Estado | Versión del kernel |
|---|---|
| Kernel anterior | 6.8.0-87-generic |
| Kernel nuevo | 6.17.0-061707-generic |

## Problemas y soluciones
Sin incidencias. Antes de reiniciar se comprobó que `dpkg` no mostraba ningún mensaje de error.

| Punto de atención | Qué hacer |
|---|---|
| Versiones `rc` | Descartarlas: son candidatas, no versiones finales |
| Arquitectura | Descargar los ficheros que correspondan a la de la VM |

## Cómo lo comprobé
- `uname -a` antes y después del reinicio: la versión cambia de 6.8.0-87-generic a 6.17.0-061707-generic.
- El sistema arranca con normalidad y se puede acceder al terminal.

## Resultado
Ubuntu Server 24.04 funcionando con un kernel más nuevo que el que traía.

## Lo aprendido
- Para instalar un kernel distinto basta con descargar sus paquetes e instalarlos con `dpkg`; no hace falta compilarlo.
- Se elige una versión final (sin `rc`) y de la arquitectura propia.
- Un cambio de kernel se verifica con `uname -a` tras reiniciar.
- Las instantáneas permiten volver al estado inicial si algo sale mal.

## Preguntas que pueden salir
| Pregunta | Respuesta corta |
|---|---|
| ¿Qué es un kernel *vanilla*? | La versión oficial sin parches y sin adaptar a la distribución |
| ¿Por qué no compilar el kernel? | Es un proceso complejo; se usa la versión ya adaptada a la distribución |
| ¿Por qué se descartan las versiones `rc`? | Son *release candidates*, no versiones finales |
| ¿Cómo se ve el kernel instalado? | Con `uname -a` |
| ¿Por qué hay que reiniciar? | El kernel se carga al arrancar el sistema |
| ¿Cómo se instalan los paquetes descargados? | Con `sudo dpkg -i linux-*.deb` |

## Fuentes
- [Kernels de Ubuntu (mainline)](https://kernel.ubuntu.com/~kernel-ppa/mainline/)
