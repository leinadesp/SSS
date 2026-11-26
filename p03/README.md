# P3. Automatización y alerta ante caída
<!-- etiquetas: systemd, journalctl, rc.local, Discord, webhook -->

## Objetivo
Que una máquina, tras cada arranque, deje un informe de si el apagado anterior fue limpio o una caída, y avise por Discord cuando fue una caída.

## Cómo funciona
```mermaid
flowchart TD
    A([Arranque]) --> B["systemd lanza<br/>post-reboot-check.service"]
    B --> C["reporte-reinicio.sh<br/>lee journalctl -b -1"]
    C --> E{"¿Hay mensajes de<br/>apagado ordenado?"}
    E -- sí --> L["LIMPIO"]
    E -- no --> S["CAÍDA SUCIA"]
    E -- sin datos --> U["DESCONOCIDO"]
    L --> I["Informe en /var/log"]
    S --> I
    U --> I
    S --> W["Aviso por webhook a Discord"]
```

Un apagado ordenado deja en el diario mensajes de systemd (`Reached target ... Power-Off`, `Journal stopped`). Una caída (corte de luz, bloqueo) corta el registro de golpe, sin esos mensajes. El script busca esas líneas y decide.

## Qué hice
1. Escribí `reporte-reinicio.sh`: clasifica el arranque anterior y recoge errores del kernel y espacio en disco.
2. **Parte A:** lo lancé al arrancar con `/etc/rc.local`, el método heredado.
3. **Parte B:** lo lancé con una unidad de systemd de tipo `oneshot`, el método moderno.
4. **Mejora:** una segunda versión envía el aviso a Discord con un **webhook**.
5. **Ampliación:** monté el mismo sistema en un servidor de producción, con pruebas fuera de horas punta y copia de seguridad.

## Comandos y configuración clave
```bash
journalctl --list-boots                    # 0 = arranque actual, -1 = el anterior
journalctl -b -1 -n 100 --no-pager         # final del arranque anterior
journalctl -k -b -1 -p err -n 15           # errores del kernel del arranque anterior
```

La unidad de systemd:

```ini
[Unit]
Description=Informe post-arranque con alerta a Discord
After=local-fs.target systemd-journal-flush.service time-sync.target network-online.target
Wants=network-online.target          # espera a que haya red (hace falta para avisar)

[Service]
Type=oneshot                         # espera a que el script termine y mira su código de salida
ExecStart=/usr/local/bin/reporte-reinicio-discord.sh
RemainAfterExit=yes

[Install]
WantedBy=multi-user.target
```

```bash
systemd-analyze verify /etc/systemd/system/post-reboot-check.service   # sintaxis
systemctl enable --now post-reboot-check.service     # enable = en cada arranque; --now = ya
```

El envío al webhook, sin guardar el secreto en el script:

```bash
source /etc/reporte-reinicio/discord.conf            # contiene WEBHOOK_URL (permisos 600)
jq -n --arg t "$TEXTO" '{embeds:[{title:"Caída detectada",description:$t,color:15158332}]}' |
  curl -sS --max-time 10 --retry 5 --retry-delay 5 --retry-all-errors \
       -H "Content-Type: application/json" -d @- "$WEBHOOK_URL"
```

| | `rc.local` | unidad systemd |
|---|---|---|
| Origen | SysV init, solo por compatibilidad | Nativo de systemd |
| Dependencias | Las fija el sistema | Las declaras tú: montajes, reloj, red |
| Tipo | `forking` | `oneshot` con `RemainAfterExit` |
| Errores | Un fallo corta el resto | La unidad queda en `failed` y se ve con `systemctl --failed` |

