# RAID 5 por software en Ubuntu con mdadm
<!-- etiquetas: RAID, RAID 5, mdadm, Ubuntu Desktop 24.04, Administración de discos, Proxmox -->
<!-- fecha: 2026-02-08 16:40 -->

## Objetivo
Montar un RAID 5 por software en Ubuntu con `mdadm`, con tres discos de datos y uno de reserva, dejarlo montado de forma permanente, simular el fallo de un disco para ver cómo la reserva ocupa su sitio sin perder datos, y reponer después el disco averiado con uno nuevo.

## Cómo funciona
Un **RAID por software** lo gestiona el propio sistema operativo. En Linux lo hace el módulo `md` del kernel y se maneja con la herramienta `mdadm`. El resultado es un dispositivo (`/dev/md0`) que se usa como si fuera un disco normal.

El **RAID 5** reparte los datos entre todos los discos y guarda además una **paridad**, que es un dato de control calculado con los demás. Si falla un disco, la paridad permite reconstruir lo que contenía. Con tres discos de 6 GB, uno equivale a paridad y quedan 12 GB útiles (la capacidad de `n - 1` discos).

Un **disco de reserva** (*spare*) no guarda datos mientras todo va bien. Si un disco falla, el RAID lo usa solo y reconstruye en él lo que se perdió.

```mermaid
flowchart LR
    subgraph MD["/dev/md0: RAID 5 (12 GB útiles)"]
        A["Disco 1<br/>datos + paridad"]
        B["Disco 2<br/>datos + paridad"]
        C["Disco 3<br/>datos + paridad"]
    end
    S["Disco 4<br/>reserva"]
    S -. "si uno falla, entra aquí" .-> MD
    MD --> F["ext4 montado en /rd5"]
```

- **Tolera un fallo:** con un disco averiado el RAID sigue funcionando (modo degradado), pero con un segundo fallo se pierde todo.
- **La reserva acorta el riesgo:** la reconstrucción empieza sola, sin esperar a que alguien cambie el disco.
- **No sustituye a una copia de seguridad:** protege contra un disco roto, no contra un borrado o un virus.

## Qué hice
Trabajé en una máquina virtual con Ubuntu Desktop 24.04 en un servidor Proxmox. Tenía el disco del sistema (100 GB) y cuatro discos nuevos de 6 GB, que aparecían como `sdb`, `sdc`, `sdd` y `sde`.

**Parte 1: crear el RAID 5 con una reserva**

1. Creé la carpeta donde se montaría el RAID (`/rd5`) y comprobé con GParted y con `lsblk` que los cuatro discos estaban vacíos.
2. Actualicé los paquetes e instalé `mdadm`.
3. Creé el RAID 5 con tres discos activos y uno de reserva.
4. Formateé `/dev/md0` con `ext4` y lo monté en la carpeta.
5. Guardé la configuración del RAID en `/etc/mdadm/mdadm.conf` y actualicé el `initramfs`, para que el sistema lo reconozca al arrancar.
6. Añadí una línea a `/etc/fstab` con el **UUID** del sistema de ficheros, para que se monte solo en cada arranque.
7. Copié dos imágenes al RAID (con `sudo`, porque la carpeta es de root) y comprobé el estado con `lsblk`, `mdadm --detail`, `df -h` y `cat /etc/fstab`.

**Parte 2: simular un fallo y reponer el disco**

1. Con `cat /proc/mdstat` vi el RAID sano: tres discos activos y uno de reserva.
2. Marqué `sdb` como averiado. La reserva (`sde`) empezó a reconstruir enseguida y, al terminar, ocupó su lugar: tres discos activos, uno averiado y ninguna reserva.
3. Comprobé que las imágenes seguían en el RAID.
4. En Proxmox quité el disco averiado y añadí uno nuevo de 6 GB, que en la máquina apareció como `/dev/sdf`.
5. Intenté sacar el disco averiado del RAID y falló, porque ya no estaba en él. Añadí el disco nuevo con `--add`.
6. Volví a tener tres discos activos y uno de reserva, con el RAID limpio.

## Comandos y configuración clave
### Parte 1: crear, formatear y montar
```bash
sudo mkdir /rd5                      # carpeta donde se montará el RAID
lsblk                                # discos disponibles: sdb, sdc, sdd y sde (6 GB)
sudo apt update && sudo apt install -y mdadm

# RAID 5 con 3 discos activos y 1 de reserva
sudo mdadm --create /dev/md0 --level=5 --raid-devices=3 /dev/sdb /dev/sdc /dev/sdd --spare-devices=1 /dev/sde

sudo mkfs.ext4 -F /dev/md0           # sistema de ficheros
sudo mount /dev/md0 /rd5
```

