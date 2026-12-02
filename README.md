# Prácticas de 2º de ASIR (SAD, SRI y ADA)

Resumen corto de las prácticas que voy haciendo en 2º de ASIR. Las tres asignaturas (Seguridad y Alta Disponibilidad, Servicios de Red e Internet y Administración de Sistemas Operativos, con su nombre nuevo) se dan como una sola, así que las prácticas van todas juntas.

No son las prácticas enteras, pero tampoco un resumen de dos líneas. Cada práctica tiene su propia página con un diagrama de cómo funciona, lo que hice, los comandos y la configuración clave, los problemas que me encontré y cómo los resolví, cómo lo comprobé, el resultado, lo que aprendí y las preguntas que pueden salir.

> Este repositorio no incluye IPs, contraseñas, claves ni datos personales. Donde hace falta una dirección uso valores genéricos (`IP_DEL_SERVIDOR`, `192.168.X.X`).

## Prácticas

| N.º | Práctica | De qué trata |
|---|---|---|
| P1 | [Llaves SSH](p01/README.md) | Máquina virtual Debian con SSH, acceso solo con llave RSA y PostgreSQL instalado en local |
| P2 | [Configuración de red](p02/README.md) | Red de dos máquinas Linux (Debian y Rocky) con la suite `ip`, el gestor de cada distro y cortafuegos |
| P3 | [Automatización y alerta ante caída](p03/README.md) | Script de arranque que detecta si el apagado fue limpio o sucio y avisa por Discord |
| P4 | [Exprimiendo SSH](p04/README.md) | Endurecer `sshd`, agente, port knocking y túneles SSH (local, inverso y dinámico) |
| P5 | [Apache Guacamole y Cockpit](p05/README.md) | Escritorio remoto en el navegador instalado a mano, más administración web con Cockpit |
| P6 | [VS Code e IA](p06/README.md) | Entorno de desarrollo con un asistente de IA y una API mínima en Flask |
| P7 | [Guacamole con Docker en OCI](p07/README.md) | Guacamole en contenedores en una instancia de Oracle Cloud, accesible solo por túnel SSH |
| P8 | [Bastionado con MariaDB](p08/README.md) | Base de datos endurecida: red, TLS, roles, auditoría, copias cifradas y versión en Docker |
| P9 | [Docker en instancias OCI](p09/README.md) | Instancia en Oracle Cloud, SSH con clave y servidor web con Docker y Compose |
| P10 | [VPS en la nube y dominio](p10/README.md) | VPS de otro proveedor, Docker, Nextcloud, Uptime Kuma y un dominio propio |
| P11 | [El misterio de la Cripta Digital](p11/README.md) | Mini-CTF: servidor WebDAV con retos y base de datos alcanzada con túneles SSH |
| P12 | [SRI & SAD, qué bonita unión](p12/README.md) | Proxy inverso, certificados, WebDAV, Docker a fondo, npm con Uptime Kuma y osTicket |
| P13 | [Seguridad perimetral en OCI. Router Linux](p13/README.md) | Cortafuegos en dos capas en la nube (Security List e iptables) y un router Linux con NAT, DMZ y reenvío de puertos |

## Material de apoyo

Dos páginas que juntan lo que se repite en varias prácticas.

| Tema | De qué trata |
|---|---|
| [Túneles SSH](extras/tuneles/README.md) | Túnel local, remoto y dinámico, sus parámetros y cómo dejarlos funcionando |
| [Aplicar cambios sin reiniciar](extras/cambios/README.md) | Cómo se aplica y dónde se guarda cada configuración de las prácticas |

## Guías anteriores

Las entradas del antiguo blog de danielcastilla.es, pasadas aquí como guías, en el mismo formato que las prácticas (objetivo, cómo funciona, qué hice, comandos, problemas y preguntas). Son instalaciones y configuraciones de cursos anteriores. Cada guía tiene su carpeta dentro de `guias/`.

## Enlaces importantes

| Qué | Enlace |
|---|---|
| Imágenes de Docker Hub | https://hub.docker.com/u/leinadesp |
| Dominios de prueba | `trixieando.com`, `trixieando.es`, `trixieando.online` |

## Sobre la numeración

La profesora ha renumerado las prácticas varias veces durante el curso, y alguna se dejó en pausa. Aquí uso la **numeración actual**, que es la de los títulos de las entregas. Si ves que una práctica se llamó de otra forma antes, es por eso.
