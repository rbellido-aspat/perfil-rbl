"""Genera el sitio estático desde src/ en dist/. No necesita dependencias.

python build.py
"""
import hashlib
import json
import re
import shutil
import sys
from html import escape as e
from pathlib import Path
from urllib.parse import quote

RAIZ = Path(__file__).resolve().parent
SRC = RAIZ / "src"
SALIDA = RAIZ / "dist"


def leer(ruta):
    texto = ruta.read_text(encoding="utf-8")
    if re.search("[\u2013\u2014]", texto):
        sys.exit(f"{ruta.name}: tiene guion largo, usa coma.")
    try:
        return json.loads(texto)
    except json.JSONDecodeError as err:
        sys.exit(f"{ruta.name}: JSON inválido, {err}")


SITIO = leer(SRC / "content/site.json")
PORTADA, METODO, TRAYECTORIA, CONFERENCIAS, MAPA, LINEAS, PERFIL = (
    leer(SRC / f"content/{n}.json") for n in ("portada", "metodo", "trayectoria", "conferencias", "mapa", "lineas", "perfil"))


def correo(asunto):
    return f"mailto:{SITIO['correo'].lower()}?subject={quote(asunto)}"


def enlace(item, clase="enlace"):
    if not item.get("url"):
        return ""
    url = correo(f"Consulta sobre {item['nombre']}") if item["url"] == "correo" else item["url"]
    if not url.startswith(("https://", "mailto:")):
        sys.exit(f"Enlace no admitido: {url}")
    rel = ' rel="noopener"' if url.startswith("https://") else ""
    return f'<a class="{clase}" href="{e(url)}"{rel}>{e(item["accion"])}</a>'


def portada():
    return f"""<header class="portada" id="inicio">
<canvas class="nube" data-nube="giro" aria-hidden="true"></canvas>
<div class="ancho portada__texto">
<h1>{e(PORTADA['titulo'])}</h1>
<p class="bajada">{e(PORTADA['bajada'])}</p>
<p class="acciones"><a class="boton" href="{e(correo(SITIO['asunto']))}">{e(PORTADA['accion'])}</a>
<a class="boton boton--linea" href="#metodo">{e(PORTADA['secundaria'])}</a></p>
</div>
<button class="pausa" type="button" hidden>Pausar movimiento</button>
</header>
<section class="idea"><div class="ancho">
<h2>{e(PORTADA['idea'])}</h2><p>{e(PORTADA['idea_texto'])}</p>
</div></section>"""


def metodo():
    pasos = "".join(f'<li data-etapa="{i}"><h3>{e(x["titulo"])}</h3><p>{e(x["texto"])}</p></li>'
                    for i, x in enumerate(METODO["etapas"], 1))
    return f"""<section class="metodo" id="metodo"><div class="ancho">
<h2>{e(METODO['titulo'])}</h2>
<div class="metodo__cuerpo"><ol class="etapas">{pasos}</ol>
<div class="metodo__obra"><canvas class="nube" data-nube="etapas" aria-hidden="true"></canvas></div></div>
</div></section>"""


def trayectoria():
    t = TRAYECTORIA
    caminos = "".join(f'<li data-entra><p class="hito">{e(x["año"])}</p><h3>{e(x["nombre"])}</h3><p>{e(x["texto"])}</p>'
                      f'<p class="dolor">{e(x["dolor"])}</p></li>' for x in t["caminos"])
    etapas = "".join(f'<li data-entra><p class="cuando">{e(x["cuando"])}</p><div><h3>{e(x["titulo"])}</h3>'
                     f'<p>{e(x["texto"])}</p></div></li>' for x in t["etapas"])
    forma = "".join(f'<li data-entra><h3>{e(x["titulo"])}</h3><p>{e(x["texto"])}</p></li>' for x in t["forma"])
    return f"""<section class="camino" id="experiencia"><div class="ancho">
<div class="cabeza"><h2>{e(t['camino_titulo'])}</h2><p>{e(t['camino_intro'])}</p></div>
<ol class="caminos">{caminos}</ol>
</div></section>
<section class="trayectoria" id="trayectoria"><div class="ancho">
<div class="trayectoria__cabeza"><h2>{e(t['titulo'])}</h2><p>{e(t['intro'])}</p></div>
<ol class="tramos">{etapas}</ol>
</div></section>
<section class="forma" id="forma"><div class="ancho">
<h2>{e(t['forma_titulo'])}</h2><ol>{forma}</ol>
</div></section>"""