- **--level=5:** nivel de RAID.
- **--raid-devices=3:** discos que forman el RAID.
- **--spare-devices=1:** discos de reserva, que se escriben después de los activos.
- **-F en mkfs:** fuerza el formateo sin preguntar.

### Hacerlo permanente
```bash
sudo mdadm --detail --scan | sudo tee /etc/mdadm/mdadm.conf   # guarda cómo se monta el RAID
sudo update-initramfs -u                                      # lo incluye en el arranque
sudo blkid /dev/md0                                           # UUID del sistema de ficheros
sudo nano /etc/fstab
```

Línea añadida al final de `/etc/fstab` (con el UUID que da `blkid`):

```
UUID=UUID_DEL_SISTEMA_DE_FICHEROS  /rd5  ext4  defaults,nofail  0  2
```

- **UUID en vez de `/dev/md0`:** los nombres de los discos pueden cambiar entre arranques; el UUID no.
- **nofail:** si el RAID no está disponible, el sistema arranca igualmente.
- **0 2:** sin copia con `dump` y revisión de disco después de la del sistema (que lleva el 1).
- **Los dos UUID son distintos:** el del RAID (`mdadm.conf`) y el del sistema de ficheros (`fstab`).

### Comprobar el estado
```bash
lsblk -p                    # los cuatro discos cuelgan de /dev/md0 (tipo raid5)
sudo mdadm --detail /dev/md0
df -h /rd5
cat /etc/fstab
cat /proc/mdstat
```

Lo que enseña `mdadm --detail` con el RAID sano:

| Campo | Valor | Qué significa |
|---|---|---|
| Raid Level | raid5 | Nivel del RAID |
| Array Size | 11,99 GiB | Capacidad útil (3 discos de 6 GB menos la paridad) |
| Raid Devices / Total Devices | 3 / 4 | Tres activos y cuatro en total (uno es de reserva) |
| State | clean | El RAID está sano |
| Layout y Chunk Size | left-symmetric y 512K | Cómo se reparten datos y paridad, y el tamaño de cada bloque |
| Spare Devices | 1 | Un disco de reserva |

En `/proc/mdstat`, `[3/3] [UUU]` significa que los tres discos están activos (U = *up*), y la `(S)` marca la reserva.

### Parte 2: simular un fallo
```bash
cat /proc/mdstat                          # [3/3] [UUU]
sudo mdadm /dev/md0 --fail /dev/sdb       # simula que sdb se ha estropeado
cat /proc/mdstat                          # [3/2] [_UU] y recovery con un porcentaje
sudo mdadm --detail /dev/md0              # la reserva ya es un disco activo y sdb sale como faulty
```

Mientras reconstruye, `/proc/mdstat` enseña `[3/2] [_UU]` (falta un disco, `_`) y una barra de `recovery` con el porcentaje. En este caso, con discos virtuales de 6 GB, terminó en menos de un minuto.

### Parte 2: reponer el disco
```bash
lsblk                                     # aparece el disco nuevo: sdf
sudo mdadm /dev/md0 --remove /dev/sdb     # sacar el averiado (aquí falló: ya no estaba)
sudo mdadm /dev/md0 --add /dev/sdf        # añadir el nuevo: queda como reserva
sudo mdadm --detail /dev/md0              # 3 activos, 1 de reserva y State: clean
```

- **--fail, --remove y --add:** marcar un disco como averiado, sacarlo del RAID y añadir uno nuevo.
- **El disco nuevo entra como reserva:** como el RAID ya tiene sus tres discos activos, el nuevo se queda esperando.

## Problemas y soluciones
- **«Permiso denegado» al copiar al RAID:** el sistema de ficheros recién creado es de root. Se copió con `sudo cp`; para uso normal habría que cambiar el propietario de la carpeta con `chown`.
- **`--remove` y `--fail` dieron «No such device»:** el disco averiado ya no estaba en el RAID, porque lo había quitado desde Proxmox. No hay que sacar lo que ya no está.
- **Los nombres de los discos cambian:** tras reconstruir y reiniciar, los discos aparecen con otras letras (`sdb`, `sdc`, `sdd`...). Por eso el montaje usa el UUID y el RAID se identifica por su superbloque, no por la letra.
- **Se llena la pantalla de `snap`:** `lsblk` enseña muchos dispositivos `loop` de Ubuntu Desktop. No son discos y se pueden ignorar, o filtrar con `lsblk -p | grep -v loop`.

