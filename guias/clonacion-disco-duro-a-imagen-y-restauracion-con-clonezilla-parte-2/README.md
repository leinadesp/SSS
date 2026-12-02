# Clonación disco duro a imagen y restauración con Clonezilla (Parte 2)
<!-- etiquetas: Clonezilla, VirtualBox, Linux Mint, Clonación, Copias de seguridad -->
<!-- fecha: 2025-07-21 10:10 -->

## Objetivo
Crear con Clonezilla Live una imagen completa del disco con Linux Mint y guardarla en el segundo disco de la máquina virtual, preparado en la [Parte 1](../clonacion-disco-duro-a-imagen-y-restauracion-con-clonezilla-parte-1/README.md).

## Cómo funciona
```mermaid
flowchart TB
    A["Arranca Clonezilla Live<br/>y se carga en la RAM"] --> B["device-image:<br/>disco a imagen"]
    B --> C["Montar el destino<br/>(dispositivo local)"]
    C --> D["Elegir sdb<br/>donde se guarda la imagen"]
    D --> E["Guardar el disco completo<br/>Origen: sda"]
    E --> F["Comprobar la imagen<br/>y apagar"]
    F --> G["Imagen guardada en sdb"]
```

**Por qué cargar Clonezilla en la RAM** (segunda opción del menú de arranque):

- Es más rápido: la RAM es más veloz que cualquier disco, unidad óptica o USB, y acelera la clonación y la restauración.
- Hay menos riesgo de corrupción: los archivos temporales en RAM tienen menos probabilidad de acabar dañados que en un medio más lento.
- Se puede extraer el dispositivo de arranque, en este caso la unidad óptica virtual.

**Montar una unidad** es hacer accesible un disco o partición para que Clonezilla pueda leer o escribir en él como si formara parte del sistema de archivos. Sirve para:

- Guardar imágenes en un destino: un disco USB, una carpeta compartida de red, un servidor SSH, Samba o NFS.
- Restaurar una imagen guardada desde esos destinos.
- Acceder a discos internos o externos que se usen como origen o destino.

En Linux los discos tienen nombre: **sda** es el primero de la máquina (el que tiene Linux Mint y se quiere clonar) y **sdb** es el segundo, el vacío formateado en NTFS donde se guarda la imagen.

## Qué hice
1. Arranqué la máquina virtual: en lugar del sistema aparece el menú de Clonezilla. Elegí la **segunda opción**, que lo carga en la RAM.
2. Idioma y teclado (dejé el de por defecto, porque no hacen falta caracteres como la ñ), y arranque de Clonezilla con la opción por defecto.
3. Modo **device-image**: de disco a imagen.
4. Montar el destino: dispositivos locales (opción por defecto). Tras escanear, muestra los discos disponibles, sda y sdb; pulsé **Ctrl + C** para continuar.
5. Elegí **sdb** como disco donde montar la imagen: siempre el de destino, nunca el que se va a clonar.
6. Omití el chequeo del sistema de archivos del destino, para ir más rápido, y dejé el directorio de la imagen en la raíz.
7. Modo **Principiantes** (por defecto), que automatiza el proceso, y la primera opción: guardar **el disco entero**.
8. Puse un nombre a la imagen y elegí el disco de origen, **sda**; como solo hay dos y sdb ya estaba montado, es el único que queda.
9. Compresión por defecto, omití la comprobación del origen, pedí **comprobar la imagen** al terminar, no la cifré y no copié los registros.
10. Indiqué que al terminar apague la máquina. Clonezilla hace unas comprobaciones previas, pide confirmación y crea la imagen.

## Comandos y configuración clave
No hay comandos: todo se elige en los menús de Clonezilla.

| Pantalla | Opción elegida |
|---|---|
| Menú de arranque | Segunda opción (carga en RAM) |
| Modo | device-image |
| Montar el destino | Dispositivo local |
| Disco de destino de la imagen | sdb |
| Comprobar el sistema de archivos del destino | Omitir |
| Directorio de la imagen | Raíz |
| Modo de uso | Principiantes |
| Qué guardar | El disco completo |
| Disco de origen | sda |
| Compresión | Por defecto |
| Comprobar el sistema de archivos de origen | Omitir (por defecto) |
| Comprobar la imagen creada | Sí |
| Cifrado | No |
| Copiar los registros de Clonezilla | No |
| Al terminar | Apagar |

## Problemas y soluciones
Sin incidencias. El punto delicado es no confundir origen y destino: el disco que se monta es siempre el **destino** (sdb), nunca el que se clona (sda).

| Decisión | Compromiso |
|---|---|
| Omitir el chequeo del origen y del destino | El proceso es más rápido |
| Comprobar la imagen al terminar | Tarda algo más, pero da más seguridad |

## Cómo lo comprobé
- Clonezilla hace comprobaciones previas y pide confirmación antes de empezar.
- Tras crear la imagen, la comprueba (opción activada), y la máquina se apaga sola.
- La imagen queda guardada en la raíz del disco sdb.

## Resultado
Una imagen completa del disco con Linux Mint, guardada en el segundo disco de la máquina virtual.

## Lo aprendido
- Cargar Clonezilla en la RAM permite retirar el medio de arranque y acelera el proceso.
- Hay que distinguir bien los discos por su nombre (sda, sdb) antes de seguir.
- La comprobación de la imagen cuesta tiempo, pero asegura que la copia se puede restaurar.

## Preguntas que pueden salir
| Pregunta | Respuesta corta |
|---|---|
| ¿Por qué se carga Clonezilla en la RAM? | Más velocidad, menos riesgo de corrupción y se puede extraer el medio de arranque |
| ¿Qué significa montar una unidad? | Hacerla accesible para que Clonezilla lea o escriba en ella |
| ¿Qué es device-image? | La opción para guardar un disco en una imagen o restaurarla desde ella |
| ¿Qué disco se monta y cuál se clona? | Se monta el de destino (sdb) y se clona el de origen (sda) |
| ¿Por qué comprobar la imagen? | Tarda más, pero asegura que la imagen es válida |
| ¿Dónde se pueden guardar las imágenes? | En discos locales, USB o destinos de red: SSH, Samba o NFS |

## Fuentes
- [Clonezilla](https://clonezilla.org/)