def conferencias():
    c, d = CONFERENCIAS, CONFERENCIAS["destacada"]
    filas = "".join(f'<li data-entra><span class="anio">{e(x["año"])}</span><div><h3>{e(x["nombre"])}</h3>'
                    f'<p>{e(x["tipo"])}</p></div>{enlace(x)}</li>' for x in c["charlas"])
    return f"""<section class="charlas" id="conferencias"><div class="ancho">
<div class="cabeza"><h2>{e(c['titulo'])}</h2><p>{e(c['intro'])}</p></div>
<article class="destacada" data-entra>
<img src="/{d['imagen']}.webp" srcset="/{d['imagen']}-720.webp 720w, /{d['imagen']}.webp 1292w" sizes="(max-width: 56rem) 92vw, 46rem" width="1292" height="726" loading="lazy" alt="{e(d['imagen_alt'])}">
<div><h3>{e(d['nombre'])}</h3><p>{e(d['lugar'])}</p><p>{e(d['texto'])}</p>{enlace(d, 'boton')}</div>
</article>
<ul class="filas">{filas}</ul>
<p class="acciones"><a class="boton" href="{e(correo(c['asunto']))}">{e(c['invitar'])}</a>{enlace(c['todas'], 'boton boton--linea')}</p>
</div></section>"""


def respaldo():
    filas = "".join(f'<div class="fila" data-entra><dt>{e(x["dato"])}</dt>'
                    f'<dd><p>{e(x["texto"])}</p>{enlace(x)}</dd></div>' for x in PERFIL["respaldo"])
    return f"""<section class="respaldo" id="evidencia"><div class="ancho">
<div class="cabeza"><h2>{e(PERFIL['respaldo_titulo'])}</h2><p>{e(PERFIL['respaldo_intro'])}</p></div>
<dl>{filas}</dl>
</div></section>"""


def mapa():
    """Proyección simple: 10 unidades por grado, con origen en 118 oeste y 33,5 norte."""
    def punto(d):
        return round((d["lon"] + 118) * 10), round((33.5 - d["lat"]) * 10)

    bx, by = punto(MAPA["base"])
    rutas, pines, grupos, n = "", "", "", 0
    for g in MAPA["grupos"]:
        botones = ""
        for d in g["destinos"]:
            x, y = punto(d)
            cx, cy = min(x, bx) - round(abs(y - by) * 0.32), (y + by) // 2
            rutas += f'<path class="ruta nivel{g["nivel"]}" data-lugar="{n}" pathLength="1" d="M{bx} {by}Q{cx} {cy} {x} {y}"/>'
            pines += f'<path class="pin nivel{g["nivel"]}" data-lugar="{n}" data-x="{x}" data-y="{y}" d="M{x} {y}h0"/>'
            ciudad = d.get("ciudad")
            pais = f'<span>{e(d["pais"])}</span>' if ciudad and d["pais"] not in ciudad else ""
            botones += f'<li><button type="button" data-lugar="{n}" aria-pressed="false">{e(ciudad or d["pais"])} {pais}</button></li>'
            n += 1
        grupos += f'<h3>{e(g["titulo"])}</h3><ul>{botones}</ul>'
    tierra = (SRC / "img/mapa-puntos.txt").read_text(encoding="utf-8").strip()
    return f"""<section class="mapa" id="mapa"><div class="ancho">
<div class="mapa__texto"><h2>{e(MAPA['titulo'])}</h2><p>{e(MAPA['intro'])}</p></div>
<div class="mapa__vista"><svg viewBox="0 0 840 895" role="img" aria-label="Mapa de Latinoamérica con rutas desde Santiago a cada destino">
<g class="mapa__capa"><path class="tierra" d="{tierra}"/>{rutas}{pines}<path class="pin base" d="M{bx} {by}h0"/></g></svg>
<div class="mapa__pie"><p aria-live="polite">Santiago, mi base</p><button class="mapa__todo" type="button" hidden>Ver todo</button></div></div>
<div class="mapa__lista">{grupos}</div>
</div></section>"""


