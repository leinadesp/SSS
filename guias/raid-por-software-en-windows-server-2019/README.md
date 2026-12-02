# RAID por software en Windows Server 2019
<!-- etiquetas: RAID, Windows Server 2019, Administración de discos, VirtualBox -->
<!-- fecha: 2026-05-12 09:56 -->

## Objetivo
Montar un RAID 0 y un RAID 1 por software desde el Administrador de discos de Windows Server 2019 con dos discos virtuales, simular el fallo de uno de los discos del RAID 1 y recuperarlo sin perder datos, y explicar las diferencias entre RAID 0, 1 y 5.

## Cómo funciona
Un **RAID por software** lo gestiona el propio sistema operativo, sin controladora especial. En Windows Server, el RAID 0 se llama **volumen seccionado** y el RAID 1 **volumen reflejado**, y ambos usan discos dinámicos.

```mermaid
flowchart LR
    subgraph R0["RAID 0: seccionado"]
        A1["Disco 1<br/>mitad de los datos"]
        A2["Disco 2<br/>otra mitad"]
    end
    subgraph R1["RAID 1: reflejado"]
        B1["Disco 1<br/>copia completa"]
        B2["Disco 2<br/>misma copia"]
    end
```

- **RAID 0:** los datos se reparten entre los dos discos. Es rápido, pero si uno falla se pierde todo el volumen.
- **RAID 1:** cada dato se escribe en los dos discos. Si uno falla, el otro tiene todo.

## Qué hice
Trabajé en una máquina virtual con Windows Server 2019 y dos discos nuevos de 6 GB.

1. Con el **Administrador de discos** monté un **RAID 0 NTFS** con los dos discos, con la letra **L:**, y comprobé su capacidad desde el Explorador de archivos.
2. **Eliminé** el RAID 0 y creé un **RAID 1** con esos mismos discos; guardé información en él.
3. **Apagué** la máquina, añadí un nuevo disco de 6 GB y eliminé uno de los discos que formaban el RAID 1.
4. **Encendí** la máquina y entré en **Equipo** para ver si existía la unidad.
5. **Recuperé el RAID 1**, con la opción de reparar el volumen reflejado, y comprobé que la información no se había perdido.

## Comandos y configuración clave
No hay comandos: todo se hace en el Administrador de discos.

| Elemento | Valor |
|---|---|
| Discos | Dos de 6 GB, y un tercero de 6 GB para sustituir al que falla |
| RAID 0 | Volumen NTFS seccionado, letra L: |
| RAID 1 | Volumen reflejado con los mismos dos discos |
| Fallo simulado | Quitar uno de los discos con la máquina apagada |

## Problemas y soluciones
| Problema | Causa | Solución |
|---|---|---|
| Al quitar un disco, el RAID 1 queda sin redundancia | Falta uno de los dos discos | Añadir un disco nuevo y reparar el volumen reflejado |
| Con RAID 0 no se podría haber recuperado nada | No hay tolerancia a fallos: los datos están repartidos | Solo se evita con copias de seguridad o con otro nivel de RAID |

## Cómo lo comprobé
- Tras crear el RAID 0, el Explorador de archivos muestra la unidad L: y su capacidad.
- Con un disco menos, se mira en **Equipo** si la unidad del RAID 1 sigue existiendo.
- Después de recuperar el RAID 1, se comprueba que la información guardada no se ha perdido.

## Resultado
Un RAID 1 recuperado con un disco nuevo tras perder uno de los originales, con la comprobación de que la información no se ha perdido.

## Lo aprendido
- El RAID 0 aprovecha toda la capacidad y la velocidad, pero no tiene ninguna protección.
- El RAID 1 reduce la capacidad a la de un disco, pero soporta el fallo de uno.
- Un RAID no sustituye a una copia de seguridad.

## Preguntas que pueden salir
**¿Podrías haber recuperado la información del RAID 0? ¿Por qué?** No. El RAID 0 no tiene tolerancia a fallos. Los datos se reparten entre los dos discos, así que si uno se elimina o falla se pierde el acceso a toda la estructura de archivos y el volumen desaparece por completo.

**¿En qué se diferencia de un RAID 1 y un RAID 5?**

| Característica | RAID 0 (seccionado) | RAID 1 (reflejado) | RAID 5 (paridad) |
|---|---|---|---|
| Mínimo de discos | 2 | 2 | 3 |
| Tolerancia a fallos | Ninguna | Alta: resiste el fallo de 1 disco | Media: resiste el fallo de 1 disco |
| Rendimiento | Excelente en lectura y escritura | Bueno en lectura, lento en escritura | Muy bueno en lectura, lento en escritura por la paridad |
| Capacidad | La suma de los discos | La de un disco | La suma de los discos menos uno |
| Uso principal | Velocidad y archivos temporales | Sistemas operativos y datos críticos | Servidores de archivos y bases de datos |

| Pregunta | Respuesta corta |
|---|---|
| ¿Cómo se llaman en Windows el RAID 0 y el RAID 1? | Volumen seccionado y volumen reflejado |
| ¿Cuánta capacidad tiene un RAID 1 de dos discos de 6 GB? | La de un disco: unos 6 GB |
| ¿Y un RAID 0 con los mismos discos? | La suma: unos 12 GB |
| ¿Por qué se apagó la máquina para quitar el disco? | Para simular un fallo y añadir el disco nuevo |
