#!/usr/bin/env python3
# =====================================================================
# build.py  -  Versión 2.5
# Genera la web (varias páginas, tema oscuro, sin dependencias externas
# en el navegador) a partir de los README.md del repositorio:
#
#   _sitio/index.html      portada: presentación, QR, tarjetas, enlaces
#   _sitio/pNN.html        una página por práctica, con menú lateral
#   _sitio/piNN.html       una página por parte del proyecto intermodular (carpeta piNN/)
#   _sitio/guia-SLUG.html  una página por guía anterior (carpeta guias/)
#   _sitio/img/SLUG/       capturas de cada guía (guias/SLUG/img/)
#   _sitio/404.html        página de error
#   _sitio/assets/         style.css, app.js, favicon y code.css
#   _sitio/CNAME           dominio propio (se copia desde web/CNAME)
#
# Los README.md son la única fuente: se edita el README de la práctica y
# la web se regenera sola (lo hace el flujo .github/workflows/pages.yml).
#
# Uso:      python3 web/build.py --repo https://github.com/USUARIO/REPO
#           (desde la raíz del repositorio; hace falta:
#            pip install markdown pygments)
# Opciones: --salida CARPETA   (por defecto _sitio)
# Permisos: chmod 644 (se ejecuta con python3, no hace falta permiso x)
#
# Etiquetas de una práctica: una línea invisible bajo el título del
# README, por ejemplo   <!-- etiquetas: SSH, ufw, Debian -->
#
# Guías anteriores (carpeta guias/): cada guía es guias/SLUG/README.md con
#   # Título
#   <!-- etiquetas: Windows Server, RAID -->
#   <!-- fecha: 2026-05-12 -->
# y sus capturas en guias/SLUG/img/ (en el texto: ![](img/captura.png)).
#   (la fecha puede llevar hora, 2025-11-16 18:26, para ordenar las del mismo día)
# La descripción de la tarjeta sale de la sección «## Objetivo» de la guía.
# Si la carpeta guias/ no existe, la web se genera igual, sin esa sección.
#
# Proyecto intermodular (carpetas pi01, pi02…): cada una es piNN/README.md con
#   # PI-1. Título
#   <!-- etiquetas: Docs as Code, Docker -->
#   <!-- repo: https://github.com/USUARIO/REPO_PROPIO -->   (opcional: su repositorio aparte)
# y una fila en el README principal, dentro de «## Proyecto intermodular»:
#   | PI-1 | [Título](pi01/README.md) | Descripción |
# Si no hay carpetas piNN, la web sale igual, sin esa sección.
#
# Secciones de la portada (se buscan en el README por el principio del título «## …»):
#   S&S&S … (prácticas y su tabla), Material de apoyo, PI … (proyecto intermodular),
#   ISO … (guías anteriores).
#
# Historial de cambios:
#   v2.5 (02-12-2026) Tres bloques: S&S&S (prácticas), PI (proyecto intermodular)
#                     e ISO (guías anteriores). Sin SAD, SRI y ADA en la portada.
#   v2.4 (02-12-2026) Sección «Proyecto intermodular» (carpetas piNN) y
#                     títulos generales «Prácticas de 2º de ASIR».
#   v2.3 (02-12-2026) Sección «Guías anteriores» (carpeta guias/) con
#                     imágenes, tarjetas en la portada y panel lateral.
#   v1.0 (26-11-2026) Una sola página.
#   v2.2 (26-11-2026) Enlace a danielcastilla.es en la barra superior.
#   v2.1 (26-11-2026) Diagramas Mermaid (se dibujan en el navegador) y
#                     carpeta extras/ para material de apoyo.
#   v2.0 (26-11-2026) Varias páginas, tema oscuro, menú lateral, filtro,
#                     botón de copiar y resaltado de código.
# =====================================================================
import argparse, datetime, html, re, shutil, sys
from pathlib import Path
from string import Template

import markdown
from pygments.formatters import HtmlFormatter

sys.path.insert(0, str(Path(__file__).parent))
import qr

RAIZ = Path(__file__).resolve().parent.parent
WEB = RAIZ / "web"
PLANTILLA_REPO = "https://github.com/TU_USUARIO/TU_REPOSITORIO"

ap = argparse.ArgumentParser()
ap.add_argument("--repo", default=PLANTILLA_REPO, help="URL del repositorio de GitHub")
ap.add_argument("--salida", default=str(RAIZ / "_sitio"), help="carpeta de salida")
args = ap.parse_args()
if args.repo == PLANTILLA_REPO:
    print("AVISO: falta --repo con tu URL real; el QR apunta a una dirección de ejemplo.", file=sys.stderr)
