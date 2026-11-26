# Túneles SSH: tipos, comandos y persistencia
<!-- etiquetas: SSH, -L, -R, -D, systemd, autossh -->

Los túneles aparecen en las prácticas P4, P7, P8 y P11. Aquí está todo junto: qué es cada uno, cuándo usarlo, los parámetros y cómo dejarlos funcionando.

## Qué es un túnel y qué ve el cortafuegos
El tráfico de otro puerto viaja encapsulado y cifrado dentro de una conexión SSH. El cortafuegos solo ve una conexión al puerto de SSH y no sabe qué va dentro. Por eso un túnel permite llegar a servicios que solo escuchan en local o que el cortafuegos bloquea.

Es muy útil para administrar, pero también es una forma de saltarse el cortafuegos. Por eso, a un usuario que no debe tenerlos se le quitan con `AllowTcpForwarding no` en un bloque `Match User`.

| Tipo | Opción | Dónde se abre el puerto | Para qué sirve |
|---|---|---|---|
| Local | `-L` / `LocalForward` | En el **cliente** | Llegar desde el cliente a un servicio que solo es accesible desde el servidor |
| Remoto (inverso) | `-R` / `RemoteForward` | En el **servidor** | Publicar en el servidor un servicio del cliente; da acceso a una máquina que no admite conexiones entrantes |
| Dinámico | `-D` / `DynamicForward` | En el cliente (proxy SOCKS) | Llegar a muchos destinos saliendo desde el servidor |

Fórmulas: `-L puerto_local:destino:puerto_destino` y `-R puerto_remoto:destino:puerto_destino`. En el local, **el destino se resuelve desde el servidor**; en el remoto, **desde el cliente**.

## Túnel local (-L)
Caso de uso: un panel que solo escucha en `127.0.0.1:8080` del servidor (como Guacamole en la P7) o una terminal web que solo escucha en local (P4).

```mermaid
sequenceDiagram
    participant N as Navegador del PC
    participant PC as ssh en el PC
    participant S as Servidor
    participant A as Aplicación del servidor
    N->>PC: http://localhost:8080
    PC->>S: por dentro del túnel (puerto 22)
    S->>A: conecta a 127.0.0.1:8080
    A-->>N: respuesta por el mismo camino
    Note over PC,S: Hay dos «localhost» distintos unidos por el túnel
```

```bash
ssh -L 8080:127.0.0.1:8080 usuario@IP_DEL_SERVIDOR
# navegador: http://localhost:8080
```

Hay **dos «localhost» distintos**: el del PC, donde `ssh` abre el puerto, y el del servidor, que es el destino.

## Túnel remoto o inverso (-R)
Caso de uso: soporte técnico a un equipo detrás de NAT o de un cortafuegos que no deja entrar conexiones. Es el equipo quien abre la conexión hacia el servidor y publica allí un puerto que vuelve a su propio SSH. En la P11 se usa para sacar una base de datos de una red privada.

```mermaid
sequenceDiagram
    participant L as Equipo detrás de NAT<br/>(cliente)
    participant S as Servidor
    participant T as Técnico (en el servidor)
    L->>S: ssh -R 2200:localhost:22 (conexión saliente)
    Note over S: Escucha en 127.0.0.1:2200
    T->>S: ssh -p 2200 usuario@localhost
    S->>L: por dentro del túnel, al puerto 22 del equipo
    L-->>T: sesión abierta, sin haber abierto nada de entrada
```

```bash
# En el equipo (cliente): publica en el servidor el puerto 2200, que lleva al 22 del equipo
ssh -R 2200:localhost:22 usuario@IP_DEL_SERVIDOR

# En el servidor:
ss -tlnp | grep 2200                  # escucha solo en el loopback (GatewayPorts no)
ssh -p 2200 usuario@localhost         # entra en el equipo
```

- Para que el puerto remoto escuche en todas las interfaces haría falta `GatewayPorts yes` en el servidor.
- Con `-A` se reenvía el agente de claves: la clave se queda en el equipo. **Riesgo:** mientras dura la sesión, root en el servidor podría usar el agente. Solo con servidores de confianza.

## Túnel dinámico (-D)
Abre un proxy SOCKS5 en el cliente. Cada conexión elige su destino y lo resuelve el servidor. Sirve en una Wi-Fi pública o para llegar a varios servicios internos sin un túnel para cada uno.

