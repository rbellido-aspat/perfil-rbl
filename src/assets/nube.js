/* Edificio en nube de puntos: se levanta por etapas y un barrido lo escanea.
   Sin librerías. Se detiene fuera de pantalla y respeta la preferencia de menos movimiento. */
(() => {
  "use strict";
  document.documentElement.classList.add("js");
  const quieto = matchMedia("(prefers-reduced-motion: reduce)");
  let pausado = false;

  // Cada punto: x, y, z, etapa (0 a 4), tipo (0 estructura, 1 terreno, 2 nodo verde, 3 nodo rojo)
  function edificio(densidad) {
    const p = [];
    const pon = (x, y, z, etapa, tipo = 0) => p.push(x, y, z, etapa, tipo);
    const W = 0.8, D = 0.56, PISOS = 8, H = 0.27, paso = 0.034 / densidad;
    const linea = (a, b, etapa) => {
      const largo = Math.hypot(b[0] - a[0], b[1] - a[1], b[2] - a[2]);
      const n = Math.max(2, Math.round(largo / paso));
      for (let i = 0; i <= n; i++) {
        const t = i / n;
        pon(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t, etapa);
      }
    };
    // Terreno y fundación
    for (let r = 0.12; r < 2.1; r += 0.075 / densidad) {
      const n = Math.round(r * 62 * densidad);
      for (let i = 0; i < n; i++) {
        const a = (i / n) * Math.PI * 2 + r * 3;
        pon(Math.cos(a) * r, -0.05 + Math.sin(r * 5 + a * 2) * 0.012, Math.sin(a) * r, 0, 1);
      }
    }
    for (const k of [1.12, 1.06]) {
      const w = W * k, d = D * k;
      for (const y of [-0.04, 0]) {
        linea([-w, y, -d], [w, y, -d], 0); linea([w, y, -d], [w, y, d], 0);
        linea([w, y, d], [-w, y, d], 0); linea([-w, y, d], [-w, y, -d], 0);
      }
    }
    const xs = [-W, -W / 2, 0, W / 2, W], zs = [-D, 0, D], g = 0.014;
    for (let f = 0; f < PISOS; f++) {
      const y0 = f * H, y1 = y0 + H;
      // Columnas
      for (const x of xs) for (const z of zs) {
        if (x === 0 && z === 0) continue;
        for (const [a, b] of [[-g, -g], [g, -g], [g, g], [-g, g]])
          linea([x + a, y0, z + b], [x + a, y1, z + b], 1);
      }
      // Losas
      for (const y of [y1, y1 - 0.022]) {
        linea([-W, y, -D], [W, y, -D], 2); linea([W, y, -D], [W, y, D], 2);
        linea([W, y, D], [-W, y, D], 2); linea([-W, y, D], [-W, y, -D], 2);
      }
      for (const x of xs.slice(1, 4)) linea([x, y1, -D], [x, y1, D], 2);
      linea([-W, y1, 0], [W, y1, 0], 2);
      // Muros del núcleo
      const c = 0.17, s = 0.03 / densidad;
      for (let y = y0; y < y1; y += s) for (let t = -c; t <= c; t += s) {
        pon(t, y, -c, 3); pon(t, y, c, 3); pon(-c, y, t, 3);
        if (y - y0 > 0.17) pon(c, y, t, 3);
      }
      // Malla de armaduras y nodos detectados en dos fachadas
      for (let i = 0; i < 4; i++) {
        const x = -W + (i + 0.5) * (W / 2);
        for (let j = 0; j < 2; j++) {
          const y = y0 + (j + 0.5) * (H / 2);
          pon(x, y, D, 4, (i * 3 + f * 5 + j) % 7 === 0 ? 3 : 2);
          pon(x, y, -D, 4, (i * 2 + f * 3 + j) % 7 === 0 ? 3 : 2);
        }
      }
    }
    return { datos: new Float32Array(p), alto: PISOS * H };
  }

  const rgba = (r, g, b, a) => ((a << 24) | (b << 16) | (g << 8) | r) >>> 0;
  const frena = (t) => 1 - Math.pow(1 - t, 3);

  class Nube {
    constructor(lienzo) {
      this.lienzo = lienzo;
      this.ctx = lienzo.getContext("2d");
      this.modo = lienzo.dataset.nube;
      const chico = innerWidth < 800;
      const m = edificio(chico ? 0.8 : 1.15);
      this.datos = m.datos; this.alto = m.alto;
      this.meta = this.modo === "giro" ? 5 : 1;
      this.avance = quieto.matches ? this.meta : this.modo === "giro" ? 0.8 : 0;
      this.tiempo = 0; this.antes = 0; this.visible = false; this.cuadro = 0;
      this.inclina = 0; this.gira = 0; this.metaInclina = 0; this.metaGira = 0;
      new ResizeObserver(() => this.medir()).observe(lienzo);
      new IntersectionObserver(([x]) => { this.visible = x.isIntersecting; this.seguir(); }).observe(lienzo);
    }
    medir() {
      const e = Math.min(devicePixelRatio || 1, 1.5), r = this.lienzo.getBoundingClientRect();
      const w = Math.max(1, Math.round(r.width * e)), h = Math.max(1, Math.round(r.height * e));
      if (w === this.w && h === this.h) return;
      this.w = w; this.h = h; this.e = e;
      this.lienzo.width = w; this.lienzo.height = h;
      this.imagen = this.ctx.createImageData(w, h);
      this.px = new Uint32Array(this.imagen.data.buffer);
      this.dibujar();
    }
    ir(meta) {
      this.meta = meta;
      if (quieto.matches || pausado) { this.avance = meta; this.dibujar(); }
    }
    seguir() {
      const corre = this.visible && !document.hidden && !pausado && !quieto.matches;
      if (corre && !this.cuadro) {
        this.antes = performance.now();
        this.cuadro = requestAnimationFrame((t) => this.paso(t));
      } else if (!corre && this.cuadro) { cancelAnimationFrame(this.cuadro); this.cuadro = 0; }
    }
    paso(t) {
      const dt = Math.min(0.25, (t - this.antes) / 1000);
      this.antes = t; this.tiempo += dt;
      const falta = this.meta - this.avance, v = this.modo === "giro" ? 2.1 : 1.5;
      this.avance += Math.sign(falta) * Math.min(Math.abs(falta), v * dt);
      this.inclina += (this.metaInclina - this.inclina) * Math.min(1, dt * 3);
      this.gira += (this.metaGira - this.gira) * Math.min(1, dt * 3);
      this.dibujar();
      this.cuadro = requestAnimationFrame((n) => this.paso(n));
    }
    dibujar() {
      if (!this.px) return;
      const { px, w, h, datos, alto, e } = this;
      px.fill(0);
      const ang = 0.62 + this.tiempo * 0.11 + this.gira, ca = Math.cos(ang), sa = Math.sin(ang);
      const inc = 0.3 + this.inclina, ci = Math.cos(inc), si = Math.sin(inc);
      const escala = Math.min(w / 2.5, h / 2.75) * 3.9, cx = w / 2, cy = h * 0.52;
      const ciclo = (this.tiempo % 7) / 7, barrido = quieto.matches ? 0.3 : -1.6 + ciclo * 4.2;
      for (let i = 0; i < datos.length; i += 5) {
        const etapa = datos[i + 3], tipo = datos[i + 4], x = datos[i], z = datos[i + 2];
        let y = datos[i + 1];
        const f = (this.avance - etapa - (Math.max(0, y) / alto) * 0.62) / 0.38;
        if (f <= 0) continue;
        const k = f >= 1 ? 1 : frena(f);
        const luz = Math.max(0, 1 - Math.abs(x + y * 0.25 - barrido) * 9);
        y += (1 - k) * 0.35 - alto * 0.47;
        const x1 = x * ca - z * sa, z1 = x * sa + z * ca;
        const y2 = y * ci - z1 * si, z2 = y * si + z1 * ci;
        const pr = escala / (4.4 + z2), sx = (cx + x1 * pr) | 0, sy = (cy - y2 * pr) | 0;
        let tam = 1, r, g, b, a;
        const cerca = Math.min(1, Math.max(0, (1.1 - z2) / 2.2));
        tam = Math.max(1, Math.round(e * (tipo === 1 ? 1 : 1 + cerca * 0.95)));
        if (tipo >= 2) {
          tam = Math.round((2.6 + cerca * 1.8) * e);
          if (tipo === 2) { r = 142; g = 198; b = 63; } else { r = 226; g = 84; b = 66; }
          a = 150 + 105 * cerca;
        } else {
          r = 62 + 160 * cerca; g = 146 + 94 * cerca; b = 174 + 74 * cerca;
          a = tipo === 1 ? Math.max(0, 1 - Math.hypot(x, z) / 2.1) * 210 : 135 + 120 * cerca;
          if (luz > 0) {
            r += (198 - r) * luz; g += (240 - g) * luz; b += (120 - b) * luz; a += (255 - a) * luz;
            if (luz > 0.4 && tipo === 0) tam = Math.round(2.2 * e);
          }
        }
        const color = rgba(r | 0, g | 0, b | 0, (a * k) | 0);
        for (let dy = 0; dy < tam; dy++) {
          const fila = sy + dy; if (fila < 0 || fila >= h) continue;
          for (let dx = 0; dx < tam; dx++) {
            const col = sx + dx; if (col >= 0 && col < w) px[fila * w + col] = color;
          }
        }
      }
      this.ctx.putImageData(this.imagen, 0, 0);
    }
  }

  const nubes = [...document.querySelectorAll("canvas[data-nube]")].map((c) => new Nube(c));
  const todas = () => nubes.forEach((n) => n.seguir());
  document.addEventListener("visibilitychange", todas);

  const portada = nubes.find((n) => n.modo === "giro");
  if (portada) addEventListener("pointermove", (ev) => {
    if (ev.pointerType === "touch") return;
    portada.metaGira = (ev.clientX / innerWidth - 0.5) * 0.5;
    portada.metaInclina = (ev.clientY / innerHeight - 0.5) * 0.22;
  }, { passive: true });

  const boton = document.querySelector(".pausa");
  const aplicar = () => {
    if (boton) {
      boton.hidden = quieto.matches;
      boton.textContent = pausado ? "Reanudar movimiento" : "Pausar movimiento";
    }
    document.documentElement.classList.toggle("en-pausa", pausado);
    if (quieto.matches) nubes.forEach((n) => { n.avance = n.meta; n.dibujar(); });
    todas();
  };
  if (boton) boton.addEventListener("click", () => { pausado = !pausado; aplicar(); });
  quieto.addEventListener("change", aplicar);
  aplicar();

  // Cada etapa del método levanta una parte del edificio
  const obra = nubes.find((n) => n.modo === "etapas");
  const etapas = [...document.querySelectorAll("[data-etapa]")];
  const activar = (li) => {
    etapas.forEach((x) => x.classList.toggle("activa", x === li));
    if (obra) obra.ir(+li.dataset.etapa);
  };
  if (etapas.length) {
    activar(etapas[0]);
    const io = new IntersectionObserver((xs) => xs.forEach((x) => x.isIntersecting && activar(x.target)),
      { rootMargin: "-55% 0px -44% 0px" });
    etapas.forEach((x) => io.observe(x));
  }

  // Mapa: elegir un destino acerca la vista y enciende su ruta
  const mapa = document.querySelector(".mapa");
  if (mapa) {
    const capa = mapa.querySelector(".mapa__capa"), svg = mapa.querySelector("svg");
    const botones = [...mapa.querySelectorAll("button[data-lugar]")], pines = [...mapa.querySelectorAll("path.pin[data-lugar]")];
    const texto = mapa.querySelector(".mapa__pie p"), todo = mapa.querySelector(".mapa__todo"), base = texto.textContent;
    let actual = null;
    const elegir = (n) => {
      actual = n === actual ? null : n;
      mapa.querySelectorAll("[data-lugar]").forEach((x) => {
        const si = x.dataset.lugar === actual;
        x.classList.toggle("elegido", si);
        if (x.tagName === "BUTTON") x.setAttribute("aria-pressed", si);
      });
      mapa.classList.toggle("con-destino", actual !== null);
      todo.hidden = actual === null;
      if (actual === null) { capa.style.transform = ""; texto.textContent = base; return; }
      const pin = pines.find((x) => x.dataset.lugar === actual), k = 2.1;
      const cabe = (v, t) => Math.min(0, Math.max(t - t * k, v));
      const tx = cabe(420 - pin.dataset.x * k, 840), ty = cabe(447 - pin.dataset.y * k, 895);
      capa.style.transform = `translate(${tx}px, ${ty}px) scale(${k})`;
      const b = botones.find((x) => x.dataset.lugar === actual), pais = b.querySelector("span");
      texto.textContent = pais ? `${b.firstChild.textContent.trim()}, ${pais.textContent}` : b.textContent.trim();
    };
    botones.forEach((b) => b.addEventListener("click", () => elegir(b.dataset.lugar)));
    todo.addEventListener("click", () => { const n = actual; elegir(actual); botones[+n].focus({ preventScroll: true }); });
    svg.addEventListener("click", (ev) => {
      let mejor = null, dist = 32;
      pines.forEach((p) => {
        const r = p.getBoundingClientRect(), d = Math.hypot(ev.clientX - r.x - r.width / 2, ev.clientY - r.y - r.height / 2);
        if (d < dist) { dist = d; mejor = p.dataset.lugar; }
      });
      if (mejor !== null && mejor !== actual) elegir(mejor);
    });
    new IntersectionObserver((xs, io) => xs.forEach((x) => {
      if (x.isIntersecting) { mapa.classList.add("trazado"); io.disconnect(); }
    }), { threshold: 0.35 }).observe(svg);
  }

  // Entrada única de filas y tarjetas
  const entra = new IntersectionObserver((xs) => xs.forEach((x) => {
    if (x.isIntersecting) { x.target.classList.add("visto"); entra.unobserve(x.target); }
  }), { rootMargin: "0px 0px -12% 0px" });
  document.querySelectorAll("[data-entra]").forEach((x) => entra.observe(x));
})();