REPO = args.repo.rstrip("/")
SALIDA = Path(args.salida)

# --- Markdown -------------------------------------------------------------
md = markdown.Markdown(
    extensions=["tables", "fenced_code", "sane_lists", "toc", "codehilite"],
    extension_configs={
        "codehilite": {"guess_lang": False, "css_class": "codehilite"},
        "toc": {"toc_depth": "2-2", "permalink": False},
    },
)


MERMAID = re.compile(r"```mermaid\n(.*?)```", re.S)


def quitar_comentarios(texto):
    """Quita los comentarios HTML que empiezan una línea (como las etiquetas),
    sin tocar los bloques de código ni el código en línea."""
    partes = re.split(r"(^```.*?^```[^\n]*$)", texto, flags=re.S | re.M)
    for i in range(0, len(partes), 2):
        partes[i] = re.sub(r"(?m)^<!--.*?-->\n?", "", partes[i], flags=re.S)
    return "".join(partes)


def convertir(texto):
    # Los diagramas Mermaid se sacan antes de convertir y se devuelven como
    # <pre class="mermaid">: los dibuja el navegador (assets/mermaid.min.js).
    bloques = []

    def guarda(m):
        bloques.append(m.group(1))
        return f"\n\nMERMAIDBLOQUE{len(bloques) - 1}X\n\n"

    texto = MERMAID.sub(guarda, texto)
    md.reset()
    h = md.convert(texto)
    for i, b in enumerate(bloques):
        h = h.replace(f"<p>MERMAIDBLOQUE{i}X</p>", f'<pre class="mermaid">{html.escape(b)}</pre>')
    # enlaces a carpetas del repositorio -> páginas de la web
    h = re.sub(r'href="p(\d\d)/README\.md"', r'href="p\1.html"', h)
    h = re.sub(r'href="pi(\d\d)/README\.md"', r'href="pi\1.html"', h)
    h = re.sub(r'href="extras/([a-z0-9-]+)/README\.md"', r'href="\1.html"', h)
    h = re.sub(r'href="(?:guias/|\.\./)([a-z0-9-]+)/README\.md"', r'href="guia-\1.html"', h)
    # las tablas van dentro de una caja con desplazamiento horizontal
    h = h.replace("<table>", '<div class="tabla"><table>').replace("</table>", "</table></div>")
    return h


def esc(t):
    return html.escape(t, quote=True)


# --- Lectura de los README --------------------------------------------------
principal = (RAIZ / "README.md").read_text(encoding="utf-8")
titulo_sitio = re.match(r"# (.*)\n", principal).group(1)
principal = re.sub(r"^# .*\n", "", principal, count=1)
trozos = re.split(r"(?m)^## ", principal)
intro_md = trozos[0]
otras = {t.split("\n", 1)[0].strip(): "## " + t for t in trozos[1:]}


def clave(prefijo):
    """Título de la sección del README que empieza por ese texto."""
    return next((k for k in otras if k.startswith(prefijo)), "")


filas = re.findall(r"(?m)^\| (P\d+) \| \[(.+?)\]\((p\d\d)/README\.md\) \| (.+?) \|\s*$", principal)
if not filas:
    sys.exit("No encuentro la tabla de prácticas en README.md")
trata = {carpeta: (cod, nombre, desc) for cod, nombre, carpeta, desc in filas}

practicas = []
for d in sorted(RAIZ.glob("p[0-9][0-9]")):
    texto = (d / "README.md").read_text(encoding="utf-8")
    m = re.match(r"# (P\d+)\. (.*)\n", texto)
    codigo, titulo = (m.group(1), m.group(2)) if m else (d.name.upper(), d.name)
    et = re.search(r"<!--\s*etiquetas:\s*(.*?)\s*-->", texto)
    etiquetas = [t.strip() for t in et.group(1).split(",") if t.strip()] if et else []
    limpio = quitar_comentarios(texto)
    cuerpo = convertir(re.sub(r"^# .*\n", "", limpio, count=1))
    secciones = [(t["id"], t["name"]) for t in md.toc_tokens]
    ob = re.search(r"## Objetivo\n(.+?)(?:\n\n|\n#|\Z)", limpio, flags=re.S)
    objetivo = ob.group(1).strip().replace("\n", " ") if ob else ""
    objetivo = re.sub(r"[`*_]", "", objetivo)
    pendiente = "Pendiente de redactar" in texto or "En curso" in texto
    practicas.append(dict(
        carpeta=d.name, codigo=codigo, titulo=titulo, etiquetas=etiquetas, cuerpo=cuerpo,
        secciones=secciones, objetivo=objetivo, pendiente=pendiente,
        desc=trata.get(d.name, ("", "", ""))[2],
    ))