```mermaid
flowchart LR
    APP["Navegador o curl<br/>proxy SOCKS5 127.0.0.1:1080"] --> SSHC["ssh -D 1080<br/>en el cliente"]
    SSHC ==>|"túnel SSH"| SRV["Servidor"]
    SRV --> D1["Servicio interno 1"]
    SRV --> D2["Servicio interno 2"]
    SRV --> D3["Internet"]
```

```bash
ssh -f -N -D 1080 usuario@IP_DEL_SERVIDOR            # proxy SOCKS5 en el puerto 1080
curl -sk --socks5-hostname 127.0.0.1:1080 https://localhost:4200
pkill -f "ssh -f -N -D 1080"                         # cerrarlo
```

Con `--socks5-hostname` el nombre `localhost` se resuelve **en el servidor**, así que la petición llega a sus servicios y no a los del cliente. Para un navegador basta con configurar un proxy SOCKS5 en `127.0.0.1:1080`.

## Parámetros que hay que saber explicar
| Parámetro | Significado |
|---|---|
| `-f` | Pasa `ssh` a segundo plano tras autenticar; el túnel sigue sin ocupar la terminal |
| `-N` | No ejecuta comando remoto ni abre shell; solo el reenvío |
| `-L`, `-R`, `-D` | Tipo de túnel (local, remoto, dinámico) |
| `-A` | Reenvía el agente de claves al servidor |
| `-i clave` | Qué clave privada usar |
| `-o ServerAliveInterval=30` | Envía un *keepalive* cada 30 s por el canal cifrado |
| `-o ServerAliveCountMax=3` | Cierra la conexión tras 3 *keepalives* sin respuesta |
| `-o ExitOnForwardFailure=yes` | `ssh` termina si no puede abrir el puerto, en lugar de quedar conectado sin túnel |
| `-p puerto` | Puerto del servidor SSH |

## Cómo dejarlo funcionando sin reiniciar
**1. Definirlo en `~/.ssh/config` del cliente.** El comando queda corto y reproducible:

```text
Host tunel
  HostName IP_DEL_SERVIDOR
  User usuario
  IdentityFile ~/.ssh/clave
  LocalForward 8080 127.0.0.1:8080
  ServerAliveInterval 30
  ServerAliveCountMax 3
```

**2. Lanzarlo en segundo plano y que sobreviva al cierre de la terminal.**

```bash
# Linux
ssh -f -N tunel
```

```powershell
# Windows: ventana oculta, con -L explícito y keepalive
Start-Process ssh -ArgumentList "-N","-L","8080:127.0.0.1:8080","-o","ServerAliveInterval=30","-o","ExitOnForwardFailure=yes","tunel" -WindowStyle Hidden
```

En Windows se usa `Start-Process` porque con `ssh -f` la terminal no devuelve el prompt.

**3. Comprobarlo y cerrarlo.**

```powershell
Get-Process ssh
Get-NetTCPConnection -LocalPort 8080 -State Listen
Stop-Process -Name ssh -Force            # cierra TODOS los ssh.exe
```

```bash
ss -tlnp | grep 8080
pkill -f "ssh -f -N"
```

La clave de un túnel automático se genera **sin frase de paso**, para que pueda lanzarse sin interacción. Por eso conviene limitarla con `restrict` en el servidor.

**4. Que se levante solo al arrancar.** Hay dos formas habituales:

```bash
# autossh reconecta si se cae
autossh -M 0 -f -N -o ServerAliveInterval=30 -o ServerAliveCountMax=3 tunel
```

```ini
# /etc/systemd/system/tunel.service
[Unit]
Description=Túnel SSH
After=network-online.target
Wants=network-online.target

[Service]
User=usuario
ExecStart=/usr/bin/ssh -N -o ExitOnForwardFailure=yes -o ServerAliveInterval=30 -o ServerAliveCountMax=3 tunel
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

```bash
systemctl daemon-reload ; systemctl enable --now tunel.service      # sin reiniciar
```

## Problemas habituales
| Problema | Causa | Solución |
|---|---|---|
| El túnel se abre pero no responde | Si se abrió con una VPN activa y luego se apagó, la conexión de fondo queda inservible | Cerrar el proceso y relanzarlo |
| `ssh` queda conectado sin túnel | No pudo abrir el puerto (ya estaba en uso) | `ExitOnForwardFailure=yes`, para que termine y se note |
| El puerto remoto no es accesible desde fuera | Por defecto solo escucha en el loopback | `GatewayPorts yes` en el servidor, si de verdad hace falta |
| El túnel se cae a los minutos | Un cortafuegos o NAT cierra las conexiones inactivas | `ServerAliveInterval` |
