# Clonación disco duro a imagen y restauración con Clonezilla (Parte 3)
<!-- etiquetas: Clonezilla, VirtualBox, Linux Mint, Clonación, Copias de seguridad -->
<!-- fecha: 2025-08-29 15:23 -->

## Objetivo
Restaurar con Clonezilla la imagen creada en la [Parte 2](../clonacion-disco-duro-a-imagen-y-restauracion-con-clonezilla-parte-2/README.md) sobre una máquina virtual nueva con el disco completamente vacío, y comprobar que arranca.

## Cómo funciona
```mermaid
flowchart TB
    A["VM tutorial:<br/>2º disco con la imagen"] --> B["Quitar ese disco<br/>de la VM"]
    B --> C["Añadirlo como 2º disco<br/>a la VM tutorial vacía"]
    C --> D["Clonezilla en la RAM<br/>montar sdb"]
    D --> E["Restaurar la imagen<br/>en el primer disco"]
    E --> F["Apagar, arrancar<br/>y comprobar"]
```

Restaurar es el camino inverso a crear la imagen: se monta el disco que contiene la imagen (sdb), se elige la imagen y se indica en qué disco vacío se escribe (el primero).

## Qué hice
1. Creé una máquina virtual nueva con las mismas características que la primera, llamada **tutorial vacía**, siguiendo los primeros pasos de la [guía de creación de máquinas virtuales](../creacion-de-una-maquina-virtual-e-instalacion-de-linux-mint/README.md).
2. En la máquina original quité el segundo disco virtual, el que contiene la imagen: Configuración, Almacenamiento, clic en el disco y **Eliminar**.
3. En la nueva máquina lo añadí como segundo disco: Configuración, Almacenamiento, **Añadir conexión**, Disco duro, y busqué el que no estaba en ninguna máquina (doble clic).
4. Volví a cargar Clonezilla en la nueva máquina, como en la [Parte 2](../clonacion-disco-duro-a-imagen-y-restauracion-con-clonezilla-parte-2/README.md), y la inicié.
5. Mismas opciones del principio hasta la pantalla de modo (primera opción) y dispositivos de almacenamiento **locales**.
6. Tras escanear, monté el disco que contiene la imagen, **sdb**, omití el chequeo y dejé el directorio por defecto (la raíz) con **Done**.
7. Modo **Principiantes** y, en la pantalla importante, la **tercera opción**: restaurar una imagen a un disco.
8. Elegí la imagen a restaurar y el destino: el **primer disco**, que está vacío.
9. Pedí crear la **tabla de particiones proporcional** al tamaño del disco de destino (segunda opción).
10. Omití la comprobación de la imagen, no copié los registros e indiqué que al terminar se apague.
11. Comenzó la restauración. Al acabar, arranqué la máquina de destino.

## Comandos y configuración clave
No hay comandos: todo se elige en los menús.

| Pantalla | Opción elegida |
|---|---|
| Qué hacer | Restaurar una imagen a un disco (tercera opción) |
| Tipo de dispositivo | Local |
| Disco que contiene la imagen | sdb |
| Chequeo del sistema de archivos | Omitir |
| Directorio de las imágenes | Raíz (Done) |
| Modo de uso | Principiantes |
| Disco de destino | El primero, vacío |
| Tabla de particiones | Proporcional al tamaño del disco de destino (segunda opción) |
| Comprobar la imagen antes de restaurar | Omitir |
| Copiar los registros | No |
| Al terminar | Apagar |

La opción de la **tabla de particiones proporcional** importa porque el disco de destino puede tener un tamaño igual o superior al original. Aquí es igual, pero se elige igualmente la segunda opción.

## Problemas y soluciones
Sin incidencias. Tres puntos de atención:

| Punto | Qué hacer |
|---|---|
| El disco con la imagen no debe quedar en dos máquinas a la vez | Quitarlo de la máquina original antes de añadirlo a la nueva |
| Escoger bien el destino | El disco vacío (el primero); el que contiene la imagen es sdb |
| Tamaño del disco de destino | Igual o superior al original |

## Cómo lo comprobé
- La máquina de destino, que tenía el disco vacío, arranca y carga el sistema operativo sin problema alguno.

## Resultado
La imagen se restauró en una máquina nueva y Linux Mint arranca igual que en la original.

## Lo aprendido
- Una imagen es portable: el disco que la contiene se puede pasar de una máquina a otra.
- Hay que fijarse en el destino al restaurar, porque se sobrescribe por completo.
- La tabla de particiones proporcional permite restaurar en un disco igual o mayor.

## Preguntas que pueden salir
| Pregunta | Respuesta corta |
|---|---|
| ¿Cómo se pasa la imagen a otra máquina? | Se quita el disco que la contiene de la máquina original y se añade a la nueva como segundo disco |
| ¿Qué opción se usa para restaurar? | La tercera: restaurar una imagen a un disco |
| ¿Qué disco se monta y cuál se restaura? | Se monta sdb (con la imagen) y se restaura en el primer disco, vacío |
| ¿Para qué sirve la tabla de particiones proporcional? | Para ajustar las particiones al tamaño del disco de destino, que puede ser igual o mayor |
| ¿Cómo sé que la restauración ha ido bien? | Arrancando la máquina de destino y viendo que carga el sistema |

## Fuentes
- [Clonezilla](https://clonezilla.org/)