filas_pi = re.findall(r"(?m)^\| (PI-\d+) \| \[(.+?)\]\((pi\d\d)/README\.md\) \| (.+?) \|\s*$", principal)
trata_pi = {carpeta: desc for cod, nombre, carpeta, desc in filas_pi}

proyecto = []
for d in sorted(RAIZ.glob("pi[0-9][0-9]")):
    if not (d / "README.md").exists():
        continue
    texto = (d / "README.md").read_text(encoding="utf-8")
    m = re.match(r"# (PI-\d+)\. (.*)\n", texto)
    codigo, titulo = (m.group(1), m.group(2)) if m else (d.name.upper(), d.name)
    et = re.search(r"<!--\s*etiquetas:\s*(.*?)\s*-->", texto)
    etiquetas = [t.strip() for t in et.group(1).split(",") if t.strip()] if et else []
    rp = re.search(r"<!--\s*repo:\s*(\S+)\s*-->", texto)
    limpio = quitar_comentarios(texto)
    cuerpo = convertir(re.sub(r"^# .*\n", "", limpio, count=1))
    secciones = [(t["id"], t["name"]) for t in md.toc_tokens]
    ob = re.search(r"## Objetivo\n(.+?)(?:\n\n|\n#|\Z)", limpio, flags=re.S)
    objetivo = re.sub(r"[`*_]", "", ob.group(1).strip().replace("\n", " ")) if ob else ""
    proyecto.append(dict(carpeta=d.name, codigo=codigo, titulo=titulo, etiquetas=etiquetas, cuerpo=cuerpo,
                         secciones=secciones, objetivo=objetivo, repo_propio=rp.group(1) if rp else "",
                         desc=trata_pi.get(d.name, "")))

extras = []
for d in sorted((RAIZ / "extras").glob("*/README.md")) if (RAIZ / "extras").exists() else []:
    texto = d.read_text(encoding="utf-8")
    titulo = re.match(r"# (.*)\n", texto).group(1)
    et = re.search(r"<!--\s*etiquetas:\s*(.*?)\s*-->", texto)
    etiquetas = [t.strip() for t in et.group(1).split(",") if t.strip()] if et else []
    limpio = quitar_comentarios(texto)
    cuerpo = convertir(re.sub(r"^# .*\n", "", limpio, count=1))
    secciones = [(t["id"], t["name"]) for t in md.toc_tokens]
    ob = re.search(r"\n(?!#)(.+?)\n\n", limpio)
    extras.append(dict(carpeta=d.parent.name, titulo=titulo, etiquetas=etiquetas, cuerpo=cuerpo,
                       secciones=secciones, objetivo=re.sub(r"[`*_]", "", ob.group(1)) if ob else ""))



def acortar(texto, limite=170):
    """Recorta en una palabra entera y añade «…» si hace falta."""
    if len(texto) <= limite:
        return texto
    return texto[:limite].rsplit(" ", 1)[0].rstrip(",;:.") + "…"


def primer_parrafo(texto, limite=170):
    """Primer párrafo de texto corrido (sin imágenes, listas, tablas ni código)."""
    for bloque in re.split(r"\n\s*\n", texto):
        b = bloque.strip()
        if not b or b[0] in "#!|>-*`<+" or re.match(r"\d+[.)] ", b):
            continue
        b = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", b)
        b = re.sub(r"\s+", " ", re.sub(r"[`*_]", "", b)).strip()
        return acortar(b, limite)
    return ""


def fecha_larga(iso):
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})", iso)
    return f"{m.group(3)}-{m.group(2)}-{m.group(1)}" if m else ""


