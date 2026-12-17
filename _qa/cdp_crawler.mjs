// Prototipo MagataGraph: crawler real sobre sitio local, grafo construido y electrones inspeccionables.
import { spawn } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { pathToFileURL } from "node:url";

const root = path.resolve(import.meta.dirname, "..");
const chrome = "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe";
const port = 9344;
const profile = path.join(os.tmpdir(), "magatagraph-crawler-" + Date.now());
const proc = spawn(chrome, [
  "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run", "--disable-extensions",
  `--remote-debugging-port=${port}`, `--user-data-dir=${profile}`, "--window-size=1440,900", "about:blank",
], { stdio: "ignore" });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
async function json(url) {
  for (let i = 0; i < 70; i++) {
    try { const r = await fetch(url); if (r.ok) return r.json(); } catch (_) {}
    await sleep(150);
  }
  throw new Error("CDP endpoint unavailable");
}
const check = (ok, message) => { if (!ok) throw new Error("ASSERT: " + message); };
let ws;
try {
  const tabs = await json(`http://127.0.0.1:${port}/json`);
  const tab = tabs.find((t) => t.type === "page");
  ws = new WebSocket(tab.webSocketDebuggerUrl);
  await new Promise((resolve, reject) => { ws.onopen = resolve; ws.onerror = reject; });
  let nextId = 0;
  const pending = new Map();
  const errors = [];
  ws.onmessage = (event) => {
    const msg = JSON.parse(event.data);
    if (msg.id && pending.has(msg.id)) {
      const { resolve, reject } = pending.get(msg.id);
      pending.delete(msg.id);
      if (msg.error) reject(new Error(JSON.stringify(msg.error))); else resolve(msg.result);
    } else if (msg.method === "Runtime.exceptionThrown") {
      errors.push(msg.params.exceptionDetails.exception?.description || msg.params.exceptionDetails.text);
    } else if (msg.method === "Runtime.consoleAPICalled" && msg.params.type === "error") {
      errors.push(msg.params.args.map((a) => a.value || a.description).join(" "));
    }
  };
  const send = (method, params = {}) => new Promise((resolve, reject) => {
    const id = ++nextId;
    pending.set(id, { resolve, reject });
    ws.send(JSON.stringify({ id, method, params }));
  });
  const evaluate = async (expression) => {
    const r = await send("Runtime.evaluate", { expression, returnByValue: true, awaitPromise: true });
    if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description || r.exceptionDetails.text);
    return r.result.value;
  };
  const waitFor = async (expression, timeout = 8000) => {
    const start = Date.now();
    while (Date.now() - start < timeout) {
      if (await evaluate(expression)) return true;
      await sleep(40);
    }
    throw new Error("waitFor timeout: " + expression);
  };
  const shot = async (name) => {
    const r = await send("Page.captureScreenshot", { format: "png" });
    const target = path.join(root, "previews", name);
    fs.writeFileSync(target, Buffer.from(r.data, "base64"));
    console.log("screenshot", name, fs.statSync(target).size);
  };
  await send("Page.enable");
  await send("Runtime.enable");
  await send("Emulation.setDeviceMetricsOverride", { width: 1440, height: 900, deviceScaleFactor: 1, mobile: false });
  const page = pathToFileURL(path.join(root, "ejemplos", "crawler", "dist", "index.html")).href;
  await send("Page.navigate", { url: page });
  await waitFor("document.querySelectorAll('.ficha').length === 7");
  await sleep(500);
  console.log("PRECHECK", JSON.stringify(await evaluate("({nodes:document.querySelectorAll('.ficha').length, chips:document.querySelectorAll('.electron-chip').length, tokens:document.querySelectorAll('.token').length, edges:document.querySelectorAll('.edge').length, title:document.title})")));
  if (errors.length) console.log("EARLY_ERRORS", JSON.stringify(errors));
  const overview = await evaluate(`(() => {
    const tray = document.getElementById('bandeja-electrones').getBoundingClientRect();
    const nodes = [...document.querySelectorAll('.ficha')].map(n => n.getBoundingClientRect());
    return {
      title: document.title,
      brand: document.querySelector('.marca-nombre')?.textContent || document.body.innerText.includes('MagataGraph'),
      nodes: nodes.length,
      edges: document.querySelectorAll('.edge').length,
      chips: [...document.querySelectorAll('.electron-chip')].map(c => c.dataset.electron),
      trayRows: new Set([...document.querySelectorAll('.electron-chip')].map(c => Math.round(c.getBoundingClientRect().top))).size,
      trayBottom: Math.round(tray.bottom),
      trayRight: Math.round(tray.right),
      minNodeTop: Math.round(Math.min(...nodes.map(n => n.top))),
      minNodeLeft: Math.round(Math.min(...nodes.map(n => n.left))),
      inspectorOverflow: (() => { const r = document.getElementById('inspector'); return r.scrollHeight - r.clientHeight; })(),
      header: document.querySelector('.rail h1')?.textContent,
      client: [window.innerWidth, window.innerHeight],
    };
  })()`);
  console.log("OVERVIEW", JSON.stringify(overview));
  check(overview.title.includes("MagataGraph"), "el título de la página debe usar MagataGraph");
  check(overview.brand === true || String(overview.brand).includes("MagataGraph"), "la cabecera debe mostrar MagataGraph");
  check(overview.nodes === 7 && overview.edges === 6, "el crawl debe producir 7 bloques y 6 flujos");
  check(overview.chips.length === 30 && overview.chips[0] === "E-001" && overview.chips[29] === "E-030", "debe haber 30 electrones E-001…E-030, uno por cada llamada hija");
  check(overview.header === "Crawler bajo control", "la portada debe corresponder al crawler");

  // Pausa y elige un instante en el que E-009 (fetch real de /noticias) está en vuelo.
  await evaluate("document.getElementById('reset').click(); document.getElementById('play').click();");
  await sleep(90);
  const setMs = async (ms) => {
    await evaluate(`(() => { const t = document.getElementById('timeline'); const total = parseFloat(document.getElementById('total').textContent) * 1000; t.value = String(Math.round(${ms} / total * 1000)); t.dispatchEvent(new Event('input', { bubbles: true })); })()`);
    await sleep(220);
  };
  await setMs(1530);
  const flight = await evaluate(`(() => {
    const tokens = [...document.querySelectorAll('.token')];
    const g = document.querySelector('.token[data-electron="E-009"]');
    const ficha = document.querySelector('.ficha[data-id="red.fetch"]');
    return {
      tokens: tokens.map(t => t.dataset.electron),
      exists: !!g,
      color: g?.querySelector('.forma-electron') ? getComputedStyle(g.querySelector('.forma-electron')).fill : null,
      targetColor: ficha ? getComputedStyle(ficha).getPropertyValue('--acento').trim() : null,
      aria: g?.getAttribute('aria-label'),
      activeChips: [...document.querySelectorAll('.electron-chip.is-active')].map(c => c.dataset.electron),
      contador: document.getElementById('electron-conteo').textContent,
    };
  })()`);
  console.log("FLIGHT", JSON.stringify(flight));
  check(flight.exists, "E-009 debe existir y estar en vuelo en el instante elegido");
  check(flight.aria.includes("E-009") && flight.aria.includes("Hacer fetch HTTP"), "la etiqueta de E-009 debe identificar destino fetch");
  check(flight.activeChips.includes("E-009"), "el chip de E-009 debe estar activo");
  await evaluate("document.querySelector('.token[data-electron=\"E-009\"]').dispatchEvent(new MouseEvent('click', { bubbles: true }))");
  await sleep(260);
  const readInspector = async () => evaluate(`(() => ({
    id: document.querySelector('.electron-id')?.textContent,
    badge: document.querySelector('.electron-badge')?.textContent.trim(),
    ruta: document.querySelector('.electron-ruta-hoy')?.textContent.replace(/\\s+/g, " ").trim(),
    resumen: document.querySelector('.electron-resumen')?.textContent,
    width: Math.round(parseFloat(document.querySelector('.electron-barra')?.style.width || "0")),
    chipSelected: document.querySelector('.electron-chip.seleccionado')?.dataset.electron,
    inspectorOverflow: (() => { const r = document.getElementById('inspector'); return r.scrollHeight - r.clientHeight; })(),
  }))()`);
  const during = await readInspector();
  console.log("DURING", JSON.stringify(during));
  check(during.id === "E-009" && during.badge === "EN VUELO", "el inspector debe mostrar E-009 EN VUELO");
  check(during.ruta.includes("Procesar página") && during.ruta.includes("Hacer fetch HTTP"), "el recorrido debe ser Procesar página → Hacer fetch HTTP");
  check(during.chipSelected === "E-009" && during.width > 1 && during.width < 100, "el chip debe quedar seleccionado y la barra entre 0 y 100%");
  check(during.inspectorOverflow <= 2, "el inspector del electrón debe caber a 1440×900");
  await shot("magatagraph-crawler.png");
  await setMs(2200);
  const done = await readInspector();
  console.log("DONE", JSON.stringify(done));
  check(done.id === "E-009" && done.badge === "COMPLETADO" && done.width === 100, "E-009 debe conservar el inspector y figurar completado");
  check(done.resumen.includes("Recorrido completo") && done.resumen.includes("Hacer fetch HTTP"), "el resumen final debe mostrar el recorrido completo");
  await shot("magatagraph-crawler-completado.png");
  console.log("ERRORS", JSON.stringify(errors));
  check(errors.length === 0, "sin errores de consola");
  console.log("CRAWLER_OK");
} finally {
  try { if (ws) ws.close(); } catch (_) {}
  try { proc.kill(); } catch (_) {}
  await sleep(250);
  try { fs.rmSync(profile, { recursive: true, force: true }); } catch (_) {}
}
