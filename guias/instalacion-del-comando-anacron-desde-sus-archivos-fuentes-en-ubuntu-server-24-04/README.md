# Instalación del comando anacron desde sus archivos fuentes en Ubuntu Server 24.04
<!-- etiquetas: anacron, Ubuntu Server, Compilación, make, gcc -->
<!-- fecha: 2025-11-16 17:18 -->

## Objetivo
Actividad 2.1.B. Instalar el comando `anacron` **desde sus archivos fuentes**: descargarlos, modificarlos, compilarlos e instalarlos, y comprobar que los cambios hechos están en el programa instalado.

## Cómo funciona
Todo programa libre va acompañado de sus fuentes, así que se puede reconstruir compilándolo. El archivo de fuentes suele ser un comprimido `tgz` (tar comprimido con gzip) o `tar.bz2` (con bzip2). Contiene:

- El **código fuente**: archivos `.c`, `.h`, `.cpp`, según el lenguaje.
- A menudo un script `configure`, que genera el `Makefile` según el sistema y las opciones, e indica las dependencias que faltan.
- A veces un **`Makefile`**, que automatiza la compilación.

```mermaid
flowchart LR
    A["wget<br/>anacron_2.3.orig.tar.gz"] --> B["tar -xf<br/>descomprimir"]
    B --> C["Editar<br/>anacron.8 y main.c"]
    C --> D["make<br/>compilar"]
    D -- "error en gregor.c" --> E["Corregir isleap"]
    E --> D
    D --> F["sudo make install"]
    F --> G["anacron -V<br/>man anacron"]
```

## Qué hice
1. Partí de la **instantánea inicial** de la actividad anterior y creé otra antes de empezar.
2. Arranqué y ejecuté `sudo apt update && sudo apt upgrade`, y reinstalé `openssh-server`, que no estaba en la instantánea inicial.
3. En la [web de paquetes de Ubuntu](https://packages.ubuntu.com/) busqué `anacron`, con la versión que corresponde a mi Ubuntu Server, y descargué sus fuentes con `wget` desde un terminal remoto de Bitvise.
4. Descomprimí con `tar -xf` y entré en el directorio que crea.
5. Edité con `nano` el archivo **`anacron.8`**: al final, bajo la línea `.SH AUTHOR`, añadí un texto (mi nombre, la fecha).
6. Edité **`main.c`** en las líneas iniciales, con un texto parecido y el correo correcto.
7. Instalé el compilador y `make` con `sudo apt install gcc make`.
8. Ejecuté `make`: **dio un error**. Lo corregí en `gregor.c` y volví a ejecutar `make`: salieron muchos avisos (*warnings*) pero ningún error crítico.
9. `sudo make install`.
10. Comprobé con `anacron -V` y con `man anacron`.
11. Tomé una instantánea al terminar.

## Comandos y configuración clave
```bash
sudo apt update && sudo apt upgrade
sudo apt install openssh-server
sudo wget http://archive.ubuntu.com/ubuntu/pool/main/a/anacron/anacron_2.3.orig.tar.gz
tar -xf anacron_2.3.orig.tar.gz               # crea un directorio: entrar en él
nano anacron.8                                # texto bajo .SH AUTHOR
nano main.c                                   # texto en las primeras líneas
sudo apt install gcc make
make
sudo make install
anacron -V                                    # versión: incluye el cambio de main.c
man anacron                                   # manual: incluye el cambio de anacron.8
```

La corrección del error de `make`, en `gregor.c`:

```c
/* antes */  const int isleap; /* save three calls to leap() */
/* después */ int isleap;     /* save three calls to leap() */
```

## Problemas y soluciones
| Problema | Causa | Solución |
|---|---|---|
| `make` termina con error | Un *bug* en `gregor.c`, corregido en `anacron-2.3-31` | Quitar `const` de la línea `isleap` y volver a ejecutar `make` |
| Muchos avisos al compilar | Son *warnings*, no errores | Ninguna: no impiden la instalación |
| No hay servidor SSH | La instantánea inicial no lo tenía | Instalar `openssh-server` |

## Cómo lo comprobé
- `anacron -V` muestra los cambios hechos en `main.c`, así que el programa que se ejecuta es el compilado.
- `man anacron` muestra el texto añadido en `anacron.8`: es la prueba de que la modificación de las fuentes se copió al sistema durante `sudo make install`.

## Resultado
`anacron` compilado e instalado desde sus fuentes, con las dos modificaciones visibles en el programa y en su manual.

## Lo aprendido
- Compilar desde fuentes es descargar, descomprimir, (configurar), `make` y `make install`.
- `gcc` compila y `make` automatiza el proceso con el `Makefile`.
- Los avisos de compilación no son errores; los errores sí detienen el proceso.
- Cambiar las fuentes permite comprobar que lo instalado es lo que se ha compilado.

## Preguntas que pueden salir
| Pregunta | Respuesta corta |
|---|---|
| ¿Qué contiene un archivo de fuentes? | Código fuente, a menudo un script `configure` y a veces un `Makefile` |
| ¿Para qué sirven `configure` y `Makefile`? | `configure` genera el `Makefile` según el sistema; el `Makefile` automatiza la compilación |
| ¿Por qué falló `make`? | Un *bug* en `gregor.c` con la variable `isleap`; se corrigió quitando `const` |
| ¿Qué hacen `gcc` y `make`? | `gcc` es el compilador; `make` ejecuta la compilación según el `Makefile` |
| ¿Cómo se comprueba que se instaló la versión modificada? | Con `anacron -V` y `man anacron`, que muestran los cambios añadidos |
| ¿Qué formatos tienen las fuentes? | Normalmente `tgz` (tar con gzip) o `tar.bz2` (tar con bzip2) |

## Fuentes
- [Paquetes de Ubuntu](https://packages.ubuntu.com/)