def fichas(items, etiqueta=""):
    marca = f'<p class="etiqueta">{e(etiqueta)}</p>' if etiqueta else ""
    return "".join(f"""<article class="beta" data-entra>
<div class="beta__texto">{marca}<h4>{e(b['nombre'])}</h4><p>{e(b['texto'])}</p>{enlace(b, 'boton boton--azul')}</div>
<img src="/{b['imagen']}.webp" srcset="/{b['imagen']}-720.webp 720w, /{b['imagen']}.webp 1280w" sizes="(max-width: 56rem) 90vw, 40rem" width="1280" height="760" loading="lazy" alt="{e(b['imagen_alt'])}">
</article>""" for b in items)


def lineas():
    filas = "".join(f'<li data-entra><h4><img class="bandera" src="/banderas/{x["bandera"]}.svg" width="30" height="20" alt="Origen: {e(x["origen"])}">'
                    f'<span>{e(x["nombre"])}</span><span class="mercado">{e(x["mercado"])}</span></h4><p>{e(x["texto"])}</p>{enlace(x)}</li>'
                    for x in LINEAS["lineas"])
    return f"""<section class="lineas" id="lineas"><div class="ancho">
<h2>{e(LINEAS['titulo'])}</h2>
<div class="lineas__cabeza"><h3>{e(LINEAS['betas_titulo'])}</h3><p>{e(LINEAS['betas_intro'])}</p></div>
{fichas(LINEAS["betas"], "Beta")}
<div class="lineas__cabeza"><h3>{e(LINEAS['metodo_titulo'])}</h3><p>{e(LINEAS['metodo_intro'])}</p></div>
{fichas(LINEAS["metodos"])}
<div class="lineas__cabeza"><h3>En el mercado</h3><p>{e(LINEAS['intro'])}</p></div>
<ul class="lista">{filas}</ul>
</div></section>"""


def perfil():
    foto = SITIO["foto"]
    parrafos = "".join(f"<p>{e(p)}</p>" for p in PERFIL["parrafos"])
    return f"""<section class="perfil" id="perfil"><div class="ancho">
<img src="/{foto}-960.jpg" srcset="/{foto}-480.webp 480w, /{foto}-960.webp 960w" sizes="(max-width: 56rem) 80vw, 27rem" width="960" height="1200" loading="lazy" alt="{e(SITIO['foto_alt'])}">
<div><h2>{e(PERFIL['titulo'])}</h2>{parrafos}</div>
</div></section>"""


def contacto():
    return f"""<section class="contacto" id="contacto"><div class="ancho">
<h2>{e(PERFIL['contacto_titulo'])}</h2><p>{e(PERFIL['contacto_texto'])}</p>
<a class="correo" href="{e(correo(SITIO['asunto']))}">{e(SITIO['correo'])}</a>
</div></section>"""


def documento(titulo, cuerpo, version, indexable, extra=""):
    robots = "" if indexable else '<meta name="robots" content="noindex, nofollow">\n'
    return f"""<!DOCTYPE html>
<html lang="{e(SITIO['idioma'])}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="theme-color" content="#06242f">
<title>{e(titulo)}</title>
{robots}<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="preload" href="/fuentes/barlow-600.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="/site.css?v={version}">
{extra}</head>
<body>
<a class="saltar" href="#contenido">Ir al contenido</a>
{cuerpo}
</body>
</html>
"""


