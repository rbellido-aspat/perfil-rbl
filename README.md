# perfil-rbl

Sitio profesional de Rodney Bellido de Luna, publicado en https://rodney-bellido-de-luna.bdl.cl

Sitio estático generado con Python, sin dependencias.

```
python build.py               # compila a dist/ lo que se publica
python build.py --borrador    # compila a dist-borrador/ todas las secciones
python -m http.server 8000 --directory dist-borrador
```

- `src/content/site.json`: nombre, titular, foto, enlaces e indexación.
- `src/content/secciones/`: una sección por archivo, en orden numérico. Sale en el sitio con `"publicar": true`.
- `src/assets/site.css`: estilos y paleta.

Cada push a `main` publica el sitio en Azure Static Web Apps. Este repositorio es público.
