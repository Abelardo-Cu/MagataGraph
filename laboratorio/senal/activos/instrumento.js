(() => {
  "use strict";
  const $ = (id) => document.getElementById(id);
  const NS = "http://www.w3.org/2000/svg";
  const DATOS = JSON.parse($("lab-data").textContent);
  const EPS = 1e-7;
  const clamp = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v));
  const esc = (v) => String(v ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const svgEl = (tag, attrs = {}, text = null) => {
    const n = document.createElementNS(NS, tag);
    for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, v);
    if (text !== null) n.textContent = text;
    return n;
  };

  // Las mismas 17 siluetas redondeadas de MagataGraph: cada electrón tiene forma propia.
  const FORMAS = [
    { nombre: "Círculo", tipo: "circulo" },
    { nombre: "Cuadrado redondeado", lados: 4, giro: 45, esquina: 1.75 },
    { nombre: "Hexágono redondeado", lados: 6, giro: 0, esquina: 1.55 },
    { nombre: "Estrella de cinco puntas", lados: 5, estrella: 0.46, giro: 0, esquina: 1.05 },
    { nombre: "Rombo redondeado", lados: 4, giro: 0, esquina: 1.8 },
    { nombre: "Triángulo redondeado", lados: 3, giro: 0, esquina: 1.75 },
    { nombre: "Pentágono redondeado", lados: 5, giro: 0, esquina: 1.65 },
    { nombre: "Heptágono redondeado", lados: 7, giro: 0, esquina: 1.55 },
    { nombre: "Octágono redondeado", lados: 8, giro: 22.5, esquina: 1.5 },
    { nombre: "Estrella de cuatro puntas", lados: 4, estrella: 0.34, giro: 0, esquina: 0.95 },
    { nombre: "Estrella de seis puntas", lados: 6, estrella: 0.48, giro: 0, esquina: 0.95 },
    { nombre: "Estrella de siete puntas", lados: 7, estrella: 0.5, giro: 0, esquina: 0.9 },
    { nombre: "Estrella de ocho puntas", lados: 8, estrella: 0.46, giro: 0, esquina: 0.9 },
    { nombre: "Estrella ahuecada de cuatro puntas", lados: 4, estrella: 0.2, giro: 0, esquina: 0.78 },
    { nombre: "Estrella ahuecada de cinco puntas", lados: 5, estrella: 0.27, giro: 0, esquina: 0.82 },
    { nombre: "Estrella ahuecada de seis puntas", lados: 6, estrella: 0.32, giro: 0, esquina: 0.8 },
    { nombre: "Estrella ahuecada de ocho puntas", lados: 8, estrella: 0.34, giro: 0, esquina: 0.78 },
  ];
  function formaPara(indice) {
    const base = FORMAS[indice % FORMAS.length];
    const vuelta = Math.floor(indice / FORMAS.length);
    if (!vuelta) return { ...base };
    if (base.tipo === "circulo") return { ...base, tipo: "ovalo", nombre: `Óvalo redondeado · variante ${vuelta}`, ratio: 0.76 - 0.05 * (vuelta % 4) };
    return { ...base, nombre: `${base.nombre} · variante ${vuelta}`, giro: (base.giro || 0) + vuelta * 19, estrella: base.estrella ? clamp(base.estrella - vuelta * 0.025, 0.18, 0.55) : base.estrella, esquina: base.esquina * (vuelta % 2 ? 0.86 : 1) };
  }
  function rutaRedondeada(puntos, radioEsquina) {
    const n = puntos.length, entradas = [], salidas = [], f = (v) => v.toFixed(2);
    for (let i = 0; i < n; i++) {
      const a = puntos[(i - 1 + n) % n], c = puntos[i], s = puntos[(i + 1) % n];
      const dxA = a[0] - c[0], dyA = a[1] - c[1], dxS = s[0] - c[0], dyS = s[1] - c[1];
      const lA = Math.hypot(dxA, dyA), lS = Math.hypot(dxS, dyS);
      const r = Math.min(radioEsquina, lA * 0.42, lS * 0.42);
      entradas.push([c[0] + dxA * r / lA, c[1] + dyA * r / lA]);
      salidas.push([c[0] + dxS * r / lS, c[1] + dyS * r / lS]);
    }
    let d = `M ${f(entradas[0][0])} ${f(entradas[0][1])}`;
    for (let i = 0; i < n; i++) {
      if (i > 0) d += ` L ${f(entradas[i][0])} ${f(entradas[i][1])}`;
      d += ` Q ${f(puntos[i][0])} ${f(puntos[i][1])} ${f(salidas[i][0])} ${f(salidas[i][1])}`;
    }
    return d + " Z";
  }
  function iconoForma(indice, radio, color, conOrbita = false) {
    const forma = formaPara(indice);
    const svg = svgEl("svg", { viewBox: "-15 -15 30 30", "aria-hidden": "true", "data-forma": forma.nombre });
    let nodo;
    if (forma.tipo === "circulo") nodo = svgEl("circle", { r: radio.toFixed(2) });
    else if (forma.tipo === "ovalo") nodo = svgEl("ellipse", { rx: radio.toFixed(2), ry: (radio * forma.ratio).toFixed(2) });
    else {
      const lados = forma.estrella ? forma.lados * 2 : forma.lados;
      const inicio = (forma.giro || 0) * Math.PI / 180 - Math.PI / 2, pts = [];
      for (let i = 0; i < lados; i++) {
        const r = forma.estrella && i % 2 ? radio * forma.estrella : radio;
        const a = inicio + i * Math.PI * 2 / lados;
        pts.push([Math.cos(a) * r, Math.sin(a) * r]);
      }
      nodo = svgEl("path", { d: rutaRedondeada(pts, forma.esquina) });
    }
    nodo.setAttribute("class", "forma-electron");
    nodo.setAttribute("fill", color);
    if (conOrbita) {
      const orbita = svgEl("circle", { class: "token-orbit", r: "12.4", fill: "none", stroke: color, "stroke-width": "1.15", "stroke-dasharray": "2.4 3.1", "stroke-linecap": "round" });
      svg.append(orbita);
    }
    svg.append(nodo);
    return svg;
  }

  // Copia ligera para el inspector: conserva el color original del cable aunque la interfaz oscurezca el fondo.
  function hexToRgba(hex, alpha) {
    const h = hex.replace("#", ""), n = parseInt(h, 16);
    return `rgba(${(n >> 16) & 255},${(n >> 8) & 255},${n & 255},${alpha})`;
  }

  const state = {
    graph: null, t: 0, playing: true, speed: 1, selected: null, lastTick: performance.now(),
    view: { scale: 1, fit: 1, tx: 0, ty: 0 },
  };

  function incomingExecuted(g, id) { return g.edges.filter((e) => e.executed && e.to === id && !e.feedback); }
  function prepararGrafo(g) {
    g._byId = Object.fromEntries(g.nodes.map((n) => [n.id, n]));
    g._edges = g.edges.filter((e) => e.executed);
    g._variables = Object.fromEntries(g.variables.map((v) => [v.id, v]));
    g._edges.forEach((e, i) => { e._indice = i; });
    g.nodes.forEach((n) => { n._ready = null; n._started = false; });
    // El IMU es la frontera del ciclo: su lectura pertenece al ciclo actual, no espera al retorno ilustrativo.
    const roots = new Set(g.nodes.filter((n) => incomingExecuted(g, n.id).length === 0).map((n) => n.id));
    if (g.id === "lazo") roots.add("imu");
    for (const id of roots) g._byId[id]._ready = 0;
    let changed = true, guard = 0;
    while (changed && guard++ < 100) {
      changed = false;
      for (const e of g._edges) {
        const src = g._byId[e.from];
        if (src._ready !== null && !e._timed) {
          e.start = src._ready;
          e.end = e.start + e.duration;
          e._timed = true;
          changed = true;
          if (!e.feedback) {
            const dst = g._byId[e.to];
            if (dst._ready === null) {
              const inc = incomingExecuted(g, e.to);
              if (inc.every((x) => x._timed)) {
                dst._ready = Math.max(...inc.map((x) => x.end));
                changed = true;
              }
            }
          }
        }
      }
    }
    const pendingEdges = g._edges.filter((e) => !e._timed);
    if (pendingEdges.length) throw new Error("No se pudo programar la traza: " + pendingEdges.map((e) => e.id).join(","));
    g.nodes.forEach((n) => {
      if (n._ready === null) throw new Error(`Nodo sin tiempo de cálculo: ${n.id}`);
      const outs = g._edges.filter((e) => e.from === n.id);
      n._finish = outs.length ? Math.max(...outs.map((e) => e.end)) : n._ready + 0.38;
      n._source = roots.has(n.id);
    });
    g._total = Math.max(...g._edges.map((e) => e.end), ...g.nodes.map((n) => n._finish));
    for (const v of g.variables) {
      if (v.group === "param" || v.source || !v.origin) v._availableAt = 0;
      else {
        const producer = g._byId[v.origin];
        v._availableAt = producer ? producer._ready : 0;
      }
    }
    g._shape = {};
    g._edges.forEach((e, i) => { g._shape[e.id] = { indice: i, forma: formaPara(i).nombre }; });
    return g;
  }
  Object.values(DATOS.grafos).forEach(prepararGrafo);

  function midpoint(points) {
    // Para etiquetas: punto medio por longitud de segmentos (suficiente y estable para cables ortogonales).
    let total = 0;
    for (let i = 1; i < points.length; i++) total += Math.hypot(points[i][0] - points[i - 1][0], points[i][1] - points[i - 1][1]);
    let half = total / 2;
    for (let i = 1; i < points.length; i++) {
      const a = points[i - 1], b = points[i], len = Math.hypot(b[0] - a[0], b[1] - a[1]);
      if (half <= len || i === points.length - 1) { const t = len ? clamp(half / len) : 0; return [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t]; }
      half -= len;
    }
    return points[0];
  }
  function rutaOrtogonal(puntos, radio = 10) {
    const pts = [];
    for (const p of puntos) if (!pts.length || Math.hypot(p[0] - pts.at(-1)[0], p[1] - pts.at(-1)[1]) > 0.01) pts.push(p);
    const f = (v) => v.toFixed(2);
    if (pts.length < 2) return "";
    let d = `M ${f(pts[0][0])} ${f(pts[0][1])}`;
    for (let i = 1; i < pts.length - 1; i++) {
      const prev = pts[i - 1], c = pts[i], next = pts[i + 1];
      const l1 = Math.hypot(c[0] - prev[0], c[1] - prev[1]), l2 = Math.hypot(next[0] - c[0], next[1] - c[1]);
      const r = Math.min(radio, l1 * 0.42, l2 * 0.42);
      if (r < 0.2) { d += ` L ${f(c[0])} ${f(c[1])}`; continue; }
      const inx = c[0] - (c[0] - prev[0]) / l1 * r, iny = c[1] - (c[1] - prev[1]) / l1 * r;
      const outx = c[0] + (next[0] - c[0]) / l2 * r, outy = c[1] + (next[1] - c[1]) / l2 * r;
      d += ` L ${f(inx)} ${f(iny)} Q ${f(c[0])} ${f(c[1])} ${f(outx)} ${f(outy)}`;
    }
    const z = pts.at(-1);
    return d + ` L ${f(z[0])} ${f(z[1])}`;
  }
  function extremos(e, g) {
    const a = g._byId[e.from], b = g._byId[e.to];
    let start = e.from_port, end = e.to_port;
    if (!start) {
      if (e.via && e.via.length) {
        const nxt = e.via[0], dx = nxt[0] - (a.x + a.w / 2), dy = nxt[1] - (a.y + a.h / 2);
        if (nxt[0] >= a.x + 4 && nxt[0] <= a.x + a.w - 4 && Math.abs(dy) >= Math.abs(dx)) start = [a.x + a.w / 2, dy >= 0 ? a.y + a.h : a.y];
        else start = [dx >= 0 ? a.x + a.w : a.x, a.y + a.h / 2];
      } else if (b.x >= a.x + a.w - 2) start = [a.x + a.w, a.y + a.h / 2];
      else if (a.x >= b.x + b.w - 2) start = [a.x, a.y + a.h / 2];
      else if (b.y >= a.y + a.h * 0.5) start = [a.x + a.w / 2, a.y + a.h];
      else start = [a.x + a.w / 2, a.y];
    }
    if (!end) {
      if (a.x >= b.x + b.w - 2) end = [b.x + b.w, b.y + b.h / 2];
      else if (b.x >= a.x + a.w - 2) end = [b.x, b.y + b.h / 2];
      else {
        const vertical = e.via && e.via.length ? (() => { const nxt = e.via[0]; return nxt[0] >= a.x + 4 && nxt[0] <= a.x + a.w - 4 && Math.abs(nxt[1] - (a.y + a.h / 2)) >= Math.abs(nxt[0] - (a.x + a.w / 2)); })() : true;
        if (vertical) end = [clamp((start || [a.x + a.w / 2])[0], b.x + 12, b.x + b.w - 12), start && Math.abs(start[1] - a.y) <= 1 ? b.y + b.h : b.y];
        else end = [b.x + (start && start[0] <= a.x + 1 ? 0 : b.w), b.y + b.h / 2];
      }
    }
    const pts = [start, ...(e.via || []), end];
    return { pts, d: rutaOrtogonal(pts) };
  }

  function construirEscena(g) {
    const labels = $("labels"), nodes = $("nodes"), tokens = $("tokens"), chips = $("packet-rail"), svg = $("wires");
    labels.innerHTML = ""; nodes.innerHTML = ""; tokens.innerHTML = ""; chips.innerHTML = ""; svg.innerHTML = "";
    $("graph-title").textContent = g.title;
    $("graph-summary").textContent = g.summary;
    $("graph-note").textContent = g.note;
    $("rail-title").textContent = g.rail_title;
    $("rail-hint").textContent = g.rail_hint;
    $("world").style.width = g.width + "px";
    $("world").style.height = g.height + "px";
    svg.setAttribute("viewBox", `0 0 ${g.width} ${g.height}`);
    svg.setAttribute("width", g.width); svg.setAttribute("height", g.height);
    const defs = svgEl("defs"); svg.append(defs);
    g.edges.forEach((e, i) => {
      const { pts, d } = extremos(e, g);
      e._pts = pts;
      const id = `arrow-${g.id}-${i}`;
      const marker = svgEl("marker", { id, viewBox: "0 0 10 10", refX: "8.7", refY: "5", markerWidth: "7", markerHeight: "7", orient: "auto", markerUnits: "userSpaceOnUse" });
      marker.append(svgEl("path", { d: "M 0 0.8 L 9.2 5 L 0 9.2 Z", fill: e.color }));
      defs.append(marker);
      const attrs = { d, stroke: e.color, "marker-end": `url(#${id})` };
      const base = svgEl("path", { ...attrs, class: "wire wire-base" + (e.executed ? "" : " alternate") });
      svg.append(base);
      e._base = base;
      if (e.executed) {
        const flow = svgEl("path", { ...attrs, class: "wire wire-flow" });
        svg.append(flow);
        e._flow = flow;
      }
      const p = midpoint(pts);
      const label = document.createElement("span");
      label.className = "wire-label" + (e.executed ? "" : " alternate");
      label.style.setProperty("--c", e.color);
      label.style.left = p[0] + "px"; label.style.top = p[1] + "px";
      label.textContent = e.label;
      labels.append(label);
      e._label = label;
    });
    for (const n of g.nodes) {
      const btn = document.createElement("button");
      btn.type = "button";
      const len = n.title.length;
      btn.className = `node kind-${n.kind}` + (n.dormant ? " dormant" : "");
      btn.style.cssText = `left:${n.x}px;top:${n.y}px;width:${n.w}px;height:${n.h}px;--c:${n.color};--color:${n.color};`;
      btn.dataset.node = n.id; btn.dataset.kind = n.kind; btn.dataset.color = n.color;
      btn.setAttribute("aria-pressed", "false");
      btn.setAttribute("aria-label", `${n.tag}: ${n.title}. ${n.simple}`);
      const cls = len > 13 ? " xlong" : len > 9 ? " long" : "";
      btn.innerHTML = `<div class="node-top"><span class="node-kind">${esc(n.tag)}</span>${n.glyph ? `<span class="node-glyph">${esc(n.glyph)}</span>` : ""}</div>` +
        `<div class="node-title${cls}">${esc(n.title)}</div><div class="node-formula">${esc(n.formula)}</div>` +
        (n.open ? `<div class="node-open-hint">↗ ${esc(n.open_label || "abrir por dentro")}</div>` : "");
      nodes.append(btn);
      n._el = btn;
    }
    chips.innerHTML = '<span class="packet-label">ELECTRONES</span>';
    for (const e of g._edges) {
      const chip = document.createElement("button");
      chip.type = "button"; chip.className = "electron-chip"; chip.dataset.electron = e.id;
      chip.style.setProperty("--c", e.color);
      chip.title = `${e.id} · ${e.payload.symbol}: ${e.payload.value}`;
      chip.setAttribute("aria-label", `Electrón ${e.id}, ${e.payload.symbol}, ${e.payload.value}`);
      chip.append(iconoForma(e._indice, 9.2, e.color));
      const code = document.createElement("span"); code.textContent = e.id; chip.append(code);
      chips.append(chip); e._chip = chip;

      const tok = document.createElement("button");
      tok.type = "button"; tok.className = "electron-token"; tok.dataset.electron = e.id; tok.style.setProperty("--c", e.color);
      tok.tabIndex = -1;
      tok.append(iconoForma(e._indice, 9.4, e.color, true));
      tok._shape = formaPara(e._indice).nombre;
      tokens.append(tok); e._token = tok;
    }
    construirVariables(g);
  }
  function construirVariables(g) {
    const cont = $("variables"); cont.innerHTML = "";
    const signals = g.variables.filter((v) => v.group === "signal");
    const params = g.variables.filter((v) => v.group === "param");
    const addGroup = (label, count) => {
      const h = document.createElement("div"); h.className = "var-group-label"; h.innerHTML = `<span>${esc(label)}</span><b>${String(count).padStart(2, "0")}</b>`; cont.append(h);
    };
    addGroup(g.id === "pid" ? "Variables y estados" : "Señales del ciclo", signals.length);
    for (const v of signals) {
      const b = document.createElement("button"); b.type = "button"; b.className = "var-row"; b.dataset.var = v.id; b.style.setProperty("--c", v.color);
      b.title = `${v.symbol} · ${v.name}`;
      b.innerHTML = `<div class="var-top"><span class="var-symbol">${esc(v.symbol)}</span><span class="var-value">—</span></div><div class="var-bottom"><span class="var-name">${esc(v.name)}</span><span class="var-event">EN ESPERA</span></div>`;
      cont.append(b); v._el = b;
    }
    addGroup(g.id === "arranque" ? "Umbrales y configuración" : "Parámetros y constantes", params.length);
    for (const v of params) {
      const b = document.createElement("button"); b.type = "button"; b.className = "var-row is-const"; b.dataset.var = v.id; b.style.setProperty("--c", v.color);
      b.title = `${v.symbol} · ${v.name}: ${v.value}`; b.setAttribute("aria-label", `${v.name}: ${v.value}`);
      b.innerHTML = `<span class="var-symbol">${esc(v.symbol)}</span><span class="var-value">${esc(v.value)}</span>`;
      cont.append(b); v._el = b;
    }
  }

  function estiloTarjeta(el, color) { el.style.setProperty("--c", color); el.style.setProperty("--color", color); }
  function renderInspector() {
    const g = state.graph, box = $("inspector-body"), sel = state.selected;
    if (!sel) { box.innerHTML = '<p class="ins-lead">Selecciona un nodo, una variable o un electrón.</p>'; return; }
    if (sel.type === "electron") {
      const e = g._edges.find((x) => x.id === sel.id);
      if (!e) return;
      const a = g._byId[e.from], b = g._byId[e.to], p = e.payload, shape = g._shape[e.id];
      box.innerHTML = `
        <div class="ins-kicker"><span class="kind-pill" style="--c:${e.color}">ELECTRÓN · ${esc(e.id)}</span><span class="state-pill pending" data-live="token-status">EN ESPERA</span></div>
        <div class="electron-hero" style="--c:${e.color}">
          <div class="electron-shape-big" data-live="token-shape"></div>
          <div><div class="hero-hint">IDENTIDAD DE SESIÓN</div><div class="ins-title mono">${esc(e.id)}</div><div class="route-line"><span>${esc(a.title)}</span><b>→</b><span>${esc(b.title)}</span></div></div>
        </div>
        <div class="ride-progress" style="--c:${e.color}">
          <div class="ride-labels"><span>RECORRIDO DEL TRAMO</span><b data-live="token-progress">0%</b></div>
          <div class="ride-track"><i data-live="token-bar"></i></div>
          <div class="ride-meta"><span>Vuelo <b data-live="token-elapsed">0 ms</b></span><span>de <b>${Math.round(e.duration * 1000)} ms</b></span><span>Forma <b>${esc(shape.forma)}</b></span></div>
        </div>
        <div class="payload-card" style="--c:${e.color}">
          <div class="payload-kicker"><span>CARGA ÚTIL · ${esc(p.symbol)}</span><span>${esc(p.kind)}</span></div>
          <div class="payload-value${p.value.length > 17 ? " long" : ""}" data-live="token-value">${esc(p.value)}</div>
          <div class="payload-symbol">${esc(p.meaning)}</div>
          ${p.equation ? `<div class="payload-equation">${esc(p.equation)}</div>` : ""}
        </div>
        <div class="meta-grid">
          <div class="meta-cell"><span>ORIGEN</span><b>${esc(a.title)}</b></div>
          <div class="meta-cell"><span>DESTINO</span><b>${esc(b.title)}</b></div>
          <div class="meta-cell"><span>FORMA · IDENTIDAD</span><b>${esc(shape.forma)}</b></div>
          <div class="meta-cell"><span>COLOR · TRAMO</span><b>${esc(e.color)}</b></div>
        </div>
        <div class="ins-section" style="--c:${e.color}"><div class="ins-section-title">PAQUETE EN EL CABLE</div><pre class="packet-json">${esc(JSON.stringify(p.raw, null, 2))}</pre></div>
        <div class="trace-foot">Un electrón = una transferencia entre dos nodos. Su valor es el dato exacto que viaja por esa conexión en esta muestra; no es una medida del tiempo de cómputo real.</div>`;
      e._token.querySelector(".token-orbit")?.setAttribute("stroke", e.color);
      actualizarInspector();
      return;
    }
    if (sel.type === "node") {
      const n = g._byId[sel.id];
      if (!n) return;
      const assigns = (n.assigns || []).map((id) => { const v = g._variables[id]; return v ? `<button type="button" class="var-link" data-select-var="${esc(id)}">${esc(v.symbol)}</button>` : ""; }).join("");
      const layers = (n.inside || []).map((d, i) => `<details class="layer"${i === 0 ? " open" : ""}><summary>${esc(d.title)}</summary><div class="layer-body">${esc(d.text)}</div></details>`).join("");
      box.innerHTML = `
        <div class="ins-kicker" style="--c:${n.color}"><span class="kind-pill">${esc(n.tag)}</span><span class="state-pill pending" data-live="node-status">EN ESPERA</span></div>
        <h3 class="ins-title">${esc(n.title)}</h3>
        ${n.formula ? `<p class="ins-subtitle">${esc(String(n.formula).replace(/\n/g, "  ·  "))}</p>` : ""}
        <p class="ins-lead">${esc(n.simple)}</p>
        ${n.equation ? `<div class="ins-section" style="--c:${n.color}"><div class="ins-section-title">LECTURA ALGEBRAICA</div><div class="equation">${esc(n.equation)}</div></div>` : ""}
        <div class="ins-section"><div class="ins-section-title">QUÉ HACE EXACTAMENTE</div><p class="ins-copy">${esc(n.technical)}</p></div>
        <div class="io-grid">
          <div class="io-box"><div class="io-title">RECIBE</div><ul>${(n.inputs || []).length ? n.inputs.map((x) => `<li>${esc(x)}</li>`).join("") : "<li>—</li>"}</ul></div>
          <div class="io-box"><div class="io-title">PRODUCE</div><ul>${(n.outputs || []).length ? n.outputs.map((x) => `<li>${esc(x)}</li>`).join("") : "<li>—</li>"}</ul></div>
        </div>
        ${assigns ? `<div class="assign-box"><span>ASIGNA</span>${assigns}</div>` : ""}
        ${stringsDormant(n) ? `<div class="verdict">Esta rama no forma parte de la traza registrada. Se dibuja para que la decisión y su salida de seguridad sean visibles, pero no recibe electrones en esta grabación.</div>` : ""}
        ${layers ? `<div class="layers">${layers}</div>` : ""}
        ${n.open ? `<button type="button" class="open-node" data-open-graph="${esc(n.open)}"><span>${esc(n.open_label || "Abrir este bloque por dentro")}</span><b>→</b></button>` : ""}`;
      actualizarInspector();
      return;
    }
    if (sel.type === "variable") {
      const v = g._variables[sel.id];
      if (!v) return;
      const origin = v.origin && g._byId[v.origin] ? g._byId[v.origin] : null;
      const consumers = (v.consumers || []).map((id) => { const n = g._byId[id]; return n ? `<button type="button" class="mini-link" data-select-node="${esc(id)}">${esc(n.title)}</button>` : ""; }).join("");
      const layers = (v.inside || []).map((d) => `<details class="layer"><summary>${esc(d.title)}</summary><div class="layer-body">${esc(d.text)}</div></details>`).join("");
      box.innerHTML = `
        <div class="ins-kicker" style="--c:${v.color}"><span class="kind-pill">VARIABLE · ${esc(v.kind)}</span><span class="state-pill pending" data-live="var-status">EN ESPERA</span></div>
        <div class="var-hero" style="--c:${v.color}">
          <div class="var-big-symbol">${esc(v.symbol)}</div>
          <div><div class="var-big-value" data-live="var-big-value">${esc(v.value)}</div><div class="var-big-name">${esc(v.name)}</div></div>
        </div>
        <p class="ins-lead">${esc(v.simple)}</p>
        <div class="ins-section" style="--c:${v.color}"><div class="ins-section-title">DEFINICIÓN Y VALOR</div><div class="equation">${esc(v.equation)}</div></div>
        <div class="ins-section"><div class="ins-section-title">LECTURA TÉCNICA</div><p class="ins-copy">${esc(v.technical)}</p></div>
        <div class="meta-grid">
          <div class="meta-cell"><span>SE CREA / ACTUALIZA EN</span>${origin ? `<button type="button" class="mini-link" data-select-node="${esc(origin.id)}">${esc(origin.title)} →</button>` : `<b>${v.group === "param" ? "Configuración fija" : "Estado de entrada / ciclo anterior"}</b>`}</div>
          <div class="meta-cell"><span>SE CONSUME EN</span><div class="click-list">${consumers || '<span class="empty-inline">Salida del tramo</span>'}</div></div>
        </div>
        <div class="ins-section"><div class="ins-section-title">REPRESENTACIÓN DEL DATO</div><pre class="packet-json">${esc(JSON.stringify(v.raw, null, 2))}</pre></div>
        ${layers ? `<div class="layers">${layers}</div>` : ""}
        ${v.open ? `<button type="button" class="open-node" data-open-graph="${esc(v.open)}"><span>${esc(v.open_label || "Abrir por dentro")}</span><b>→</b></button>` : ""}`;
      actualizarInspector();
    }
  }
  function stringsDormant(n) { return !!n.dormant; }

  function actualizarInspector() {
    const g = state.graph, sel = state.selected; if (!sel) return;
    const t = state.t, box = $("inspector-body");
    const q = (name) => box.querySelector(`[data-live="${name}"]`);
    if (sel.type === "electron") {
      const e = g._edges.find((x) => x.id === sel.id); if (!e) return;
      const prog = clamp((t - e.start) / e.duration), flying = t >= e.start - EPS && t < e.end - EPS, done = t >= e.end - EPS;
      const st = q("token-status");
      if (st) { st.textContent = flying ? "EN VUELO" : done ? "COMPLETADO" : "EN ESPERA"; st.className = "state-pill " + (flying ? "live" : done ? "done" : "pending"); st.style.setProperty("--c", e.color); }
      const bar = q("token-bar"); if (bar) bar.style.width = (prog * 100).toFixed(1) + "%";
      const pr = q("token-progress"); if (pr) pr.textContent = Math.round(prog * 100) + "%";
      const el = q("token-elapsed"); if (el) el.textContent = Math.round(prog * e.duration * 1000) + " ms";
      const shape = q("token-shape");
      if (shape && !shape.dataset.ready) {
        shape.style.setProperty("--c", e.color);
        shape.append(iconoForma(e._indice, 10.7, e.color, false));
        shape.dataset.ready = "1";
      }
      const tok = q("token-value"); if (tok) tok.textContent = e.payload.value;
      return;
    }
    if (sel.type === "node") {
      const n = g._byId[sel.id]; if (!n) return;
      const st = q("node-status");
      if (st) {
        const future = t < n._ready - EPS, active = !future && t < n._finish - EPS;
        st.textContent = n.dormant ? "RAMA NO TOMADA" : future ? "EN ESPERA" : active ? "TRABAJANDO / EMITIENDO" : "COMPLETADO";
        st.className = "state-pill " + (n.dormant ? "pending" : active ? "live" : future ? "pending" : "done");
        st.style.setProperty("--c", n.color);
      }
      return;
    }
    if (sel.type === "variable") {
      const v = g._variables[sel.id]; if (!v) return;
      const ready = t >= v._availableAt - EPS, fresh = ready && isFresh(v), st = q("var-status"), val = q("var-big-value");
      if (val) val.textContent = ready ? v.value : "—";
      if (st) { st.textContent = !ready ? "EN ESPERA" : fresh ? "ASIGNADA AHORA" : v.event.toUpperCase(); st.className = "state-pill " + (!ready ? "pending" : fresh ? "live" : "done"); st.style.setProperty("--c", v.color); }
    }
  }
  function isFresh(v) { return !!v.origin && ["creada", "actualizada", "estimada", "calibrado"].includes(v.event) && state.t >= v._availableAt - EPS && state.t < v._availableAt + 0.62; }

  function actualizarEscena() {
    const g = state.graph; if (!g) return;
    const t = state.t, pct = g._total ? t / g._total : 0;
    $("timeline").value = Math.round(pct * 1000);
    $("timeline").style.setProperty("--p", (pct * 100).toFixed(2) + "%");
    $("clock").textContent = t.toFixed(2);
    const end = t >= g._total - EPS;
    $("btn-play").classList.toggle("is-paused", !state.playing);
    $("btn-play").setAttribute("aria-label", state.playing ? "Pausar" : "Reproducir");
    $("play-state").textContent = state.playing ? "EN CURSO" : end ? "RECORRIDO COMPLETO" : "EN PAUSA";
    for (const e of g._edges) {
      const prog = clamp((t - e.start) / e.duration), flying = t >= e.start - EPS && t < e.end - EPS, done = t >= e.end - EPS;
      e._flow.classList.toggle("in-flight", flying);
      e._flow.classList.toggle("done", done && !flying);
      e._label.classList.toggle("in-flight", flying);
      e._chip.classList.toggle("in-flight", flying);
      e._chip.classList.toggle("done", done && !flying);
      e._chip.classList.toggle("selected", state.selected?.type === "electron" && state.selected.id === e.id);
      if (flying) {
        const len = e._base.getTotalLength();
        const pt = e._base.getPointAtLength(len * prog);
        e._token.classList.add("in-flight");
        e._token.style.left = pt.x + "px"; e._token.style.top = pt.y + "px";
        e._token.style.setProperty("--c", e.color);
      } else e._token.classList.remove("in-flight");
      e._token.classList.toggle("selected", state.selected?.type === "electron" && state.selected.id === e.id);
    }
    for (const n of g.nodes) {
      const future = t < n._ready - EPS, active = !future && t < n._finish - EPS;
      n._el.classList.toggle("is-working", active && !n.dormant);
      n._el.classList.toggle("selected", state.selected?.type === "node" && state.selected.id === n.id);
      n._el.setAttribute("aria-pressed", state.selected?.type === "node" && state.selected.id === n.id ? "true" : "false");
      n._el.dataset.state = future ? "futuro" : active ? "activo" : "completado";
    }
    for (const v of g.variables) {
      const ready = t >= v._availableAt - EPS, fresh = ready && isFresh(v);
      v._el.classList.toggle("selected", state.selected?.type === "variable" && state.selected.id === v.id);
      if (v.group === "signal") {
        if (v._lastReady !== ready) {
          v._el.classList.toggle("pending", !ready);
          v._el.querySelector(".var-value").textContent = ready ? v.value : "—";
          v._el.querySelector(".var-event").textContent = ready ? v.event.toUpperCase() : "EN ESPERA";
          v._lastReady = ready;
        }
        v._el.classList.toggle("fresh", fresh);
      }
    }
    actualizarInspector();
  }

  function seleccionar(sel) {
    state.selected = sel;
    renderInspector();
    actualizarEscena();
  }
  function toast(text) {
    const t = $("toast"); t.textContent = text; t.classList.add("show"); clearTimeout(toast._t); toast._t = setTimeout(() => t.classList.remove("show"), 2200);
  }
  function cargarGrafo(id, { autoplay = true } = {}) {
    const g = DATOS.grafos[id] || DATOS.grafos[DATOS.orden[0]];
    state.graph = g; state.t = 0; state.playing = autoplay; state.speed = 1;
    state.selected = { ...g.default_select };
    document.querySelectorAll("#tabs .tab").forEach((b) => { const on = b.dataset.graph === g.id; b.classList.toggle("active", on); b.setAttribute("aria-selected", on ? "true" : "false"); });
    document.querySelectorAll("#speeds button").forEach((b) => b.classList.toggle("active", b.dataset.speed === "1"));
    $("duration").textContent = ` / ${g._total.toFixed(2)} s`;
    construirEscena(g);
    renderInspector();
    resetVista();
    state.lastTick = performance.now();
    if (location.hash !== "#" + g.id) history.replaceState(null, "", "#" + g.id);
    actualizarEscena();
  }
  function vistaAplicar() {
    const v = state.view; $("world").style.transform = `translate(${v.tx.toFixed(2)}px, ${v.ty.toFixed(2)}px) scale(${v.scale.toFixed(4)})`;
    $("zoom-fit").textContent = Math.round((v.scale / v.fit) * 100) + "%";
  }
  function resetVista() {
    const g = state.graph, el = $("viewport"), r = el.getBoundingClientRect(); if (!r.width || !r.height) return;
    const padX = 12, padY = 12;
    const fit = Math.max(0.25, Math.min((r.width - padX * 2) / g.width, (r.height - padY * 2) / g.height));
    state.view = { scale: fit, fit, tx: (r.width - g.width * fit) / 2, ty: (r.height - g.height * fit) / 2 };
    vistaAplicar();
  }
  function zoomEn(factor, cx, cy) {
    const v = state.view, el = $("viewport"), r = el.getBoundingClientRect(), x = cx ?? r.width / 2, y = cy ?? r.height / 2;
    const next = clamp(v.scale * factor, v.fit * 0.6, v.fit * 2.6);
    const wx = (x - v.tx) / v.scale, wy = (y - v.ty) / v.scale;
    v.scale = next; v.tx = x - wx * next; v.ty = y - wy * next; vistaAplicar();
  }

  function initUI() {
    const tabs = $("tabs");
    for (const id of DATOS.orden) {
      const g = DATOS.grafos[id], b = document.createElement("button");
      b.type = "button"; b.className = "tab"; b.dataset.graph = id; b.setAttribute("role", "tab"); b.setAttribute("aria-selected", "false");
      b.innerHTML = `<span class="tab-no">${esc(g.index)}</span><span>${esc(g.tab)}</span>`;
      b.title = g.title; tabs.append(b);
    }
    tabs.addEventListener("click", (ev) => { const b = ev.target.closest("[data-graph]"); if (b) cargarGrafo(b.dataset.graph); });
    $("nodes").addEventListener("click", (ev) => { const b = ev.target.closest("[data-node]"); if (b) seleccionar({ type: "node", id: b.dataset.node }); });
    $("tokens").addEventListener("click", (ev) => { const b = ev.target.closest("[data-electron]"); if (b) seleccionar({ type: "electron", id: b.dataset.electron }); });
    $("packet-rail").addEventListener("click", (ev) => { const b = ev.target.closest("[data-electron]"); if (b) seleccionar({ type: "electron", id: b.dataset.electron }); });
    $("variables").addEventListener("click", (ev) => { const b = ev.target.closest("[data-var]"); if (b) seleccionar({ type: "variable", id: b.dataset.var }); });
    $("inspector-body").addEventListener("click", (ev) => {
      const open = ev.target.closest("[data-open-graph]"); if (open) { cargarGrafo(open.dataset.openGraph); return; }
      const v = ev.target.closest("[data-select-var]"); if (v) { seleccionar({ type: "variable", id: v.dataset.selectVar }); return; }
      const n = ev.target.closest("[data-select-node]"); if (n) { seleccionar({ type: "node", id: n.dataset.selectNode }); return; }
    });
    $("btn-play").addEventListener("click", () => {
      if (state.t >= state.graph._total - EPS) state.t = 0;
      state.playing = !state.playing; state.lastTick = performance.now(); actualizarEscena();
    });
    $("btn-reset").addEventListener("click", () => { state.t = 0; state.lastTick = performance.now(); actualizarEscena(); });
    $("timeline").addEventListener("input", (ev) => {
      state.playing = false; state.t = (Number(ev.target.value) / 1000) * state.graph._total; state.lastTick = performance.now(); actualizarEscena();
    });
    $("speeds").addEventListener("click", (ev) => {
      const b = ev.target.closest("[data-speed]"); if (!b) return;
      state.speed = Number(b.dataset.speed);
      document.querySelectorAll("#speeds button").forEach((x) => x.classList.toggle("active", x === b));
    });
    $("zoom-in").addEventListener("click", () => zoomEn(1.18));
    $("zoom-out").addEventListener("click", () => zoomEn(1 / 1.18));
    $("zoom-fit").addEventListener("click", resetVista);
    const vp = $("viewport");
    vp.addEventListener("wheel", (ev) => { ev.preventDefault(); const r = vp.getBoundingClientRect(); zoomEn(ev.deltaY < 0 ? 1.1 : 1 / 1.1, ev.clientX - r.left, ev.clientY - r.top); }, { passive: false });
    let drag = null;
    vp.addEventListener("pointerdown", (ev) => {
      if (ev.button !== 0 || ev.target.closest(".zoom-tools,.electron-token,.node")) return;
      drag = { x: ev.clientX, y: ev.clientY, tx: state.view.tx, ty: state.view.ty, id: ev.pointerId };
      vp.classList.add("dragging"); try { vp.setPointerCapture(ev.pointerId); } catch (_) {}
    });
    vp.addEventListener("pointermove", (ev) => {
      if (!drag || ev.pointerId !== drag.id) return;
      state.view.tx = drag.tx + ev.clientX - drag.x; state.view.ty = drag.ty + ev.clientY - drag.y; vistaAplicar();
    });
    const finDrag = (ev) => { if (drag && ev.pointerId === drag.id) { drag = null; vp.classList.remove("dragging"); } };
    vp.addEventListener("pointerup", finDrag); vp.addEventListener("pointercancel", finDrag);
    window.addEventListener("resize", () => { if (state.graph) resetVista(); });
    window.addEventListener("keydown", (ev) => { if (ev.code === "Space" && !ev.ctrlKey && !ev.metaKey && !ev.altKey && ev.target === document.body) { ev.preventDefault(); $("btn-play").click(); } });
    const first = location.hash.replace("#", "");
    cargarGrafo(DATOS.grafos[first] ? first : DATOS.orden[0]);
  }

  function loop(now) {
    const g = state.graph;
    if (g) {
      if (state.playing) {
        const dt = Math.min(0.08, Math.max(0, (now - state.lastTick) / 1000));
        state.t += dt * state.speed;
        if (state.t >= g._total) { state.t = g._total; state.playing = false; }
        actualizarEscena();
      }
      state.lastTick = now;
    }
    requestAnimationFrame(loop);
  }
  // API pequeña y explícita para las auditorías de navegador y para depurar desde consola.
  window.Lab = {
    datos: DATOS,
    estado: state,
    irA(id, autoplay = false) { cargarGrafo(id, { autoplay }); return state.graph.id; },
    pausar() { state.playing = false; $("btn-play").classList.add("is-paused"); actualizarEscena(); },
    reproducir() { state.playing = true; state.lastTick = performance.now(); actualizarEscena(); },
    irATiempo(t) { state.t = clamp(Number(t), 0, state.graph._total); state.lastTick = performance.now(); actualizarEscena(); },
    seleccionar(tipo, id) { seleccionar({ type: tipo, id }); return estadoSeleccionActual(); },
    zoom(factor) { zoomEn(factor); return state.view.scale / state.view.fit; },
    reiniciarVista() { resetVista(); return state.view; },
  };
  function estadoSeleccionActual() { return state.selected ? `${state.selected.type}:${state.selected.id}` : null; }
  initUI();
  requestAnimationFrame(loop);
})();
