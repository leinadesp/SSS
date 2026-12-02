# PI-1. Documentación y gestión del conocimiento
<!-- etiquetas: Docs as Code, Markdown, Mermaid, GitHub, Trilium, Obsidian, Docker, Compose, WSL 2, ADR -->
<!-- repo: https://github.com/leinadesp/DOCUMENTACION-PI-ASIR -->

> **Estado:** terminada. Como el proyecto final sobre el que documentar aún no está asignado, documento el propio despliegue de Trilium y Obsidian, que servirá de entorno reutilizable para el proyecto intermodular.

## Objetivo
Documentar un proyecto técnico con la filosofía **Docs as Code** (documentación en Markdown dentro del repositorio y diagramas como código) y, a la vez, comparar y poner en marcha herramientas de gestión del conocimiento (PKM) que sirvan de cuaderno de bitácora: decisiones, errores y su solución, reparto de tareas y actas.

1. **Apartado A:** documentación técnica en la carpeta `docs/` de un repositorio público de GitHub.
2. **Apartado B:** matriz de decisión entre herramientas PKM y despliegue de dos de ellas.

El repositorio de esta práctica es independiente de este: [DOCUMENTACION-PI-ASIR](https://github.com/leinadesp/DOCUMENTACION-PI-ASIR). Aquí queda el resumen.

## Cómo funciona
```mermaid
flowchart TB
    subgraph PC["Portátil con Windows 11"]
        OB["Obsidian<br/>editor de la documentación"]
        VAULT["Repositorio clonado<br/>(bóveda de Obsidian)"]
        subgraph WSL["Docker Desktop sobre WSL 2"]
            TR["Trilium Notes :8080<br/>bitácora del proyecto"]
        end
        DATA[("Carpeta trilium-data<br/>datos persistentes")]
    end
    GH["GitHub<br/>carpeta docs/ con Mermaid renderizado"]
    OB -->|"escribe Markdown"| VAULT
    VAULT -->|"plugin Git: commit y push"| GH
    TR --- DATA
```

Se usan para cosas distintas: **Obsidian** edita la documentación técnica que vive en el repositorio y **Trilium** guarda la bitácora (decisiones, errores, actas y operación). Lo que se escribe en Obsidian llega a GitHub en dos comandos y queda en el historial de Git.

## Qué hice
**Apartado A: documentación en el repositorio**

1. Creé un repositorio público nuevo, con `README` y licencia **MIT**.
2. Consulté dos repositorios de referencia para ver cómo organizan `docs/`: un kit de Docs as Code con plantillas y un flujo de Actions, y el ejemplo oficial de GitHub basado en el método **Diátaxis**.
3. Redacté cuatro documentos en `docs/`: índice con tecnologías y versiones, arquitectura (con diagramas Mermaid de componentes y de secuencia), guía de despliegue desde cero y manual de usuario.
4. Dejé dos `README`: el de la raíz es la portada con los enlaces a la documentación y el de `docs/` es el índice de esa carpeta.

**Apartado B: herramientas PKM**

1. Comparé cinco herramientas (Obsidian, Trilium, BookStack, Wiki.js y Confluence) en una matriz con tipo, alojamiento, colaboración, formatos, extensiones, privacidad, coste, licencia y despliegue.
2. Preparé el entorno: **WSL 2** y **Docker Desktop**.
3. Desplegué **Trilium** con Docker Compose en su propio directorio dentro de `stacks`.
4. Instalé **Obsidian**, abrí el repositorio clonado como bóveda y añadí el plugin **Git**.
5. Monté en Trilium la bitácora con cuatro bloques: gestión y planificación, arquitectura y diseño, operaciones e incidencias.
6. Registré dos decisiones de arquitectura (ADR) y las incidencias.

## Comandos y configuración clave
```powershell
wsl --install                  # WSL 2 con Ubuntu; reiniciar si lo pide
wsl -l -v                      # la distribución debe usar la versión 2
docker --version
docker compose version

mkdir C:\stacks\trilium
cd C:\stacks\trilium
notepad docker-compose.yml     # crear el fichero con el Bloc de notas
docker compose up -d
docker ps                      # el contenedor debe salir Up y healthy
```

```yaml
services:
  trilium:
    image: triliumnext/trilium:latest
    container_name: trilium
    restart: unless-stopped
    ports:
      - "8080:8080"
    environment:
      TRILIUM_DATA_DIR: /home/node/trilium-data
    volumes:
      - ./trilium-data:/home/node/trilium-data
```

```powershell
git clone https://github.com/leinadesp/DOCUMENTACION-PI-ASIR.git
Set-Content .gitignore ".obsidian/"      # la configuración local de Obsidian no se sube
winget install --id Obsidian.Obsidian -e
```

| Pieza | Para qué sirve |
|---|---|
| `triliumnext/trilium` | Imagen de TriliumNext, la continuación mantenida del proyecto original, que está en modo de mantenimiento |
| `./trilium-data` | Volumen: los datos persisten al recrear el contenedor y basta copiar esta carpeta para hacer una copia de seguridad |
| `restart: unless-stopped` | El contenedor se levanta solo cuando arranca Docker Desktop |
| `.obsidian/` en `.gitignore` | Evita subir al repositorio la configuración local del editor |
| Plugin Git (Obsidian) | Añade las órdenes **Git: Commit all changes** y **Git: Push** en la paleta de comandos |

Para publicar un cambio desde Obsidian: escribir la nota, abrir la paleta (`Ctrl + P`), ejecutar **Git: Commit all changes** y después **Git: Push**.

### Matriz de decisión (resumen)
| Herramienta | Alojamiento | Colaboración | Coste y licencia | Ideal para |
|---|---|---|---|---|
| Obsidian | Local, archivos en el equipo | Sin tiempo real; por Git o con Sync de pago | Gratis; no es software abierto | Notas personales y chuletas |
| Trilium Notes | Autohospedado con Docker | Pensada para un usuario | Gratis, AGPL-3.0 | Base de conocimiento personal |
| BookStack | Autohospedado, necesita MySQL o MariaDB | Multiusuario con roles | Gratis, MIT | Wiki de equipo estructurada |
| Wiki.js | Autohospedado, necesita PostgreSQL | Multiusuario con grupos | Gratis, AGPL-3.0 | Wiki técnica sincronizada con Git |
| Confluence | Nube de Atlassian | Muy buena, en tiempo real | Gratis hasta 10 usuarios; después de pago | Empresa con Jira |

Los datos se contrastaron en las webs oficiales de cada herramienta el 22-11-2026, y pueden cambiar.

## Problemas y soluciones
| Problema | Causa | Solución |
|---|---|---|
| `wsl --version` decía que WSL no estaba instalado y `docker` no se reconocía | Docker Desktop usa WSL 2 como motor y WSL no estaba instalado | `wsl --install`, crear el usuario de Ubuntu, reiniciar y comprobar con `wsl -l -v` |
| Al pegar el `docker-compose.yml` en PowerShell las líneas salían desordenadas | La consola no gestiona bien el pegado de varias líneas | Crear el fichero con `notepad docker-compose.yml` y comprobarlo con `type`. En la consola, solo comandos de una línea |
| Trilium no respondía en `localhost:8080` tras reiniciar el equipo | Docker Desktop no estaba iniciado | Abrir Docker Desktop y esperar a que el motor esté en marcha. Quedó como procedimiento en la bitácora y en el manual de usuario |

## Cómo lo comprobé
- `docker ps` muestra el contenedor `trilium` en estado **Up** y **healthy**, y `http://localhost:8080` abre el asistente de Trilium.
- Los datos están en `trilium-data` y se conservan al recrear el contenedor.
- Creé una nota de prueba en Obsidian, la publiqué con el plugin Git y apareció en `docs/` con el mensaje de commit que genera el plugin.
- GitHub dibuja los diagramas Mermaid de `docs/`, y Trilium los dibuja con la vista previa activada.

## Resultado
Un repositorio con documentación técnica en `docs/`, una bitácora en Trilium con decisiones, errores y actas, y un flujo de trabajo en el que Obsidian publica en GitHub con dos órdenes.

## Lo aprendido
- **Docs as Code:** la documentación en Markdown tiene historial, autor y fecha en cada cambio; en un documento de Word hay que guardar copias y compararlas a mano.
- **Diagramas como código:** Mermaid se versiona con el resto y no hay imágenes que rehacer.
- **Reproducibilidad:** si los comandos están comprobados y en bloques de código, otra persona replica el despliegue siguiendo solo el texto.
- **Un servicio por carpeta:** cada servicio Docker vive en `stacks/<servicio>` con su `docker-compose.yml` y sus datos, lo que facilita copias de seguridad y migraciones (ADR-002).
- **Límites del montaje:** un solo equipo y un usuario, sin colaboración en tiempo real, sin alta disponibilidad y con copias manuales.
- **Mejoras futuras:** copia de seguridad programada, proxy inverso con TLS si se publicara el servicio y revisión automática de la documentación con un flujo de GitHub Actions.

## Preguntas que pueden salir
| Pregunta | Respuesta |
|---|---|
| ¿Qué es Docs as Code? | Tratar la documentación como código: Markdown en el repositorio, con control de versiones, revisión y diagramas escritos como texto |
| ¿Por qué Trilium y Obsidian? | Se ponen en marcha rápido y sin base de datos aparte. Trilium se autohospeda con Docker como bitácora y Obsidian edita Markdown que se versiona con Git |
| ¿Por qué no BookStack o Wiki.js? | Son mejores para una wiki de equipo, pero necesitan una base de datos aparte (MySQL o MariaDB, y PostgreSQL) y más configuración |
| ¿Qué es un ADR? | Un registro de decisión de arquitectura: contexto, decisión, alternativas descartadas y consecuencias |
| ¿Cómo se hace la copia de seguridad de Trilium? | Se para el servicio y se copia la carpeta `trilium-data` |
| ¿Qué hace falta para exponer Trilium a Internet? | Un proxy inverso con TLS y una contraseña robusta, porque por defecto sirve por HTTP sin cifrar |
| ¿Para qué sirve `.obsidian/` en el `.gitignore`? | Para no subir la configuración local del editor al repositorio |
| ¿Por qué Trilium no se levanta tras reiniciar el equipo? | Porque Docker Desktop no ha arrancado todavía; hay que iniciarlo antes |

## Fuentes
- [Repositorio de esta práctica: DOCUMENTACION-PI-ASIR](https://github.com/leinadesp/DOCUMENTACION-PI-ASIR)
- [snowballons: docs-as-code-primer](https://github.com/snowballons/docs-as-code-primer)
- [GitHub: internal-documentation-example](https://github.com/github/internal-documentation-example)
- [Diátaxis](https://diataxis.fr)
- [Architecture Decision Records](https://adr.github.io)
- [TriliumNext: Trilium Notes](https://github.com/TriliumNext/Trilium)
- [Obsidian](https://obsidian.md)
- [obsidian-git: plugin Git para Obsidian](https://github.com/Vinzent03/obsidian-git)
- [BookStack](https://www.bookstackapp.com)
- [Wiki.js](https://js.wiki)
- [Atlassian: Confluence](https://www.atlassian.com/software/confluence)
- [Docker: documentación](https://docs.docker.com)
- [Microsoft: instalar WSL](https://learn.microsoft.com/windows/wsl/install)
- [Mermaid](https://mermaid.js.org)
