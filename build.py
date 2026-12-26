"""Genera el sitio estático desde src/. No necesita dependencias.

python build.py             compila a dist/ solo las secciones con "publicar": true
python build.py --borrador  compila a dist-borrador/ todas, con la guía de las vacías
"""
import hashlib
import json
import shutil
import sys
from html import escape as e
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
SRC = RAIZ / "src"


def leer(ruta):
    texto = ruta.read_text(encoding="utf-8")
    if "\u2014" in texto:
        sys.exit(f"{ruta.name}: tiene guion largo, usa coma.")
    try:
        return json.loads(texto)
    except json.JSONDecodeError as err:
        sys.exit(f"{ruta.name}: JSON inválido, {err}")


def enlace(texto, url):
    if not url.startswith(("https://", "mailto:", "tel:")):
        sys.exit(f"Enlace no admitido: {url}")
    rel = ' rel="noopener"' if url.startswith("https://") else ""
    return f'<a href="{e(url)}"{rel}>{e(texto)}</a>'


def vacia(s):
    return not s.get("parrafos") and not s.get("items")


def seccion(s):
    partes = [f"<p>{e(p)}</p>" for p in s.get("parrafos", [])]
    items = []
    for it in s.get("items", []):
        titulo = enlace(it["titulo"], it["url"]) if it.get("url") else e(it["titulo"])
        dato = f'<p class="dato">{e(it["dato"])}</p>' if it.get("dato") else ""
        detalle = f'<p>{e(it["detalle"])}</p>' if it.get("detalle") else ""
        items.append(f"<li><h3>{titulo}</h3>{dato}{detalle}</li>")
    if items:
        partes.append(f'<ul class="items">{"".join(items)}</ul>')
    if vacia(s):
        partes.append(f'<p class="guia">Pendiente. {e(s["guia"])}</p>')
    return (f'<section class="ancho seccion" id="{e(s["id"])}">'
            f'<h2>{e(s["titulo"])}</h2><div>{"".join(partes)}</div></section>')


def documento(sitio, titulo, cuerpo, version, indexable, extra=""):
    robots = "" if indexable else '<meta name="robots" content="noindex, nofollow">\n'
    return f"""<!DOCTYPE html>
<html lang="{e(sitio['idioma'])}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(titulo)}</title>
{robots}<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="/site.css?v={version}">
{extra}</head>
<body>
<a class="saltar" href="#contenido">Ir al contenido</a>
{cuerpo}
</body>
</html>
"""


def main():
    borrador = "--borrador" in sys.argv[1:]
    salida = RAIZ / ("dist-borrador" if borrador else "dist")
    sitio = leer(SRC / "content/site.json")
    indexable = sitio["indexable"] is True and not borrador
    secciones = [leer(p) for p in sorted((SRC / "content/secciones").glob("*.json"))]
    if not borrador:
        secciones = [s for s in secciones if s["publicar"]]
        for s in secciones:
            if vacia(s):
                sys.exit(f'La sección "{s["titulo"]}" está marcada para publicar y no tiene contenido.')
        if indexable and (not secciones or sitio["aviso"]):
            sys.exit("Para indexar el sitio publica al menos una sección y borra el aviso.")

    shutil.rmtree(salida, ignore_errors=True)
    salida.mkdir()
    for archivo in (SRC / "assets").iterdir():
        shutil.copy(archivo, salida)
    foto = sitio["foto"]
    for sufijo in ("480.webp", "960.webp", "960.jpg"):
        shutil.copy(SRC / f"fotos/{foto}-{sufijo}", salida)
    version = hashlib.sha256((SRC / "assets/site.css").read_bytes()).hexdigest()[:8]

    url = sitio["url"]
    persona = {
        "@context": "https://schema.org", "@type": "Person",
        "name": sitio["nombre"], "url": f"{url}/", "image": f"{url}/{foto}-960.jpg",
        "jobTitle": sitio["titular"], "description": sitio["descripcion"],
    }
    perfiles = [x["url"] for x in sitio["enlaces"] if x["url"].startswith("https://")]
    if perfiles:
        persona["sameAs"] = perfiles
    datos = json.dumps(persona, ensure_ascii=False).replace("<", "\\u003c")
    titulo = f'{sitio["nombre"]}, {sitio["titular"][:1].lower()}{sitio["titular"][1:]}'
    extra = f"""<meta name="description" content="{e(sitio['descripcion'])}">
<link rel="canonical" href="{url}/">
<meta property="og:type" content="profile">
<meta property="og:title" content="{e(titulo)}">
<meta property="og:description" content="{e(sitio['descripcion'])}">
<meta property="og:url" content="{url}/">
<meta property="og:image" content="{url}/{foto}-960.jpg">
<script type="application/ld+json">{datos}</script>
"""
    menu = ""
    if secciones:
        puntos = "".join(f'<li><a href="#{e(s["id"])}">{e(s["titulo"])}</a></li>' for s in secciones)
        menu = f'<nav class="menu" aria-label="Secciones"><ul class="ancho">{puntos}</ul></nav>'
    intro = f'<p class="intro">{e(sitio["intro"])}</p>' if sitio["intro"] else ""
    aviso = f'<p class="aviso">{e(sitio["aviso"])}</p>' if sitio["aviso"] else ""
    enlaces = "".join(f'<li>{enlace(x["texto"], x["url"])}</li>' for x in sitio["enlaces"])
    enlaces = f'<ul class="enlaces">{enlaces}</ul>' if enlaces else ""
    cuerpo = f"""{menu}
<main id="contenido">
<header class="portada"><div class="ancho">
<div><h1>{e(sitio['nombre'])}</h1><p class="titular">{e(sitio['titular'])}</p>{intro}{aviso}{enlaces}</div>
<img src="/{foto}-960.jpg" srcset="/{foto}-480.webp 480w, /{foto}-960.webp 960w" sizes="(max-width: 46rem) 18rem, 26rem" width="960" height="1200" alt="{e(sitio['foto_alt'])}" fetchpriority="high">
</div></header>
{"".join(seccion(s) for s in secciones)}
</main>
<footer class="ancho pie">{e(sitio['nombre'])}</footer>"""

    def escribir(nombre, texto):
        (salida / nombre).write_text(texto, encoding="utf-8", newline="\n")

    escribir("index.html", documento(sitio, titulo, cuerpo, version, indexable, extra))
    error = ('<main id="contenido" class="ancho simple"><h1>Esta página no existe</h1>'
             '<p><a href="/">Ir al inicio</a></p></main>')
    escribir("404.html", documento(sitio, "Página no encontrada", error, version, False))

    # Mientras no se indexa, se permite rastrear: así el buscador puede leer el noindex.
    robots = "User-agent: *\nAllow: /\n"
    if indexable:
        robots += f"\nSitemap: {url}/sitemap.xml\n"
        escribir("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n'
                 '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
                 f"<url><loc>{url}/</loc></url></urlset>\n")
    escribir("robots.txt", robots)

    config = leer(RAIZ / "staticwebapp.config.json")
    if not indexable:
        config["globalHeaders"]["X-Robots-Tag"] = "noindex, nofollow"
    escribir("staticwebapp.config.json", json.dumps(config, ensure_ascii=False, indent=2))
    print(f"{salida.name}: {len(secciones)} secciones, indexable: {'sí' if indexable else 'no'}")


if __name__ == "__main__":
    main()
