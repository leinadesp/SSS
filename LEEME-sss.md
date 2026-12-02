# Cambios para el repositorio SSS (trixieando)

Añaden la sección **Guías anteriores**: las 11 entradas del antiguo blog de danielcastilla.es, reescritas con el formato de las prácticas (objetivo, cómo funciona con diagrama, qué hice, comandos, problemas, comprobación, resultado, lo aprendido y preguntas), **sin capturas**. Salen en la portada, en el panel lateral y con su propia dirección (`guia-NOMBRE.html`).

## Qué contiene
| Archivo | Qué cambia |
|---|---|
| `guias/` | Nuevo. Una carpeta por guía con su `README.md` (el nombre de la carpeta es el mismo que tenía la entrada en el blog, para las redirecciones) y un `README.md` índice |
| `web/build.py` | v2.3: lee `guias/`, genera una página por guía y las muestra en la portada y en el panel lateral. Si no existe `guias/`, la web sale igual que antes |
| `web/assets/style.css` | Un par de reglas de estilo (imágenes y pies de imagen) |
| `README.md` | Añade el apartado «Guías anteriores», cuyo texto sale en la portada |

## Pasos (desde la raíz del repo, con los archivos copiados encima)
1. Copia el contenido de este zip sobre el repositorio.
2. Prueba en local (opcional):
   ```
   pip install markdown pygments
   python3 web/build.py --repo https://github.com/leinadesp/SSS
   ```
   y abre `_sitio/index.html`. (`build.py` deja una copia de la portada en `web/index.html`, como ya hacía.)
3. `git add guias web README.md`, commit y push. El flujo de Actions publica la web.

## Formato de una guía
`guias/NOMBRE/README.md`, con el título en la primera línea y, debajo, dos comentarios invisibles:

```
# Título de la guía
<!-- etiquetas: Docker, nginx -->
<!-- fecha: 2025-11-16 18:26 -->
```

La hora de la fecha es opcional y sirve para ordenar las guías del mismo día. La descripción de la tarjeta sale de la sección `## Objetivo`. Para una guía nueva, crea su carpeta y su `README.md`: no hay que tocar nada más.

## Qué no se migró
- «Bienvenidos al Blog» (entrada de presentación).
- Dos borradores sin título ni enlace.
- Las capturas de las entradas.
