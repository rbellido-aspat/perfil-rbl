# perfil-rbl

Sitio profesional de Rodney Bellido de Luna, publicado en https://rodney-bellido-de-luna.bdl.cl

Sitio estático generado con Python, sin dependencias.

```
python build.py
python -m http.server 8000 --directory dist
```

El contenido vive en `src/content/`:

- `site.json`: nombre, correo, foto, textos para buscadores e indexación.
- `portada.json`, `metodo.json`, `perfil.json`: textos de la página.
- `trayectoria.json`: los cuatro conceptos, la trayectoria y la forma de trabajar.
- `conferencias.json`: charla destacada y lista de videos.
- `mapa.json`: ciudades y países, en tres niveles.
- `lineas.json`: líneas de trabajo y aplicaciones en prueba. Una aplicación nueva es un elemento más en `betas`, con su imagen en `src/img/` (`nombre.webp` de 1280 px y `nombre-720.webp`).

`src/assets/nube.js` dibuja el edificio de puntos y maneja el mapa. `src/assets/site.css` tiene la paleta.

Cada push a `main` publica el sitio en Azure Static Web Apps. Este repositorio es público.

Créditos: diseño a partir del tema Vantage de [Hallmark](https://github.com/nutlope/hallmark), tipografías Barlow e Inter (SIL OFL), contornos de países de Natural Earth.
