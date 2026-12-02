# Creación USB de arranque con Rufus y clonación disco a imagen con Clonezilla
<!-- etiquetas: Rufus, Clonezilla, USB de arranque, Windows 11, Copias de seguridad -->
<!-- fecha: 2025-09-20 14:30 -->

## Objetivo
Llevar lo visto con máquinas virtuales a un equipo real: crear con **Rufus** un USB de arranque con Clonezilla y usarlo para sacar la imagen del disco donde está instalado Windows 11 a un disco duro externo.

## Cómo funciona
Un **USB de arranque** (o booteable) es una memoria USB preparada para iniciar un sistema o una herramienta directamente al encender el equipo, sin que estén instalados en el disco. Se usa para instalar sistemas operativos como Linux o Windows, ejecutar herramientas de diagnóstico o recuperación, y clonar discos o hacer copias de seguridad, como con Clonezilla.

Para grabarlo se usa un programa como Rufus, balenaEtcher o UNetbootin. **Rufus** es gratuito, portable y de código abierto para Windows; lo creó Pete Batard y lo mantiene Akeo Consulting (GPL, primera versión en 2011).

```mermaid
flowchart TB
    A["ISO de Clonezilla<br/>+ pendrive"] --> B["Rufus<br/>crea el USB de arranque"]
    B --> C["Reiniciar el equipo<br/>y arrancar desde el USB"]
    C --> D["Clonezilla Live<br/>cargado en la RAM"]
    D --> E["Quitar el USB y conectar<br/>un disco duro externo"]
    E --> F["device-image: guardar<br/>la imagen en el externo"]
```

La diferencia con la máquina virtual es solo cómo se arranca: allí la ISO iba en la unidad óptica virtual y aquí se necesita el USB.

## Qué hice
1. Descargué Rufus desde su [web](https://rufus.ie/es) y lo ejecuté.
2. En la ventana principal elegí las cuatro opciones importantes:
   - **Dispositivo:** el pendrive, ya conectado.
   - **Imagen:** la ISO de Clonezilla.
   - **Esquema de partición:** lo dejé en **MBR**, porque el equipo tiene una BIOS antigua. Para BIOS más modernas se elige GPT.
   - **Sistema de archivos:** el que viene por defecto, **FAT32**. También se puede dar un nombre al pendrive.
3. Pulsé **Empezar**; Rufus avisa si hace falta algo más.
4. Reinicié el equipo y se ejecutó el contenido del USB.
5. Elegí cargar Clonezilla en la RAM, y las pantallas de idioma y teclado, hasta iniciar Clonezilla.
6. En ese punto **desconecté el USB y conecté, en el mismo puerto, un disco duro externo** para guardar la imagen.
7. Seguí las opciones de la [Parte 2](../clonacion-disco-duro-a-imagen-y-restauracion-con-clonezilla-parte-2/README.md), con una diferencia: la lista de discos del equipo real. Elegí el disco externo como destino, puse nombre a la imagen y seleccioné como origen el disco con Windows 11.
8. Generé la imagen.

## Comandos y configuración clave
No hay comandos. Discos del equipo, tal como los lista Clonezilla:

| Dispositivo | Qué es |
|---|---|
| sda1 | Disco mecánico de 1 TB, solo para almacenamiento (documentos, música, vídeos) |
| sdb1 y sdb2 | SSD con dos particiones; en la segunda está instalado Windows 11 |
| sdc1 | Disco externo conectado por USB: destino de la imagen |

Opciones de Rufus:

| Opción | Valor |
|---|---|
| Dispositivo | Pendrive |
| Imagen | ISO de Clonezilla |
| Esquema de partición | MBR (BIOS antigua) o GPT (BIOS moderna) |
| Sistema de archivos | FAT32 (también ofrece NTFS, exFAT, UDF y ReFS) |

## Problemas y soluciones
| Problema | Causa | Solución |
|---|---|---|
| El equipo no arranca desde el USB | El disco duro tiene prioridad en el orden de arranque | Entrar en la BIOS y poner la unidad USB por encima del disco principal |
| No se puede leer el pendrive de arranque | La BIOS tiene activado **Secure Boot**, que impide ejecutar software o sistemas no autorizados al iniciar | Desactivarlo desde la BIOS |

## Cómo lo comprobé
- Al reiniciar, el equipo ejecuta directamente el contenido del USB.
- Clonezilla muestra los tres discos y, una vez seleccionado el externo como destino, solo quedan los otros dos como posible origen.
- Al terminar, la imagen aparece guardada en el disco duro externo.

## Resultado
Imagen del disco con Windows 11 guardada en un disco duro externo, creada desde un USB de arranque hecho con Rufus.

## Lo aprendido
- En la mayoría de los casos solo hay que acertar cuatro opciones en Rufus: dispositivo, ISO, esquema de partición y sistema de archivos.
- Con Clonezilla en la RAM el USB ya no hace falta y su puerto se puede reutilizar para el disco externo.
- Si el equipo no arranca desde el USB, se mira el orden de arranque y Secure Boot en la BIOS.

## Preguntas que pueden salir
| Pregunta | Respuesta corta |
|---|---|
| ¿Qué es un USB de arranque? | Un USB preparado para iniciar un sistema o herramienta al encender el equipo, sin instalarlos en el disco |
| ¿Qué es Rufus? | Programa gratuito, portable y de código abierto para Windows que crea USB de arranque |
| ¿MBR o GPT? | MBR para una BIOS antigua; GPT para BIOS más modernas |
| ¿Qué hago si no arranca desde el USB? | Cambiar el orden de arranque en la BIOS y poner el USB antes que el disco duro |
| ¿Qué es Secure Boot y por qué molesta? | Impide ejecutar software no autorizado en el arranque, y puede bloquear el USB; se desactiva en la BIOS |
| ¿Por qué se puede desconectar el USB? | Porque Clonezilla se ha cargado en la RAM |

## Fuentes
- [Rufus](https://rufus.ie/es) · [Clonezilla Live on USB](https://clonezilla.org/liveusb.php)
