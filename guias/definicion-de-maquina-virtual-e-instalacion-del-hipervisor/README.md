# Definición de máquina virtual e instalación del hipervisor
<!-- etiquetas: VirtualBox, Máquinas virtuales, Hipervisor, Windows -->
<!-- fecha: 2025-05-05 16:05 -->

## Objetivo
Entender qué es una máquina virtual y qué papel tiene el hipervisor, e instalar VirtualBox con su Extension Pack en Windows.

## Cómo funciona
Una **máquina virtual (VM)** es un software que emula un sistema informático: permite ejecutar un sistema operativo completo y sus aplicaciones como si fuera un ordenador físico independiente. Se ejecuta sobre un **host** (el sistema real) y la gestiona un **hipervisor**, que le reparte CPU, memoria, almacenamiento y red.

```mermaid
flowchart TB
    HW["Equipo físico (host)<br/>CPU, RAM, disco y red"] --> HV["Hipervisor<br/>VirtualBox"]
    HV --> VM1["VM 1<br/>Ubuntu Server"]
    HV --> VM2["VM 2<br/>Linux Mint de escritorio"]
```

Características que las hacen útiles:

| Característica | Qué significa |
|---|---|
| Aislamiento | Cada VM funciona de forma independiente |
| Portabilidad | Se puede mover entre distintos hosts |
| Escalabilidad | Es fácil crearlas, clonarlas o eliminarlas |
| Pruebas y desarrollo | Sirven de entorno de pruebas sin afectar al sistema principal |

Software de virtualización más habitual:

| Software | Nota |
|---|---|
| QEMU | Libre, muy usado en Linux |
| VirtualBox | Gratuito, de Oracle |
| VMware Workstation y ESXi | Muy usado en entornos profesionales |
| Microsoft Hyper-V | Integrado en Windows Server y en algunas ediciones de Windows 10 y 11 |
| Parallels Desktop | Popular en macOS |

## Qué hice
1. Descargué **VirtualBox** desde su web (apartado Downloads), el ejecutable para Windows, y también el **Extension Pack**.
2. Ejecuté el instalador y fui pulsando **Siguiente** hasta el final. Durante el proceso avisa de que reseteará la conexión de red del equipo y de que instalará dependencias de Python.
3. Abrí VirtualBox. En la pantalla principal ya tenía dos máquinas: un Ubuntu Server y un Linux Mint de escritorio.
4. Instalé el **Extension Pack** con doble clic. Como ya había una versión anterior, pregunta si quiero actualizar a la más reciente.
5. Comprobé la instalación desde el menú **Archivo, Herramientas, Administrador de paquetes de extensiones**.

## Comandos y configuración clave
No hay comandos: todo es gráfico.

| Qué | Dónde |
|---|---|
| Instalar el Extension Pack | Doble clic en el archivo descargado |
| Ver los complementos instalados | Archivo, Herramientas, Administrador de paquetes de extensiones |

El **Extension Pack** es un complemento que añade funciones al programa, por ejemplo soporte para dispositivos USB 2.0 y 3.0.

## Problemas y soluciones
| Problema | Causa | Solución |
|---|---|---|
| El botón de aceptar del Extension Pack no se activa | La licencia hay que recorrerla entera | Desplazarse hasta el final del texto |
| Windows pregunta si se permiten cambios | Es el aviso habitual al instalar | Responder que sí |
| El instalador avisa de que reseteará la red | Instala sus controladores de red virtuales | Aceptar; es normal en la instalación |

## Cómo lo comprobé
- VirtualBox abre y muestra las dos máquinas ya creadas.
- El Administrador de paquetes de extensiones lista el Extension Pack instalado.

## Resultado
VirtualBox y su Extension Pack instalados y listos para crear máquinas virtuales.

## Lo aprendido
- La VM es el «ordenador» virtual y el hipervisor es el programa que lo hace posible.
- El Extension Pack se descarga e instala aparte del programa principal.
- Un mismo equipo puede tener varias máquinas con sistemas operativos distintos sin tocar el sistema real.

## Preguntas que pueden salir
| Pregunta | Respuesta corta |
|---|---|
| ¿Qué es una máquina virtual? | Un software que emula un ordenador completo y ejecuta un sistema operativo y sus aplicaciones como si fuera una máquina física |
| ¿Qué hace el hipervisor? | Gestiona las VM y les asigna recursos: CPU, memoria, almacenamiento y red |
| ¿Qué ventajas tiene virtualizar? | Aislamiento, portabilidad, escalabilidad y entornos de prueba que no afectan al sistema principal |
| ¿Qué añade el Extension Pack? | Funciones extra, como soporte para USB 2.0 y 3.0 |
| ¿Qué tipo de hipervisor es VirtualBox? | Es de tipo 2: se instala como un programa más sobre un sistema operativo, a diferencia de los de tipo 1, que corren directamente sobre el hardware |

## Fuentes
- [VirtualBox](https://www.virtualbox.org/)
