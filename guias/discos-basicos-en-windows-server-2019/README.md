# Discos básicos en Windows Server 2019
<!-- etiquetas: Windows Server 2019, Administración de discos, Particiones, Disco dinámico, VirtualBox -->
<!-- fecha: 2026-05-11 12:01 -->

## Objetivo
Trabajar con discos básicos y particiones en una máquina virtual con Windows Server 2019: ampliar el disco principal, crear y modificar particiones en un disco nuevo, convertirlo de básico a dinámico y, después, devolverlo a básico y comprobar su contenido desde una máquina Ubuntu Desktop.

## Cómo funciona
En un **disco básico** las particiones solo pueden crecer hacia el espacio libre contiguo. En un **disco dinámico** los volúmenes se gestionan de otra forma y pueden ocupar zonas no contiguas del disco. Por eso, cuando el espacio libre queda en dos huecos separados (uno al principio y otro al final), para que una partición ocupe todo hay que convertir el disco a dinámico.

| | Disco básico | Disco dinámico |
|---|---|---|
| Unidad | Particiones | Volúmenes |
| Extender | Solo con espacio libre contiguo | También con espacio no contiguo |
| Se gestiona con | Administración de discos | Administración de discos |

```mermaid
flowchart TB
    A["Disco nuevo de 7 GB<br/>3 particiones NTFS<br/>2,5 GB, 2 GB y resto"] --> B["Eliminar la partición 1"]
    B --> C["Reducir la partición 3<br/>en 512 MB"]
    C --> D["Extender la partición 2<br/>hasta ocupar todo el disco"]
    D -- "los huecos no son contiguos" --> E["Convertir a disco dinámico"]
    E --> F["Comprobar acceso y tamaño<br/>desde el Explorador"]
    F --> G["Eliminar todas las particiones<br/>vuelve a disco básico"]
    G --> H["Una partición nueva con todo el disco<br/>y 3 carpetas"]
    H --> I["Pasar el disco a Ubuntu Desktop<br/>montar y comprobar"]
```

## Qué hice
**Ampliar el disco principal un 25 %.** Para poder usar el espacio añadido a la máquina hay que mover la partición EFI, que está detrás de la del sistema operativo:

1. Eliminé la partición **EFI**, que era la 3.
2. **Extendí** la partición del sistema operativo, la 2.
3. **Reduje** esa partición 2 en 100 MB, con lo que vuelve a haber una partición 3.
4. **Recreé la EFI** en esos 100 MB de la partición 3.

**Disco nuevo de 7 GB.**

1. Añadí a la máquina un disco de 7 GB y, desde el **Administrador de discos**, creé tres particiones NTFS: la **1** de 2,5 GB, la **2** de 2 GB y la **3** con el resto, unos 2,5 GB.
2. **Eliminé** la partición 1 (clic derecho, eliminar).
3. **Reduje** la partición 3 en 512 MB.
4. Quise **extender** la partición 2 para que ocupara todo el disco. Como quedan dos huecos, uno al principio y otro al final, **convertí el disco a dinámico**. Tras la conversión, la partición 2 ocupa varios sectores no contiguos.
5. Comprobé el acceso y el tamaño de cada partición desde el **Explorador de Windows**.
6. **Eliminé todas las particiones** para que el disco volviera a ser básico.
7. Creé una **partición nueva** que ocupa todo el disco.
8. Dentro creé tres carpetas: `USUARIO_1`, `USUARIO_2` y `USUARIO_3`, donde USUARIO es mi usuario de Pasen.
9. **Desconecté el disco** de la máquina Windows y lo **conecté a la máquina Ubuntu Desktop**.
10. Lo **monté** en Ubuntu y comprobé el contenido.

## Comandos y configuración clave
No hay comandos: todo se hace en el Administrador de discos de Windows.

| Paso | Acción en el Administrador de discos |
|---|---|
| Quitar una partición | Clic derecho sobre ella, eliminar |
| Reducir | Clic derecho, reducir volumen, por el tamaño pedido (512 MB) |
| Extender | Clic derecho, extender volumen |
| Pasar a dinámico | Convertir el disco a dinámico |
| Volver a básico | Eliminar todos los volúmenes y convertir el disco a básico |

## Problemas y soluciones
| Problema | Causa | Solución |
|---|---|---|
| No se puede extender la partición 2 hasta ocupar todo el disco | El espacio libre queda en dos huecos separados, no contiguos a la partición | Convertir el disco a dinámico |
| Ampliar el disco principal | La partición EFI queda detrás de la del sistema y bloquea el espacio nuevo | Eliminar la EFI, extender la del sistema, reducirla 100 MB y recrear la EFI |

## Cómo lo comprobé
- En el Explorador de Windows se ve el acceso y el tamaño de cada partición, y el nuevo tamaño del disco principal.
- En el Administrador de discos, la partición 2 aparece repartida en zonas no contiguas tras la conversión a dinámico.
- En Ubuntu, con el disco montado, se comprueba el contenido: las tres carpetas creadas.

## Resultado
El disco pasó de básico a dinámico y de nuevo a básico con una sola partición, y su contenido se comprobó desde Ubuntu Desktop.

## Lo aprendido
- Una partición solo crece sobre espacio libre contiguo, salvo que el disco sea dinámico.
- La partición EFI hay que tenerla en cuenta al ampliar el disco del sistema.
- Eliminar todas las particiones permite volver de dinámico a básico.
- Un disco se puede mover de una máquina virtual a otra para comprobar su contenido en otro sistema.

## Preguntas que pueden salir
| Pregunta | Respuesta corta |
|---|---|
| ¿Qué diferencia hay entre disco básico y dinámico? | El básico usa particiones, que solo crecen sobre espacio contiguo; el dinámico usa volúmenes, que pueden ocupar zonas no contiguas |
| ¿Por qué hubo que convertir el disco a dinámico? | Para extender la partición 2 sobre dos huecos libres no contiguos |
| ¿Cómo se vuelve de dinámico a básico? | Eliminando todas las particiones del disco |
| ¿Qué pasa con la partición EFI al ampliar el disco del sistema? | Se elimina, se extiende la del sistema, se reduce 100 MB y se recrea la EFI en ese espacio |
| ¿Cómo se comprueba el disco desde otro sistema? | Se desconecta de Windows, se conecta a Ubuntu Desktop y se monta |