## Cómo lo comprobé
- **Antes de crearlo:** `lsblk` y GParted enseñaron los cuatro discos de 6 GB sin particiones.
- **Después de crearlo:** `lsblk -p` mostró los cuatro discos con `/dev/md0` de tipo `raid5` montado en `/rd5`, y `df -h` indicó 12 GB de tamaño con un 1 % usado.
- **Persistencia:** `cat /etc/fstab` enseña la línea del RAID con su UUID.
- **Con un fallo:** `/proc/mdstat` pasó de `[UUU]` a `[_UU]` con la reconstrucción en marcha, y `mdadm --detail` enseñó un disco `faulty` y otro, antes de reserva, ya `active sync`.
- **Los datos:** las dos imágenes seguían en la carpeta del RAID después del fallo.
- **Tras reponer el disco:** `mdadm --detail` marcó `State: clean`, 3 activos y 1 de reserva, y `lsblk` enseñó los cuatro discos de nuevo dentro de `md0`.

## Resultado
Queda un RAID 5 de 12 GB montado en `/rd5`, que sobrevive al reinicio y aguanta la rotura de un disco: la reserva entra sola, reconstruye y no se pierde ningún fichero. Después de reponer el disco averiado, el RAID vuelve a tener tres discos activos y uno de reserva.

## Lo aprendido
- Un RAID 5 da `n - 1` discos de capacidad y tolera un solo fallo; con el RAID degradado hay que reponer el disco cuanto antes.
- Un disco de reserva hace que la reconstrucción empiece sin intervención.
- Para que un RAID sobreviva al reinicio hay que guardar su configuración (`mdadm.conf` y `initramfs`) y montarlo desde `/etc/fstab` por UUID.
- Las letras de los discos (`sdb`, `sdc`...) no son fijas: no hay que fiarse de ellas.
- `/proc/mdstat` es la forma más rápida de ver el estado y el progreso de la reconstrucción.
- El RAID no sustituye a una copia de seguridad.

## Preguntas que pueden salir
- **¿Qué es un RAID por software?** Un RAID gestionado por el sistema operativo, sin controladora especial. En Linux lo hace `md` con la herramienta `mdadm`.
- **¿Cuánta capacidad tiene un RAID 5?** La de `n - 1` discos: con tres de 6 GB, 12 GB. El resto se usa para la paridad.
- **¿Cuántos discos pueden fallar en un RAID 5?** Uno. Con dos averiados se pierden los datos.
- **¿Qué es la paridad?** Un dato calculado a partir de los demás, que permite reconstruir lo que había en el disco que falla.
- **¿Para qué sirve un disco de reserva?** Para entrar solo al RAID cuando falla un disco y reconstruir en él los datos, sin esperar a que alguien lo cambie.
- **¿Qué significa `[3/2] [_UU]` en `/proc/mdstat`?** El RAID debería tener 3 discos y solo tiene 2 activos; el guion bajo es el que falta.
- **¿Cómo se simula un fallo?** Con `mdadm /dev/md0 --fail /dev/sdb`.
- **¿Cómo se repone un disco?** Se saca el averiado con `--remove`, se añade el nuevo con `--add` y se espera a que termine la reconstrucción.
- **¿Para qué sirven `mdadm.conf` y `update-initramfs`?** Para que el sistema reconozca el RAID al arrancar con el mismo nombre.
- **¿Por qué se monta por UUID en `fstab`?** Porque las letras de los discos cambian entre arranques y el UUID no.
- **¿Qué hace `nofail` en `fstab`?** Evita que el arranque falle si el RAID no está disponible.
- **¿Un RAID sustituye a una copia de seguridad?** No: protege de la rotura de un disco, pero no de borrados, errores ni virus.

## Fuentes
- [mdadm(8): manual](https://man7.org/linux/man-pages/man8/mdadm.8.html)
- [Kernel de Linux: RAID arrays (md)](https://docs.kernel.org/admin-guide/md.html)
- [Red Hat: sustituir un disco averiado en un RAID](https://docs.redhat.com/en/documentation/red_hat_enterprise_linux/10/storage-replacing_a_failed_disk_in_raid)
