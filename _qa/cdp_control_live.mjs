// E2E: demo de flujos de control emitida EN VIVO, recibida por SSE y dibujada
// como electrones con formas, rutas y tipos (retorno, error, ramas, paralelo).
import { spawn } from "node:child_process";
import fs from "node:fs";
import net from "node:net";
import os from "node:os";
import path from "node:path";
import { once } from "node:events";

const root = path.resolve(import.meta.dirname, "..");
const chrome = "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe";
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const py = process.env.PYTHON || "python";
const liveDir = fs.mkdtempSync(path.join(os.tmpdir(), "mg-control-live-"));
const profile = path.join(os.tmpdir(), "mg-control-cdp-" + Date.now());
const rastro = path.join(liveDir, "vivo.jsonl");
const htmlTmp = path.join(liveDir, "index.html");
let server;
let chromeProc;
let appRun;
let ws;

const freePort = () => new Promise((resolve, reject) => {
  const s = net.createServer();
  s.once("error", reject);
  s.listen(0, "127.0.0.1", () => { const p = s.address().port; s.close(() => resolve(p)); });
});

try {
  const port = await freePort();
  server = spawn(py, [
    path.join(root, "magatagraph.py"), "servir", "--puerto", String(port),
    "--entrada", path.join(root, "ejemplos", "control", "sistema.md"),
    "--demo", path.join(root, "ejemplos", "control", "grabaciones", "vivo.jsonl"),
    "--vivo", rastro, "--salida", htmlTmp,
  ], { cwd: root, stdio: ["ignore", "pipe", "pipe"] });
  let serverLog = "";
  server.stdout.on("data", (d) => { serverLog += d; });
  server.stderr.on("data", (d) => { serverLog += d; });
  let ready = false;
  for (let i = 0; i < 100; i++) {
    try { const r = await fetch(`http://127.0.0.1:${port}/api/estado`); if (r.ok) { ready = true; break; } } catch (_) {}
    await sleep(100);
  }
  if (!ready) throw new Error("servidor no disponible: " + serverLog);

  const debugPort = await freePort();
  chromeProc = spawn(chrome, [
    "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run", "--disable-extensions",
    `--remote-debugging-port=${debugPort}`, `--user-data-dir=${profile}`, "--window-size=1440,900", "about:blank",
  ], { stdio: "ignore" });
  let tab;
  for (let i = 0; i < 80; i++) {
    try { const r = await fetch(`http://127.0.0.1:${debugPort}/json`); if (r.ok) { tab = (await r.json()).find((t) => t.type === "page"); if (tab) break; } } catch (_) {}
    await sleep(120);
  }
  if (!tab) throw new Error("pestaña CDP no disponible");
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
  const waitFor = async (expression, timeout = 10000, step = 20) => {
    const start = Date.now();
    while (Date.now() - start < timeout) {
      if (await evaluate(expression)) return true;
      await sleep(step);
    }
    throw new Error("waitFor agotado: " + expression);
  };

  await send("Page.enable");
  await send("Runtime.enable");
  await send("Emulation.setDeviceMetricsOverride", { width: 1440, height: 900, deviceScaleFactor: 1, mobile: false });
  await send("Page.navigate", { url: `http://127.0.0.1:${port}/` });
  await waitFor("document.querySelectorAll('.ficha').length === 14 && document.querySelectorAll('.edge').length === 18", 8000);
  const before = await evaluate(`({mode:document.getElementById('modo-texto').textContent, fichas:document.querySelectorAll('.ficha').length, tipos:Object.fromEntries([...document.querySelectorAll('.edge')].map(e=>[e.dataset.tipo,e.classList.contains('sin-flecha')]))})`);
  console.log("ANTES", JSON.stringify(before));
  if (before.mode !== "GRABACIÓN" || before.fichas !== 14) throw new Error("estado inicial inesperado");

  // Muestreador dentro de la página: comprueba que el vivo también usa los
  // siete tipos de electrón y que hay hasta dos vuelos de hijos en paralelo.
  await evaluate(`(() => {
    window.__muestra = {maxTokens:0, maxActivos:0, maxChips:0, tipos:{}, vistos:{}, errores:0, maxNodos:0};
    window.__muestraTimer = setInterval(() => {
      const m = window.__muestra;
      const tokens = document.querySelectorAll('.token');
      const activos = document.querySelectorAll('.edge.is-active');
      m.maxTokens = Math.max(m.maxTokens, tokens.length);
      m.maxActivos = Math.max(m.maxActivos, activos.length);
      m.maxNodos = Math.max(m.maxNodos, document.querySelectorAll('.ficha.is-active').length);
      m.maxChips = Math.max(m.maxChips, document.querySelectorAll('.electron-chip').length);
      for (const e of activos) { const t = e.dataset.tipo; m.tipos[t] = (m.tipos[t] || 0) + 1; }
      for (const t of tokens) { m.vistos[t.dataset.electron] = true; if (t.classList.contains('error')) m.errores++; }
    }, 12);
  })()`);

  appRun = spawn(py, [path.join(root, "ejemplos", "control", "app.py"), "--traza", rastro, "--sin-grafico"], { cwd: root, stdio: ["ignore", "pipe", "pipe"] });
  let appOut = "";
  appRun.stdout.on("data", (d) => { appOut += d; });
  appRun.stderr.on("data", (d) => { appOut += d; });
  await waitFor("document.getElementById('modo-texto').textContent === 'EN VIVO'", 5000, 15);
  await waitFor("document.querySelectorAll('.electron-chip').length >= 4", 3000, 15);
  const first = await evaluate(`({tokens:document.querySelectorAll('.token').length, chips:[...document.querySelectorAll('.electron-chip')].map(c=>c.dataset.electron), activos:[...document.querySelectorAll('.ficha.is-active')].map(n=>n.dataset.id)})`);
  console.log("PRIMEROS", JSON.stringify(first));
  if (!first.chips.length) throw new Error("no nacieron electrones en vivo");

  // Seleccionar directamente el electrón rojo de error mientras viaja.
  await waitFor("Boolean(document.querySelector('.token.error'))", 16000, 8);
  const caught = await evaluate(`(() => { const t = document.querySelector('.token.error'); const id=t.dataset.electron; t.dispatchEvent(new MouseEvent('click',{bubbles:true})); return id; })()`);
  await waitFor("document.querySelector('.electron-badge')?.textContent.trim() === 'EN VUELO' && Boolean(document.querySelector('.electron-id'))", 1200, 10);
  const inspector = await evaluate(`({id:document.querySelector('.electron-id')?.textContent, badge:document.querySelector('.electron-badge')?.textContent.trim(), resumen:document.querySelector('.electron-resumen')?.textContent, ruta:document.querySelector('.electron-ruta')?.textContent})`);
  console.log("ERROR_EN_VUELO", caught, JSON.stringify(inspector));
  if (inspector.id !== caught || inspector.badge !== "EN VUELO") throw new Error("el inspector no seleccionó el electrón de error en vuelo");
  const snap = await send("Page.captureScreenshot", { format: "png" });
  const preview = path.join(root, "previews", "magatagraph-control-en-vivo.png");
  fs.writeFileSync(preview, Buffer.from(snap.data, "base64"));
  console.log("captura", path.basename(preview), fs.statSync(preview).size);

  await once(appRun, "exit");
  if (appRun.exitCode !== 0) throw new Error("app.py terminó con " + appRun.exitCode + ": " + appOut);
  await sleep(1800);
  const muestras = await evaluate(`(() => { clearInterval(window.__muestraTimer); const m=window.__muestra; return {...m, vistos:Object.keys(m.vistos).length}; })()`);
  console.log("MUESTRAS", JSON.stringify(muestras));
  const after = await evaluate(`({mode:document.getElementById('modo-texto').textContent, activos:document.querySelectorAll('.ficha.is-active').length, tokens:document.querySelectorAll('.token').length, chips:document.querySelectorAll('.electron-chip').length, badge:document.querySelector('.electron-badge')?.textContent.trim(), id:document.querySelector('.electron-id')?.textContent})`);
  console.log("DESPUÉS_ELECTRÓN", JSON.stringify(after));
  const required = ["rama", "retorno", "bucle", "recursion", "llamada", "error", "paralelo"];
  const missing = required.filter((t) => !muestras.tipos[t]);
  if (missing.length) throw new Error("tipos de electrón ausentes en vivo: " + missing.join(", "));
  if (muestras.maxTokens < 2 || muestras.errores < 1) throw new Error("no se observaron electrones concurrentes o de error");
  if (muestras.vistos !== 30 || muestras.maxChips !== 30) throw new Error("no se registraron los treinta electrones en vivo");
  if (after.mode !== "EN VIVO" || after.activos !== 0 || after.tokens !== 0 || after.chips !== 30) throw new Error("el estado vivo no terminó limpio");
  if (after.id !== caught || after.badge !== "ERROR") throw new Error("el inspector no marcó como error el electrón seleccionado al llegar a su destino");
  // Al cerrar el inspector de electrón y elegir un bloque, el registro debe
  // contener las últimas ejecuciones reales y contabilizar el error.
  await evaluate(`document.querySelector('.ficha[data-id="error.riesgo"]').dispatchEvent(new MouseEvent('click',{bubbles:true}))`);
  await waitFor(`document.querySelectorAll('.reg-item').length >= 1 && document.querySelector('[data-metrica="errores"] b')?.textContent === '1'`, 2500, 30);
  const panelFinal = await evaluate(`({logs:document.querySelectorAll('.reg-item').length, errores:document.querySelector('[data-metrica="errores"] b')?.textContent, filaError:Boolean(document.querySelector('.reg-item.error'))})`);
  console.log("PANEL_FINAL", JSON.stringify(panelFinal));
  if (panelFinal.errores !== "1" || !panelFinal.filaError) throw new Error("el panel del bloque no refleja la excepción real");
  console.log("SALIDA_APP", appOut.trim().split(/\r?\n/).filter(Boolean).slice(-4).join(" | "));
  console.log("ERRORES_JS", JSON.stringify(errors));
  if (errors.length) throw new Error("errores JavaScript en consola");
  console.log("CONTROL_LIVE_OK");
} finally {
  try { if (appRun && appRun.exitCode === null) appRun.kill(); } catch (_) {}
  try { if (ws) ws.close(); } catch (_) {}
  try { if (chromeProc) chromeProc.kill(); } catch (_) {}
  try { if (server) server.kill(); } catch (_) {}
  await sleep(350);
  for (const p of [profile, liveDir]) {
    try { fs.rmSync(p, { recursive: true, force: true }); } catch (_) {}
  }
}
