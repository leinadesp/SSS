#!/usr/bin/env python3
# =====================================================================
# build.py  -  Versión 1.0
# Genera web/index.html (una sola página, sin dependencias externas) a
# partir de los README.md del repositorio, con un código QR que apunta
# al repositorio de GitHub.
#
# Uso:      python3 web/build.py --repo https://github.com/USUARIO/REPOSITORIO
#           (desde la raíz del repositorio; hace falta: pip install markdown)
# Salida:   web/index.html (se sube tal cual a trixieando.com)
# Permisos: chmod 644 (se ejecuta con python3, no hace falta permiso x)
#
# Historial de cambios:
#   v1.0 (26-11-2026) Primera versión.
# =====================================================================
import argparse, html, re, sys
from pathlib import Path
import markdown
sys.path.insert(0, str(Path(__file__).parent))
import qr

RAIZ = Path(__file__).resolve().parent.parent
PLANTILLA_REPO = "https://github.com/TU_USUARIO/asir-practicas"

ap = argparse.ArgumentParser()
ap.add_argument("--repo", default=PLANTILLA_REPO, help="URL del repositorio de GitHub")
args = ap.parse_args()
if args.repo == PLANTILLA_REPO:
    print("AVISO: falta --repo con tu URL real; el QR apunta a una dirección de ejemplo.", file=sys.stderr)

md = markdown.Markdown(extensions=["tables", "fenced_code", "sane_lists"])

def convertir(texto):
    md.reset()
    h = md.convert(texto)
    # los enlaces a carpetas del repositorio pasan a ser anclas de la página
    h = re.sub(r'href="p(\d\d)/README\.md"', r'href="#p\1"', h)
    return h

# --- Inicio: el README principal sin el título ----------------------------
principal = (RAIZ / "README.md").read_text(encoding="utf-8")
principal = re.sub(r"^# .*\n", "", principal, count=1)
principal = principal.split("## Prácticas")
intro = convertir(principal[0])
resto = convertir("## Prácticas" + principal[1])

# --- Prácticas -------------------------------------------------------------
secciones, chips = [], []
for d in sorted(RAIZ.glob("p[0-9][0-9]")):
    n = d.name
    texto = (d / "README.md").read_text(encoding="utf-8")
    m = re.match(r"# (P\d+)\. (.*)\n", texto)
    codigo, titulo = (m.group(1), m.group(2)) if m else (n.upper(), n)
    cuerpo = convertir(re.sub(r"^# .*\n", "", texto, count=1))
    pendiente = "Pendiente de redactar" in texto or "En curso" in texto
    chips.append(f'<a href="#{n}">{codigo}</a>')
    secciones.append(
        f'<section id="{n}" class="practica{" pendiente" if pendiente else ""}">'
        f'<h2><span class="codigo">{codigo}</span>{html.escape(titulo)}</h2>{cuerpo}'
        f'<p class="carpeta"><a href="{args.repo}/tree/main/{n}">Ver la carpeta en GitHub</a> · <a href="#inicio">Volver al inicio</a></p>'
        f'</section>')

svg = qr.svg(args.repo, modulo=6, borde=2)

pagina = f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Prácticas de 2º de ASIR</title>
<meta name="description" content="Resumen de las prácticas de SAD, SRI y ADA de 2º de ASIR.">
<style>
:root {{ --tinta:#1b2733; --suave:#5b6b7b; --linea:#dde3ea; --fondo:#f6f8fa; --acento:#1f4e8c; --codigo:#0f1b2a; }}
* {{ box-sizing:border-box; }}
html {{ scroll-behavior:smooth; scroll-padding-top:64px; }}
body {{ margin:0; font:16px/1.6 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif; color:var(--tinta); background:#fff; }}
nav {{ position:sticky; top:0; z-index:5; background:#fff; border-bottom:1px solid var(--linea); padding:10px 16px; display:flex; gap:6px; flex-wrap:wrap; align-items:center; }}
nav strong {{ margin-right:8px; }}
nav a {{ text-decoration:none; color:var(--acento); padding:2px 8px; border-radius:6px; font-size:14px; }}
nav a:hover {{ background:var(--fondo); }}
header {{ background:var(--fondo); border-bottom:1px solid var(--linea); }}
.hero {{ max-width:960px; margin:0 auto; padding:40px 20px; display:flex; gap:32px; align-items:center; flex-wrap:wrap; }}
.hero .texto {{ flex:1 1 380px; }}
.hero h1 {{ margin:0 0 8px; font-size:34px; line-height:1.2; }}
.qr {{ flex:0 0 auto; text-align:center; font-size:14px; color:var(--suave); }}
.qr svg {{ width:176px; height:176px; display:block; margin:0 auto 8px; border:1px solid var(--linea); border-radius:8px; }}
.boton {{ display:inline-block; margin-top:8px; padding:9px 16px; background:var(--acento); color:#fff; border-radius:8px; text-decoration:none; font-weight:600; }}
main {{ max-width:960px; margin:0 auto; padding:8px 20px 60px; }}
h2 {{ font-size:26px; margin:40px 0 12px; }}
h3 {{ margin:24px 0 6px; font-size:18px; }}
a {{ color:var(--acento); }}
table {{ border-collapse:collapse; width:100%; margin:14px 0; font-size:15px; display:block; overflow-x:auto; }}
th, td {{ border:1px solid var(--linea); padding:8px 10px; text-align:left; vertical-align:top; }}
th {{ background:var(--fondo); }}
pre {{ background:var(--codigo); color:#e6edf3; padding:14px 16px; border-radius:8px; overflow-x:auto; font-size:14px; line-height:1.5; }}
code {{ font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace; font-size:.92em; }}
:not(pre) > code {{ background:var(--fondo); border:1px solid var(--linea); padding:1px 5px; border-radius:5px; }}
blockquote {{ margin:14px 0; padding:8px 16px; border-left:4px solid var(--acento); background:var(--fondo); color:var(--suave); }}
blockquote p {{ margin:4px 0; }}
.codigo {{ display:inline-block; background:var(--acento); color:#fff; border-radius:8px; padding:0 10px; margin-right:10px; font-size:20px; }}
.practica {{ border-top:1px solid var(--linea); }}
.practica.pendiente > :not(h2):not(.carpeta) {{ color:var(--suave); }}
.carpeta {{ font-size:14px; color:var(--suave); }}
footer {{ border-top:1px solid var(--linea); padding:20px; text-align:center; font-size:14px; color:var(--suave); }}
@media print {{ nav {{ display:none; }} }}
</style>
</head>
<body id="inicio">
<nav><strong>ASIR</strong>{"".join(chips)}</nav>
<header>
  <div class="hero">
    <div class="texto">
      <h1>Prácticas de 2º de ASIR</h1>
      {intro}
      <a class="boton" href="{args.repo}">Ver el repositorio en GitHub</a>
    </div>
    <div class="qr">{svg}Escanea para ir al repositorio</div>
  </div>
</header>
<main>
{resto}
{"".join(secciones)}
</main>
<footer>Resumen de prácticas de SAD, SRI y ADA · 2º de ASIR</footer>
</body>
</html>
"""
(RAIZ / "web" / "index.html").write_text(pagina, encoding="utf-8")
print("Generado web/index.html")