guias = []
GUIAS = RAIZ / "guias"
for d in sorted(GUIAS.glob("*/README.md")) if GUIAS.exists() else []:
    texto = d.read_text(encoding="utf-8")
    slug = d.parent.name
    m = re.match(r"# (.*)\n", texto)
    titulo = m.group(1).strip() if m else slug
    et = re.search(r"<!--\s*etiquetas:\s*(.*?)\s*-->", texto)
    etiquetas = [t.strip() for t in et.group(1).split(",") if t.strip()] if et else []
    fe = re.search(r"<!--\s*fecha:\s*(\d{4}-\d{2}-\d{2}(?: \d{2}:\d{2})?)\s*-->", texto)
    limpio = quitar_comentarios(texto)
    cuerpo = convertir(re.sub(r"^# .*\n", "", limpio, count=1))
    secciones = [(t["id"], t["name"]) for t in md.toc_tokens]
    # las capturas viven en _sitio/img/SLUG/ y se cargan al llegar a ellas
    cuerpo = cuerpo.replace('src="img/', f'src="img/{slug}/').replace("<img ", '<img loading="lazy" ')
    ob = re.search(r"## Objetivo\n(.+?)(?:\n\n|\n#|\Z)", limpio, flags=re.S)
    desc = re.sub(r"[`*_]", "", re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", ob.group(1))).replace("\n", " ").strip() if ob else primer_parrafo(limpio)
    guias.append(dict(carpeta=slug, titulo=titulo, etiquetas=etiquetas, cuerpo=cuerpo, secciones=secciones,
                      fecha=fe.group(1) if fe else "", desc=acortar(desc)))
guias.sort(key=lambda g: (g["fecha"], g["carpeta"]), reverse=True)   # de más nueva a más antigua

fecha = datetime.date.today().strftime("%d-%m-%Y")

# --- Plantillas -------------------------------------------------------------
BASE = Template("""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>$titulo</title>
<meta name="description" content="$descripcion">
<meta name="theme-color" content="#0d1117">
<meta property="og:title" content="$titulo">
<meta property="og:description" content="$descripcion">
<meta property="og:type" content="website">
<link rel="icon" type="image/svg+xml" href="assets/favicon.svg">
<link rel="stylesheet" href="assets/style.css">
<link rel="stylesheet" href="assets/code.css">
</head>
<body>
<script>try{if(localStorage.getItem("panel")==="1"&&window.matchMedia("(min-width:861px)").matches&&!/(\\/|index\\.html)$/.test(location.pathname))document.body.classList.add("menu-abierto")}catch(e){}</script>
<header class="barra">
  <button class="menu" type="button" aria-expanded="false" aria-label="Mostrar u ocultar el panel de prácticas"><span class="icono">&#9776;</span><span class="txt">Prácticas</span></button>
  <a class="marca" href="index.html">ASIR<span>/</span>prácticas</a>
  <span class="espacio"></span>
  <a class="enlace" href="index.html">Inicio</a>
  <a class="enlace" href="$repo">GitHub</a>
  <a class="enlace" href="https://danielcastilla.es">danielcastilla.es</a>
</header>
$cuerpo
<footer class="pie">Prácticas de 2º de ASIR &middot; S&amp;S&amp;S, PI e ISO &middot; generado el $fecha</footer>
<div class="velo" hidden></div>
$scripts<script src="assets/app.js"></script>
</body>
</html>
""")


SCRIPT_MERMAID = (
    '<script src="assets/mermaid.min.js"></script>'
    '<script>mermaid.initialize({startOnLoad:true,theme:"base",securityLevel:"loose",'
    'themeVariables:{darkMode:true,background:"#010409",primaryColor:"#1f3a5f",primaryTextColor:"#e6edf3",'
    'primaryBorderColor:"#58a6ff",lineColor:"#8b949e",secondaryColor:"#161b22",tertiaryColor:"#161b22",'
    'clusterBkg:"#0d1117",clusterBorder:"#30363d",edgeLabelBackground:"#0d1117",noteBkgColor:"#1c232d",'
    'noteTextColor:"#e6edf3",actorBkg:"#1f3a5f",actorBorder:"#58a6ff",actorTextColor:"#e6edf3",'
    'signalColor:"#8b949e",signalTextColor:"#e6edf3",labelBoxBkgColor:"#161b22",labelTextColor:"#e6edf3",'
    'fontFamily:"system-ui,Segoe UI,Roboto,sans-serif"}});</script>')


def scripts_de(cuerpo):
    return SCRIPT_MERMAID if 'class="mermaid"' in cuerpo else ""


def apoyo_lateral(actual):
    if not extras:
        return ""
    li = []
    for e in extras:
        cls = ' class="actual"' if e["carpeta"] == actual else ""
        sub = ""
        if e["carpeta"] == actual and e["secciones"]:
            sub = '<ul class="sub">' + "".join(f'<li><a href="#{i}">{esc(n)}</a></li>' for i, n in e["secciones"]) + "</ul>"
        li.append(f'<li{cls}><a href="{e["carpeta"]}.html"><span class="n">+</span><span>{esc(e["titulo"])}</span></a>{sub}</li>')
    return "<h4>Material de apoyo</h4><ul>" + "".join(li) + "</ul>"


def proyecto_lateral(actual):
    if not proyecto:
        return ""
    li = []
    for p in proyecto:
        cls = ' class="actual"' if p["carpeta"] == actual else ""
        sub = ""
        if p["carpeta"] == actual and p["secciones"]:
            sub = '<ul class="sub">' + "".join(f'<li><a href="#{i}">{esc(n)}</a></li>' for i, n in p["secciones"]) + "</ul>"
        li.append(f'<li{cls}><a href="{p["carpeta"]}.html"><span class="n">{p["codigo"]}</span>'
                  f'<span>{esc(p["titulo"])}</span></a>{sub}</li>')
    return "<h4>PI · Proyecto intermodular</h4><ul>" + "".join(li) + "</ul>"


def guias_lateral(actual):
    if not guias:
        return ""
    li = []
    for g in guias:
        cls = ' class="actual"' if g["carpeta"] == actual else ""
        sub = ""
        if g["carpeta"] == actual and g["secciones"]:
            sub = '<ul class="sub">' + "".join(f'<li><a href="#{i}">{esc(n)}</a></li>' for i, n in g["secciones"]) + "</ul>"
        li.append(f'<li{cls}><a href="guia-{g["carpeta"]}.html"><span class="n">G</span><span>{esc(g["titulo"])}</span></a>{sub}</li>')
    return "<h4>ISO · Guías anteriores</h4><ul>" + "".join(li) + "</ul>"


def lateral(actual):
    li = []
    for p in practicas:
        cls = ' class="actual"' if p["carpeta"] == actual else ""
        sub = ""
        if p["carpeta"] == actual and p["secciones"]:
            sub = '<ul class="sub">' + "".join(
                f'<li><a href="#{i}">{esc(n)}</a></li>' for i, n in p["secciones"]) + "</ul>"
        li.append(f'<li{cls}><a href="{p["carpeta"]}.html"><span class="n">{p["codigo"]}</span>'
                  f'<span>{esc(p["titulo"])}</span></a>{sub}</li>')
    return ('<nav class="lateral" aria-label="Prácticas"><h4>S&amp;S&amp;S · Prácticas</h4><ul>' + "".join(li) +
            '</ul>' + apoyo_lateral(actual) + proyecto_lateral(actual) + guias_lateral(actual) + '<h4>Enlaces</h4><ul><li><a href="index.html#enlaces">Enlaces importantes</a></li>'
            '<li><a href="index.html#numeracion">Sobre la numeración</a></li>'
            f'<li><a href="{REPO}">Repositorio</a></li></ul></nav>')


def pagina_practica(i, p):
    etq = "".join(f'<span class="etiqueta">{esc(t)}</span>' for t in p["etiquetas"])
    aviso = ('<div class="pendiente-aviso">Esta práctica está en curso. El resumen se añadirá cuando '
             'esté cerrada.</div>') if p["pendiente"] else ""
    ant = practicas[i - 1] if i > 0 else None
    sig = practicas[i + 1] if i < len(practicas) - 1 else None
    pasar = '<div class="pasar">'
    pasar += (f'<a href="{ant["carpeta"]}.html"><small>&larr; Anterior</small>{ant["codigo"]}. {esc(ant["titulo"])}</a>'
              if ant else "<span></span>")
    pasar += (f'<a class="sig" href="{sig["carpeta"]}.html"><small>Siguiente &rarr;</small>{sig["codigo"]}. {esc(sig["titulo"])}</a>'
              if sig else "")
    pasar += "</div>"
    cuerpo = (
        f'<div class="contenedor">{lateral(p["carpeta"])}<main class="contenido">'
        f'<div class="migas"><a href="index.html">Inicio</a> / {p["codigo"]}</div>'
        f'<div class="cabecera-practica"><span class="cod">{p["codigo"]}</span><h1>{esc(p["titulo"])}</h1>'
        f'<div class="etiquetas">{etq}</div></div>{aviso}{p["cuerpo"]}'
        f'<p class="enrepo">Fuente: <a href="{REPO}/tree/main/{p["carpeta"]}">carpeta {p["carpeta"]} en GitHub</a></p>'
        f'{pasar}</main></div>')
    desc = (p["objetivo"] or p["desc"])[:200]
    return BASE.safe_substitute(
        titulo=esc(f'{p["codigo"]}. {p["titulo"]} · Prácticas de 2º de ASIR'),
        descripcion=esc(desc), repo=REPO, cuerpo=cuerpo, fecha=fecha, scripts=scripts_de(cuerpo))


def pagina_proyecto(i, p):
    etq = "".join(f'<span class="etiqueta">{esc(t)}</span>' for t in p["etiquetas"])
    ant = proyecto[i - 1] if i > 0 else None
    sig = proyecto[i + 1] if i < len(proyecto) - 1 else None
    pasar = '<div class="pasar">'
    pasar += (f'<a href="{ant["carpeta"]}.html"><small>&larr; Anterior</small>{ant["codigo"]}. {esc(ant["titulo"])}</a>'
              if ant else "<span></span>")
    pasar += (f'<a class="sig" href="{sig["carpeta"]}.html"><small>Siguiente &rarr;</small>{sig["codigo"]}. {esc(sig["titulo"])}</a>'
              if sig else "")
    pasar += "</div>"
    propio = (f' Su documentación completa está en <a href="{p["repo_propio"]}">su propio repositorio</a>.'
              if p["repo_propio"] else "")
    cuerpo = (
        f'<div class="contenedor">{lateral(p["carpeta"])}<main class="contenido">'
        f'<div class="migas"><a href="index.html">Inicio</a> / <a href="index.html#proyecto">PI</a> / {p["codigo"]}</div>'
        f'<div class="cabecera-practica"><span class="cod">{p["codigo"]}</span><h1>{esc(p["titulo"])}</h1>'
        f'<div class="etiquetas">{etq}</div></div>{p["cuerpo"]}'
        f'<p class="enrepo">Resumen en <a href="{REPO}/tree/main/{p["carpeta"]}">la carpeta {p["carpeta"]} de GitHub</a>.{propio}</p>'
        f'{pasar}</main></div>')
    return BASE.safe_substitute(
        titulo=esc(f'{p["codigo"]}. {p["titulo"]} · Prácticas de 2º de ASIR'),
        descripcion=esc((p["objetivo"] or p["desc"])[:200]), repo=REPO, cuerpo=cuerpo, fecha=fecha,
        scripts=scripts_de(cuerpo))


def pagina_extra(e):
    etq = "".join(f'<span class="etiqueta">{esc(t)}</span>' for t in e["etiquetas"])
    cuerpo = (
        f'<div class="contenedor">{lateral(e["carpeta"])}<main class="contenido">'
        f'<div class="migas"><a href="index.html">Inicio</a> / Material de apoyo</div>'
        f'<div class="cabecera-practica"><h1>{esc(e["titulo"])}</h1><div class="etiquetas">{etq}</div></div>{e["cuerpo"]}'
        f'<p class="enrepo">Fuente: <a href="{REPO}/tree/main/extras/{e["carpeta"]}">carpeta extras/{e["carpeta"]} en GitHub</a></p>'
        f'</main></div>')
    return BASE.safe_substitute(
        titulo=esc(f'{e["titulo"]} · Prácticas de 2º de ASIR'), descripcion=esc(e["objetivo"][:200]),
        repo=REPO, cuerpo=cuerpo, fecha=fecha, scripts=scripts_de(cuerpo))


def pagina_guia(i, g):
    etq = "".join(f'<span class="etiqueta">{esc(t)}</span>' for t in g["etiquetas"])
    nueva = guias[i - 1] if i > 0 else None
    vieja = guias[i + 1] if i < len(guias) - 1 else None
    pasar = '<div class="pasar">'
    pasar += (f'<a href="guia-{nueva["carpeta"]}.html"><small>&larr; Más reciente</small>{esc(nueva["titulo"])}</a>'
              if nueva else "<span></span>")
    pasar += (f'<a class="sig" href="guia-{vieja["carpeta"]}.html"><small>Más antigua &rarr;</small>{esc(vieja["titulo"])}</a>'
              if vieja else "")
    pasar += "</div>"
    cod = f'<span class="cod">{fecha_larga(g["fecha"])}</span>' if g["fecha"] else ""
    cuerpo = (
        f'<div class="contenedor">{lateral(g["carpeta"])}<main class="contenido">'
        f'<div class="migas"><a href="index.html">Inicio</a> / <a href="index.html#guias">ISO</a></div>'
        f'<div class="cabecera-practica">{cod}<h1>{esc(g["titulo"])}</h1>'
        f'<div class="etiquetas">{etq}</div></div>{g["cuerpo"]}'
        f'<p class="enrepo">Fuente: <a href="{REPO}/tree/main/guias/{g["carpeta"]}">carpeta guias/{g["carpeta"]} en GitHub</a></p>'
        f'{pasar}</main></div>')
    return BASE.safe_substitute(
        titulo=esc(f'{g["titulo"]} · Guías de ASIR'), descripcion=esc(g["desc"]),
        repo=REPO, cuerpo=cuerpo, fecha=fecha, scripts=scripts_de(cuerpo))


def cabecera_sss():
    texto = re.sub(r"(?ms)^\|.*?(?=\n\n|\Z)", "", otras.get(clave("S&S&S"), ""))   # la tabla no sale: van las tarjetas
    h = convertir(texto) or "<h2>S&S&S · Prácticas</h2>"
    h = re.sub(r'<h2 id="[^"]*"', '<h2 id="practicas"', h, count=1)
    return h if 'id="practicas"' in h else h.replace("<h2", '<h2 id="practicas"', 1)


def tarjetas_proyecto():
    out = []
    for p in proyecto:
        etq = "".join(f'<span class="etiqueta">{esc(t)}</span>' for t in p["etiquetas"])
        out.append(
            f'<a class="tarjeta" href="{p["carpeta"]}.html"><span class="cod">{p["codigo"]}</span>'
            f'<h3>{esc(p["titulo"])}</h3><p>{esc(re.sub(r"[_*`]", "", p["desc"] or p["objetivo"]))}</p>'
            f'<div class="etiquetas">{etq}</div></a>')
    return "".join(out)


def seccion_proyecto():
    if not proyecto:
        return ""
    texto = otras.get(clave("PI"), "")
    texto = re.sub(r"(?ms)^\|.*?(?=\n\n|\Z)", "", texto)     # la tabla del README no sale: van las tarjetas
    intro = convertir(texto) or "<h2>PI · Proyecto intermodular</h2>"
    intro = re.sub(r'<h2 id="[^"]*"', '<h2 id="proyecto"', intro, count=1)
    if 'id="proyecto"' not in intro:
        intro = intro.replace("<h2", '<h2 id="proyecto"', 1)
    return f'{intro}<div class="rejilla">{tarjetas_proyecto()}</div>'


def tarjetas_guias():
    out = []
    for g in guias:
        etq = "".join(f'<span class="etiqueta">{esc(t)}</span>' for t in g["etiquetas"])
        out.append(
            f'<a class="tarjeta" href="guia-{g["carpeta"]}.html"><span class="cod">{fecha_larga(g["fecha"])}</span>'
            f'<h3>{esc(g["titulo"])}</h3><p>{esc(g["desc"])}</p><div class="etiquetas">{etq}</div></a>')
    return "".join(out)


def seccion_guias():
    if not guias:
        return ""
    intro = convertir(otras.get(clave("ISO"), ""))
    if intro:
        intro = re.sub(r'<h2 id="[^"]*"', '<h2 id="guias"', intro, count=1)
    else:
        intro = '<h2 id="guias">ISO · Guías anteriores</h2>'
    return f'{intro}<div class="rejilla">{tarjetas_guias()}</div>'


def tarjetas():
    out = []
    for p in practicas:
        etq = "".join(f'<span class="etiqueta">{esc(t)}</span>' for t in p["etiquetas"])
        pend = " pendiente" if p["pendiente"] else ""
        out.append(
            f'<a class="tarjeta{pend}" href="{p["carpeta"]}.html"><span class="cod">{p["codigo"]}</span>'
            f'<h3>{esc(p["titulo"])}</h3><p>{esc(re.sub(r"[_*`]", "", p["desc"]))}</p>'
            f'<div class="etiquetas">{etq}</div></a>')
    return "".join(out)


def portada():
    svg = qr.svg(REPO, modulo=6, borde=2)
    h1 = esc(titulo_sitio).replace("ASIR", "<em>ASIR</em>", 1)
    apoyo = convertir(otras.get("Material de apoyo", ""))
    apoyo = apoyo.replace("<h2", '<h2 id="apoyo"', 1)
    enlaces = convertir(otras.get("Enlaces importantes", ""))
    numeracion = convertir(otras.get("Sobre la numeración", ""))
    enlaces = enlaces.replace("<h2", '<h2 id="enlaces"', 1) if 'id="enlaces"' not in enlaces else enlaces
    numeracion = numeracion.replace("<h2", '<h2 id="numeracion"', 1)
    primera = practicas[0]["carpeta"] if practicas else "index"
    # En la portada el panel también existe, como cajón que se abre con el botón
    menu_movil = lateral("").replace('class="lateral"', 'class="lateral flotante"', 1)
    cuerpo = (
        f'{menu_movil}'
        f'<section class="hero"><div class="hero-int"><div class="texto"><h1>{h1}</h1>'
        f'{convertir(intro_md)}'
        f'<div class="botones"><a class="boton" href="{primera}.html">Empezar por la P1</a>'
        f'<a class="boton sec" href="{REPO}">Ver el repositorio en GitHub</a></div></div>'
        f'<div class="qr"><div class="caja">{svg}</div><div class="pie">Escanea para ir al repositorio</div></div>'
        f'</div></section>'
        f'<main class="ancho">{cabecera_sss()}'
        f'<div class="filtro-caja"><input id="filtro" type="search" placeholder="Filtrar: ssh, docker, mariadb…" aria-label="Filtrar prácticas"></div>'
        f'<div class="rejilla">{tarjetas()}</div><p class="vacio">Ninguna práctica coincide con el filtro.</p>'
        f'{apoyo}{seccion_proyecto()}{seccion_guias()}{enlaces}{numeracion}</main>')
    return BASE.safe_substitute(
        titulo=esc("Prácticas de 2º de ASIR"),
        descripcion=esc("Resumen de las prácticas de 2º de ASIR: Servicios en Red, Seguridad y Sistemas gestores de bases de datos (S&S&S), proyecto intermodular (PI) e Implantación de Sistemas Operativos (ISO)."),
        repo=REPO, cuerpo=cuerpo, fecha=fecha, scripts=scripts_de(cuerpo))


def pagina_404():
    cuerpo = ('<main class="ancho" style="padding-top:70px"><h1>No encuentro esa página</h1>'
              '<p>Puede que la dirección esté mal escrita.</p>'
              '<div class="botones"><a class="boton" href="index.html">Volver al inicio</a></div></main>')
    return BASE.safe_substitute(titulo="Página no encontrada", descripcion="Página no encontrada",
                                repo=REPO, cuerpo=cuerpo, fecha=fecha, scripts="")


# --- Escritura --------------------------------------------------------------
if SALIDA.exists():
    shutil.rmtree(SALIDA)
(SALIDA / "assets").mkdir(parents=True)
for f in (WEB / "assets").iterdir():
    shutil.copy(f, SALIDA / "assets" / f.name)
try:
    css_codigo = HtmlFormatter(style="github-dark").get_style_defs(".codehilite")
except Exception:
    css_codigo = HtmlFormatter(style="monokai").get_style_defs(".codehilite")
(SALIDA / "assets" / "code.css").write_text(css_codigo, encoding="utf-8")

(SALIDA / "index.html").write_text(portada(), encoding="utf-8")
for i, p in enumerate(practicas):
    (SALIDA / f'{p["carpeta"]}.html').write_text(pagina_practica(i, p), encoding="utf-8")
for i, p in enumerate(proyecto):
    (SALIDA / f'{p["carpeta"]}.html').write_text(pagina_proyecto(i, p), encoding="utf-8")
for e in extras:
    (SALIDA / f'{e["carpeta"]}.html').write_text(pagina_extra(e), encoding="utf-8")
for i, g in enumerate(guias):
    (SALIDA / f'guia-{g["carpeta"]}.html').write_text(pagina_guia(i, g), encoding="utf-8")
    imagenes = GUIAS / g["carpeta"] / "img"
    if imagenes.is_dir():
        shutil.copytree(imagenes, SALIDA / "img" / g["carpeta"])
(SALIDA / "404.html").write_text(pagina_404(), encoding="utf-8")
if (WEB / "CNAME").exists():
    shutil.copy(WEB / "CNAME", SALIDA / "CNAME")

# Compatibilidad con la v1.0 del flujo de GitHub, que copia web/index.html
# a la carpeta publicada: dejamos aquí una copia de la portada.
shutil.copy(SALIDA / "index.html", WEB / "index.html")

print(f"Generadas {len(practicas) + len(proyecto) + len(extras) + len(guias) + 2} páginas en {SALIDA}")
