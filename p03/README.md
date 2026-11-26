# P3. Automatización y alerta ante caída

## Objetivo
Que una máquina, tras cada arranque, deje un informe de si el apagado anterior fue limpio o una caída, y avise por Discord.

## Qué hice
- Escribí un script (`reporte-reinicio.sh`) que lee el diario de systemd del arranque anterior y decide: **limpio**, **caída sucia** o **desconocido**. También recoge errores del kernel y el espacio en disco.
- **Parte A:** lo lancé al arrancar con `/etc/rc.local`, el método heredado.
- **Parte B:** lo lancé con una unidad de systemd de tipo `oneshot` (el método moderno).
- Añadí el aviso a Discord con un **webhook**.
- Ampliación: monté el mismo sistema en un servidor de producción.

## Comandos y conceptos clave
```
journalctl --list-boots                    # 0 = arranque actual, -1 = el anterior
journalctl -b -1 -n 100 --no-pager         # final del arranque anterior
journalctl -k -b -1 -p err                 # errores del kernel
systemctl enable --now post-reboot-check.service
systemd-analyze verify /etc/systemd/system/post-reboot-check.service
echo b > /proc/sysrq-trigger               # simula un corte de luz
```
- Un apagado ordenado deja mensajes de systemd en el diario. Una caída corta el registro de golpe.
- El diario tiene que ser **persistente** (`Storage=persistent`), o se pierde el arranque anterior.
- **Webhook:** una URL que recibe un POST con JSON. Discord responde **204** si el mensaje se envió.
- La URL del webhook contiene un token: **no va en el script**, sino en un fichero con permisos 600.

| | rc.local | unidad systemd |
|---|---|---|
| Dependencias | Las fija el sistema | Las declaras tú (red, montajes, reloj) |
| Errores | Un fallo corta el resto | La unidad queda en `failed` |

## Resultado
Al simular una caída, el siguiente arranque envía un aviso rojo al canal de Discord con el diagnóstico.

## Lo aprendido
- systemd permite decidir **cuándo** se ejecuta un script con precisión.
- Un secreto nunca debe estar en el código ni en un repositorio.
- En producción hay que probar fuera de horas punta y con copia de seguridad.

## Fuentes
- [Webhooks de Discord](https://discord.com/developers/docs/resources/webhook) · [systemd.service](https://www.freedesktop.org/software/systemd/man/latest/systemd.service.html)
