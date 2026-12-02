# Creación de una máquina virtual e instalación de Linux Mint
<!-- etiquetas: VirtualBox, Linux Mint, Máquinas virtuales, Linux -->
<!-- fecha: 2025-05-07 16:03 -->

## Objetivo
Crear una máquina virtual en VirtualBox desde cero e instalar en ella Linux Mint (edición Xfce) a partir de su ISO.

## Cómo funciona
Las características de la VM las decide el sistema operativo que va a llevar y lo que se instale encima. La ISO se «inserta» en la unidad óptica virtual, la máquina arranca desde ella en modo Live y desde ahí se lanza la instalación definitiva.

```mermaid
flowchart LR
    A["Descargar la ISO<br/>de Linux Mint"] --> B["Crear la VM<br/>2 GB RAM, 2 núcleos, 20 GB"]
    B --> C["Cargar la ISO en<br/>la unidad óptica"]
    C --> D["Arrancar en modo Live"]
    D --> E["Instalar Linux Mint"]
    E --> F["Quitar la ISO"]
    F --> G["Reiniciar y entrar"]
```

El modo Live es una versión portable: permite probar Linux Mint y algunas de sus herramientas antes de instalarlo, pero todavía no está instalado nada.

## Qué hice
1. Descargué la ISO de [Linux Mint](https://linuxmint.com). Hay tres ediciones (completa, ligera y tradicional); elegí la ligera, **Xfce Edition**, de unos 3 GB, que se puede bajar por Torrent o por descarga directa desde un mirror.
2. En VirtualBox, **Nueva**: nombre, ubicación por defecto e imagen ISO. Marqué **Omitir instalación desatendida**.
3. En **Hardware**: 2048 MB de RAM y 2 núcleos. En **Disco duro**: 20 GB, sin marcar «Reservar completamente».
4. **Terminar**, y comprobé el resumen de la máquina.
5. En **Almacenamiento**, bajo Controlador IDE, pulsé **Vacío**, el icono del CD y **Choose a Disk File**, y elegí la ISO.
6. **Iniciar**. En el menú de arranque dejé la opción por defecto y entré en el escritorio Live.
7. Doble clic en **Install Linux Mint** y recorrí el asistente:
   - Idioma y distribución del teclado.
   - Códecs multimedia: lo salté, no hacen falta y alargan la instalación.
   - Tipo de instalación: borrar el disco e instalar (la opción simple). Pide confirmación porque borra el disco y crea la tabla de particiones.
   - Región, y por último los datos de usuario y el nombre del equipo.
8. Al terminar, **antes de reiniciar** abrí de nuevo la configuración de la VM, fui a Almacenamiento y quité la ISO de la unidad de CD.
9. **Reiniciar ahora** e iniciar sesión con las credenciales de la instalación.

## Comandos y configuración clave
No hay comandos. Parámetros de la máquina:

| Parámetro | Valor |
|---|---|
| Sistema | Linux Mint Xfce |
| Instalación desatendida | Omitida (instalación a mano) |
| Memoria base | 2048 MB |
| Núcleos | 2 |
| Disco duro | 20 GB, sin «Reservar completamente» |
| Unidad óptica | Controlador IDE con la ISO de Linux Mint |

Tipos de instalación en el asistente:

| Opción | Qué hace |
|---|---|
| Borrar el disco e instalar | La más simple: elimina todo el contenido del disco. En un disco vacío no hay problema; si no, hay que hacer copia antes |
| Opciones avanzadas | Para usuarios avanzados: crear particiones, por ejemplo para un segundo sistema o para ampliar la principal con espacio de otra |

## Problemas y soluciones
| Problema | Causa | Solución |
|---|---|---|
| La instalación desatendida a veces da problemas tras instalar | Es automática y no se configura nada | Omitirla e instalar a mano |
| El disco se llena de golpe | «Reservar completamente» ocupa los 20 GB desde el principio | Dejarlo sin marcar: el disco crece según se necesita |

## Cómo lo comprobé
- La pantalla de inicio de sesión aparece tras reiniciar y acepta las credenciales de la instalación.
- El sistema trae herramientas de código abierto ya instaladas, como el navegador Firefox y la suite LibreOffice.

## Resultado
Una máquina virtual con Linux Mint instalado en disco, arrancando sin la ISO.

## Lo aprendido
- Con 2 GB de RAM, 2 núcleos y 20 GB basta para un Linux Mint ligero en el que solo se instala el sistema.
- El modo Live no instala nada: solo permite probar.
- Hay que quitar la ISO antes de reiniciar para que la máquina no vuelva a arrancar desde ella.
- Antes de borrar un disco al instalar, hay que migrar o copiar lo que se quiera conservar.

## Preguntas que pueden salir
| Pregunta | Respuesta corta |
|---|---|
| ¿Qué es la instalación desatendida y por qué la omití? | VirtualBox instala el sistema solo, sin configurar nada. La omití porque a veces me ha dado problemas tras instalar |
| ¿Qué pasa si no marco «Reservar completamente»? | El disco virtual no ocupa los 20 GB de golpe, solo lo que va necesitando |
| ¿Qué diferencia hay entre el modo Live y la instalación? | El Live permite probar el sistema sin instalarlo; la instalación lo deja en el disco |
| ¿Qué opciones de particionado ofrece el instalador? | Borrar el disco e instalar, o particionar a mano (segundo sistema, ampliar particiones) |
| ¿Por qué se quita la ISO antes de reiniciar? | Para que arranque el sistema instalado y no el Live de la ISO |

## Fuentes
- [Linux Mint](https://linuxmint.com) · [VirtualBox](https://www.virtualbox.org/)
