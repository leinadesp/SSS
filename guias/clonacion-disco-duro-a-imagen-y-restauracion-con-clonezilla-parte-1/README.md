# Clonación disco duro a imagen y restauración con Clonezilla (Parte 1)
<!-- etiquetas: Clonezilla, VirtualBox, Linux Mint, Clonación, Copias de seguridad -->
<!-- fecha: 2025-07-07 13:49 -->

## Objetivo
Preparar el entorno para clonar un disco duro a una imagen con Clonezilla: conseguir la ISO, añadir a la máquina virtual un segundo disco y formatearlo en NTFS para guardar en él la imagen.

## Cómo funciona
**Clonar un disco a una imagen** es crear una copia exacta de su contenido guardada como archivo. Esa imagen sirve después para restaurar el sistema en el mismo equipo o en otros: copias de seguridad, migraciones y despliegues masivos.

**Clonezilla** es software libre que clona discos y particiones. Trabaja a nivel de bloques, con herramientas como partclone, y por eso la copia es fiel y rápida.

| Característica de Clonezilla | Detalle |
|---|---|
| Qué clona | Disco a disco o partición a partición |
| Sistemas de archivos | ext2/3/4, btrfs, xfs, NTFS, FAT, HFS+ y más |
| Tablas de particiones | MBR y GPT; BIOS y UEFI |
| Imágenes | Se pueden comprimir para ahorrar espacio |
| Red | Admite transferencia por red |
| Funcionamiento | Desde un entorno Live, sin instalarlo en el disco |

Hay dos versiones: **Clonezilla Live**, para uso individual, y **Clonezilla SE** (Server Edition), para clonar varios equipos a la vez por red.

La disposición de esta parte:

```mermaid
flowchart LR
    ISO["ISO de Clonezilla Live<br/>en la unidad óptica virtual"] --> VM
    subgraph VM["VM de prueba: tutorial"]
        D1["Disco 1 (sda)<br/>Linux Mint, 20 GB"]
        D2["Disco 2 (sdb)<br/>vacío, NTFS «imagen», 20 GB"]
    end
    D1 -. "se clonará a una imagen en" .-> D2
```

## Qué hice
1. Descargué **Clonezilla Live** desde su web oficial: Live CD/USB, «Download an ISO file for CD/DVD», versión **stable**, arquitectura y tipo de archivo ISO.
2. En VirtualBox, en la máquina de prueba **tutorial**: Configuración, Almacenamiento, y **Añadir conexión** junto al Controlador SATA, para crear un **segundo disco** de 20 GB (mínimo el mismo tamaño que el primero). Nombre y demás opciones por defecto, y lo seleccioné para conectarlo.
3. Inicié Linux Mint y abrí la aplicación **Discos**: aparecen los dos discos y la unidad óptica. El segundo no tiene formato.
4. Lo formateé en **NTFS**: engranaje, Formatear partición, nombre «imagen» y NTFS. Pide confirmar con la contraseña de administrador.
5. Cerré Linux Mint y, con la máquina apagada, volví a Configuración, Almacenamiento: en la unidad óptica (Vacío) elegí el icono del CD y **Choose a Disk File** con la ISO de Clonezilla.
6. Acepté y dejé la máquina lista para arrancar (se hace en la [Parte 2](../clonacion-disco-duro-a-imagen-y-restauracion-con-clonezilla-parte-2/README.md)).

## Comandos y configuración clave
No hay comandos. Parámetros del entorno:

| Elemento | Valor |
|---|---|
| Máquina | tutorial (Linux Mint) |
| Disco 1 | sda, 20 GB, con el sistema |
| Disco 2 | sdb, 20 GB, NTFS, nombre «imagen» |
| Unidad óptica | ISO de Clonezilla Live |

**Nota para un equipo real:** en lugar de la ISO hay que preparar un USB de arranque y extraer en él el archivo zip de Clonezilla Live. La explicación, para tablas GPT o MBR y también con Rufus, está en [Clonezilla Live on USB](https://clonezilla.org/liveusb.php). El caso se ve en [otra guía](../creacion-usb-de-arranque-con-rufus-y-clonacion-disco-a-imagen-con-clonezilla/README.md).

## Problemas y soluciones
| Problema | Causa | Solución |
|---|---|---|
| El segundo disco aparece sin formato | Acaba de crearse y está vacío | Formatearlo en NTFS desde la aplicación Discos |

## Cómo lo comprobé
- La aplicación Discos muestra dos discos más la unidad óptica.
- El segundo disco queda con NTFS y el nombre «imagen».
- La máquina tiene cargada la ISO de Clonezilla en la unidad óptica.

## Resultado
Una máquina virtual con el disco de origen, un disco de destino formateado y la ISO de Clonezilla listos para crear la imagen.

## Lo aprendido
- El disco donde se guarda la imagen debe ser, como mínimo, del mismo tamaño que el original.
- Clonezilla no se instala: arranca como sistema Live desde la ISO (o un USB en un equipo real).
- Clonezilla Live vale para un equipo; para muchos a la vez hay una versión de servidor.

## Preguntas que pueden salir
| Pregunta | Respuesta corta |
|---|---|
| ¿Qué es clonar un disco a una imagen y para qué sirve? | Crear una copia exacta del disco como archivo; sirve para copias de seguridad, migraciones y despliegues |
| ¿Qué es Clonezilla y cómo trabaja? | Software libre de clonación que trabaja a nivel de bloques, con herramientas como partclone |
| ¿Diferencia entre Clonezilla Live y SE? | Live es para un solo equipo; SE clona varios a la vez por red |
| ¿Qué tamaño debe tener el disco de destino? | Como mínimo el mismo que el disco de origen |
| ¿Cómo se usa en un equipo real? | Con un USB de arranque con el zip de Clonezilla Live, en vez de la ISO |

## Fuentes
- [Clonezilla](https://clonezilla.org/) · [Clonezilla Live on USB](https://clonezilla.org/liveusb.php)