## Problemas y soluciones
| Problema | Causa | Solución |
|---|---|---|
| `rc.local` no se ejecutaba | Sin el bit de ejecución, systemd lo ignora | `chmod 755 /etc/rc.local` |
| No había arranque anterior en el diario | El diario estaba en RAM | `Storage=persistent` en `journald.conf.d` |
| Discord no admitía el nombre del canal | No acepta `&` ni mayúsculas | Usar un nombre en minúsculas con guiones |
| El aviso fallaba al arrancar | La red aún no estaba lista | `network-online.target` y reintentos de `curl` |
| Falsos «LIMPIO» en producción | Cada sesión de cron escribe `Reached target Shutdown` | Mirar solo los mensajes de PID 1 y de journald |
| `fail2ban` bloqueado por SELinux | Política en modo Enforcing | Módulo local de SELinux |

## Cómo lo comprobé
- Simulé un corte de luz con `echo b > /proc/sysrq-trigger`: reinicio inmediato, sin sincronizar ni desmontar.
- Al arrancar, el sistema de ficheros recupera su diario y llega un aviso **rojo** al canal.
- Con un reinicio normal el informe sale como **LIMPIO** y no se avisa.
- `curl -w '%{http_code}'` al webhook devuelve **204** cuando el mensaje se envía.

## Resultado
Al simular una caída, el siguiente arranque envía a Discord un aviso con el diagnóstico: tipo de caída, errores del kernel y espacio en disco.

## Lo aprendido
- systemd permite decidir **cuándo** se ejecuta un script y de qué depende.
- `Type=oneshot` es para tareas que terminan; `simple` es para demonios que se quedan en marcha.
- Un webhook es una URL que recibe un POST con JSON. Su token es un secreto: va en un fichero con permisos 600, nunca en el código ni en un repositorio.
- El script solo avisa cuando el servidor **vuelve** a arrancar. Si no arranca, hace falta un monitor externo.
- En producción se prueba fuera de horas punta y con copia de seguridad.

## Permisos de los archivos
| Archivo | Permisos | Motivo |
|---|---|---|
| `/usr/local/bin/reporte-reinicio*.sh` | 750 | Lo ejecuta root: si otro pudiera editarlo, ejecutaría código como root en cada arranque |
| `/etc/rc.local` | 755 | Necesita el bit de ejecución o systemd lo ignora |
| `post-reboot-check.service` | 644 | systemd solo lo lee; una unidad no debe ser ejecutable |
| `/etc/reporte-reinicio/discord.conf` | 600 | Contiene el token del webhook |
| `/var/log/post_reboot_diagnostico.log` | 640 | Contiene errores del kernel |

## Preguntas que pueden salir
| Pregunta | Respuesta corta |
|---|---|
| ¿Cómo sabe el script que la caída fue sucia? | Mira el final del diario del arranque anterior (`journalctl -b -1`). Si no están los mensajes de apagado de systemd, el registro se cortó de golpe. |
| ¿Por qué `oneshot` y no `simple`? | El script hace su tarea y termina. `oneshot` espera a que acabe y comprueba su código de salida. |
| ¿Qué es un webhook? | Una URL que recibe datos por HTTP, normalmente un POST con JSON. El emisor «empuja» el aviso cuando ocurre el evento, sin que el receptor tenga que preguntar. |
| ¿Cómo se autentica un webhook de Discord? | Con el token que va dentro de la URL. Se protege con HTTPS y guardando la URL con permisos 600, fuera del script. |
| ¿Qué códigos devuelve? | 204 enviado sin cuerpo, 400 JSON mal formado, 401 o 403 sin autorización, 404 webhook inexistente y 429 demasiadas peticiones. |
| ¿Por qué el script termina siempre con `exit 0`? | `rc.local` usa `sh -e` y un fallo del informe no debe romper el arranque. |
| ¿Por qué el diario tiene que ser persistente? | En memoria se pierde al apagar, y entonces no habría arranque anterior que leer. |

## Fuentes
- [Webhooks de Discord](https://discord.com/developers/docs/resources/webhook) · [systemd.service](https://www.freedesktop.org/software/systemd/man/latest/systemd.service.html) · [journalctl](https://www.freedesktop.org/software/systemd/man/latest/journalctl.html)
