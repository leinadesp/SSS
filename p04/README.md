# P4. Exprimiendo SSH

## Objetivo
Endurecer un servidor SSH opción a opción y practicar agente, `known_hosts`, port knocking y los tres tipos de túnel.

## Qué hice
- Dejé los cambios en un fichero propio, `sshd_config.d/10-p4.conf`, y comprobé cada uno con `sshd -T`.
- Endurecí: sin root, solo llaves, límite de intentos, tiempo de espera, lista blanca por grupo, bloqueo por usuario y origen, puerto distinto y solo algoritmos modernos.
- Probé el agente (`ssh-agent`) y qué hace falta cuando cambia la clave de un servidor (`known_hosts`).
- Configuré **port knocking** con `knockd`.
- Probé los tres túneles.

## Comandos y conceptos clave
```
sshd -t && systemctl restart ssh          # validar y aplicar
sshd -T -C user=u,addr=IP,host=h          # configuración efectiva para un caso
ssh-add -l ; ssh-keygen -R servidor       # agente y known_hosts
```

| Túnel | Opción | Para qué |
|---|---|---|
| Local | `-L 4200:127.0.0.1:4200` | Llegar a un servicio que solo escucha en local |
| Inverso | `-R 2200:localhost:22` | Que el servidor entre en el cliente |
| Dinámico | `-D 1080` | Proxy SOCKS: sale desde el servidor |

- En sshd **vale la primera aparición** de cada opción; por eso se usan ficheros `.d` y los `Match` van al final.
- Orden de evaluación: `DenyUsers`, `AllowUsers`, `DenyGroups`, `AllowGroups`. Una denegación gana a la lista blanca.
- **Port knocking:** `knockd` vigila paquetes SYN; si llega la secuencia secreta (`PUERTO1,PUERTO2,PUERTO3`), `ufw` abre el 22 solo para esa IP durante 30 s.
- `ListenAddress` fija la IP en el fichero: al cambiar de red hay que actualizarla.

## Resultado
Un servidor SSH con el 22 cerrado que solo se abre con la secuencia correcta, y los tres túneles funcionando.

## Lo aprendido
- Cada medida se prueba de forma negativa: comprobar que lo prohibido falla.
- Cerrar un puerto no siempre basta: el servicio puede seguir accesible por otra vía.
- Los túneles son la forma más sencilla de llegar a servicios sin exponerlos.

## Fuentes
- [Manual de sshd_config (OpenSSH)](https://man.openbsd.org/sshd_config) · [knockd](https://linux.die.net/man/1/knockd)