def revisar(html):
    """La política de seguridad del sitio bloquea esto en Azure, pero no en local."""
    if re.search(r"\sstyle=|<style|\son[a-z]+=", html):
        sys.exit("El HTML tiene estilos o código en línea, la política de seguridad los bloquea.")
    lista = RAIZ / "Interno/palabras_vetadas.txt"  # solo existe en local
    for palabra in lista.read_text(encoding="utf-8").split("\n") if lista.exists() else []:
        if palabra.strip() and palabra.strip().lower() in html.lower():
            sys.exit(f"El sitio contiene un texto vetado: {palabra}")


def main():
    indexable = SITIO["indexable"] is True
    shutil.rmtree(SALIDA, ignore_errors=True)
    shutil.copytree(SRC / "assets", SALIDA)
    for sufijo in ("480.webp", "960.webp", "960.jpg"):
        shutil.copy(SRC / f"fotos/{SITIO['foto']}-{sufijo}", SALIDA)
    for b in [*LINEAS["betas"], *LINEAS["metodos"], CONFERENCIAS["destacada"]]:
        for sufijo in ("", "-720"):
            shutil.copy(SRC / f"img/{b['imagen']}{sufijo}.webp", SALIDA)
    version = hashlib.sha256((SRC / "assets/site.css").read_bytes()
                             + (SRC / "assets/nube.js").read_bytes()).hexdigest()[:8]
    url, foto = SITIO["url"], SITIO["foto"]
    persona = json.dumps({
        "@context": "https://schema.org", "@type": "Person", "name": SITIO["nombre"],
        "url": f"{url}/", "image": f"{url}/{foto}-960.jpg", "description": SITIO["descripcion"],
        "email": SITIO["correo"].lower(), "sameAs": [SITIO["linkedin"]],
        "alumniOf": "Universidad Central de Chile",
    }, ensure_ascii=False).replace("<", "\\u003c")
    extra = f"""<meta name="description" content="{e(SITIO['descripcion'])}">
<link rel="canonical" href="{url}/">
<meta property="og:type" content="profile">
<meta property="og:title" content="{e(SITIO['titulo'])}">
<meta property="og:description" content="{e(SITIO['descripcion'])}">
<meta property="og:url" content="{url}/">
<meta property="og:image" content="{url}/{foto}-960.jpg">
<script type="application/ld+json">{persona}</script>
<script src="/nube.js?v={version}" defer></script>
"""
    menu = "".join(f'<li><a href="#{i}">{t}</a></li>' for i, t in (
        ("metodo", "Cómo trabajo"), ("experiencia", "Experiencia"), ("trayectoria", "Trayectoria"),
        ("conferencias", "Conferencias"), ("mapa", "Dónde llego"),
        ("lineas", "Líneas de trabajo"), ("perfil", "Perfil")))
    cuerpo = f"""<nav class="barra" aria-label="Principal"><div class="ancho">
<a class="marca" href="#inicio">{e(SITIO['nombre'])}</a><ul>{menu}</ul>
<a class="boton boton--chico" href="#contacto">Contacto</a></div></nav>
<main id="contenido">
{portada()}
{metodo()}
{trayectoria()}
{respaldo()}
{conferencias()}
{mapa()}
{lineas()}
{perfil()}
{contacto()}
</main>
<footer class="pie"><div class="ancho"><p>{e(SITIO['nombre'])}, Santiago de Chile</p>
<a href="{e(SITIO['linkedin'])}" rel="noopener me">LinkedIn</a>
<p>Las marcas mencionadas pertenecen a sus titulares.</p></div></footer>"""

    def escribir(nombre, texto):
        (SALIDA / nombre).write_text(texto, encoding="utf-8", newline="\n")

    pagina = documento(SITIO["titulo"], cuerpo, version, indexable, extra)
    revisar(pagina)
    escribir("index.html", pagina)
    error = ('<main id="contenido" class="ancho simple"><h1>Esta página no existe</h1>'
             '<p><a class="boton" href="/">Ir al inicio</a></p></main>')
    escribir("404.html", documento("Página no encontrada", error, version, False))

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
    print(f"dist: listo, indexable: {'sí' if indexable else 'no'}")


if __name__ == "__main__":
    main()
