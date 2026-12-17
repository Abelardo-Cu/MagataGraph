import { spawn } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { pathToFileURL } from "node:url";

const root = path.resolve(import.meta.dirname, "..");
const chrome = "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe";
const port = 9341;
const profile = path.join(os.tmpdir(), "mv-cdp-" + Date.now());
const proc = spawn(chrome, [
  "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run", "--disable-extensions",
  `--remote-debugging-port=${port}`, `--user-data-dir=${profile}`, "--window-size=1440,900", "about:blank",
], { stdio: "ignore" });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
async function json(url, options) {
  for (let i = 0; i < 70; i++) {
    try { const r = await fetch(url, options); if (r.ok) return r.json(); } catch (_) {}
    await sleep(150);
  }
  throw new Error("CDP endpoint unavailable: " + url);
}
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
  const shot = async (name) => {
    const r = await send("Page.captureScreenshot", { format: "png" });
    const target = path.join(root, "previews", name);
    fs.writeFileSync(target, Buffer.from(r.data, "base64"));
    console.log("screenshot", name, fs.statSync(target).size);
  };
  const waitFor = async (expression, timeout = 7000) => {
    const start = Date.now();
    while (Date.now() - start < timeout) {
      if (await evaluate(expression)) return true;
      await sleep(40);
    }
    throw new Error("waitFor timeout: " + expression);
  };
  await send("Page.enable");
  await send("Runtime.enable");
  await send("Emulation.setDeviceMetricsOverride", { width: 1440, height: 900, deviceScaleFactor: 1, mobile: false });
  const url = pathToFileURL(path.join(root, "dist", "index.html")).href;
  await send("Page.navigate", { url });
  await waitFor("document.querySelectorAll('.ficha').length === 7 && document.querySelectorAll('.edge').length === 8");
  await waitFor("document.querySelectorAll('.token').length > 0", 4000);
  await sleep(140);
  await shot("mapa-en-movimiento.png");

  const resumen = await evaluate(`(() => ({
    title: document.title, mode: document.getElementById('modo-texto').textContent,
    nodes: document.querySelectorAll('.ficha').length, edges: document.querySelectorAll('.edge').length,
    labels: document.querySelectorAll('.edge-label').length, tokens: document.querySelectorAll('.token').length,
    active: [...document.querySelectorAll('.ficha.is-active')].map(n => n.dataset.id),
    selected: document.querySelector('.ficha.is-selected')?.dataset.id,
    clock: document.getElementById('clock').textContent, total: document.getElementById('total').textContent,
    rail: (() => { const r = document.querySelector('.rail'); return [r.clientHeight, r.scrollHeight]; })(),
    titleBox: (() => { const r = document.querySelector('.rail h1').getBoundingClientRect(); return [Math.round(r.width), Math.round(r.height)]; })(),
    inspector: (() => { const r = document.getElementById('inspector'); return [r.clientHeight, r.scrollHeight]; })()
  }))()`);
  console.log("STATE", JSON.stringify(resumen));
  if (resumen.nodes !== 7 || resumen.edges !== 8 || resumen.labels !== 8 || resumen.selected !== "pedido.recibir") throw new Error("bad initial structure");

  // Seleccionar otro bloque mediante el árbol real del SVG
  await evaluate("document.querySelector('.ficha[data-id=\"pago.autorizar\"]').dispatchEvent(new MouseEvent('click', {bubbles:true}))");
  await sleep(170);
  let selected = await evaluate(`({ sel: document.querySelector('.ficha.is-selected')?.dataset.id, name: document.querySelector('.insp-nombre').textContent, role: document.querySelector('.insp-rol').textContent, source: document.querySelector('.fuente code')?.textContent, conns: document.querySelectorAll('.conexion').length, rowSel: document.querySelector('.block-item.seleccionado')?.dataset.id })`);
  console.log("SELECT", JSON.stringify(selected));
  if (selected.sel !== "pago.autorizar" || selected.name !== "Autorizar pago" || selected.conns !== 3) throw new Error("select node failed");
  await shot("mapa-inspector-pago.png");

  // Navegar por una conexión del inspector
  const conectados = await evaluate("[...document.querySelectorAll('.conexion')].map(b => b.querySelector('b').textContent)");
  console.log("CONNECTIONS", JSON.stringify(conectados));
  await evaluate("document.querySelector('.conexion').click()");
  await sleep(80);
  const afterConn = await evaluate(`({ sel: document.querySelector('.ficha.is-selected')?.dataset.id, name: document.querySelector('.insp-nombre').textContent })`);
  console.log("CONNECTION_CLICK", JSON.stringify(afterConn));
  if (afterConn.name !== "Validar carrito") throw new Error("connection click failed");

  // Pausar / reanudar / barra / velocidad / reiniciar
  await evaluate("document.getElementById('play').click()");
  const clock1 = await evaluate("document.getElementById('clock').textContent");
  await sleep(280);
  const clock2 = await evaluate("document.getElementById('clock').textContent");
  const pauseLabel = await evaluate("document.getElementById('play').getAttribute('aria-label')");
  console.log("PAUSE", clock1, clock2, pauseLabel);
  if (clock1 !== clock2 || !pauseLabel.includes("Reanudar")) throw new Error("pause failed");
  await evaluate("document.getElementById('play').click()");
  await sleep(250);
  const clock3 = await evaluate("document.getElementById('clock').textContent");
  if (clock3 === clock2) throw new Error("resume failed");
  await evaluate("var t=document.getElementById('timeline'); t.value=650; t.dispatchEvent(new Event('input',{bubbles:true}))");
  await sleep(100);
  const scrub = await evaluate(`({clock:document.getElementById('clock').textContent, label:document.getElementById('play').getAttribute('aria-label'), progress:document.getElementById('timeline').style.getPropertyValue('--progreso'), done:[...document.querySelectorAll('.ficha.is-done')].length, log:document.querySelectorAll('.reg-item').length})`);
  console.log("SCRUB", JSON.stringify(scrub));
  if (!scrub.label.includes("Reanudar") || scrub.log < 3) throw new Error("scrub failed");
  await evaluate("document.querySelector('.speeds button[data-speed=\"4\"]').click(); document.getElementById('play').click()");
  await sleep(260);
  const fastClock = await evaluate("document.getElementById('clock').textContent");
  console.log("FAST", fastClock);
  await evaluate("document.getElementById('reset').click()");
  await sleep(120);
  const reset = await evaluate(`({clock:document.getElementById('clock').textContent,label:document.getElementById('play').getAttribute('aria-label'),activeSpeed:document.querySelector('.speeds button.activo').dataset.speed,customSpeed:document.getElementById('velocidad').value})`);
  console.log("RESET", JSON.stringify(reset));
  if (!reset.label.includes("Pausar") || reset.activeSpeed !== "4" || reset.customSpeed !== "4") throw new Error("reset failed");

  // Zoom y centrar
  await evaluate("document.getElementById('zoom-in').click()");
  const zoom1 = await evaluate("document.getElementById('zoom-valor').textContent");
  await evaluate("document.getElementById('zoom-fit').click()");
  const zoom2 = await evaluate("document.getElementById('zoom-valor').textContent");
  console.log("ZOOM", zoom1, zoom2);
  if (zoom1 === "100%" || zoom2 !== "100%") throw new Error("zoom failed");

  // El token debe llegar antes de encender el bloque de destino.
  const sync = await evaluate(`(async () => {
    const datos = JSON.parse(document.getElementById('datos').textContent);
    const spans = datos.demo.filter(s => typeof s.inicio === 'number' && typeof s.fin === 'number');
    const t0 = Math.min(...spans.map(s => s.inicio));
    const dur = Math.max(500, Math.max(...spans.map(s => s.fin)) - t0 + 850);
    const timeline = document.getElementById('timeline');
    const esperar = () => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
    const casos = [];
    for (const [ms, activos, aristas] of [
      [20, ['pedido.recibir'], ['pedido.recibir>pedido.validar']],
      [40, ['pedido.recibir'], ['pedido.recibir>pedido.validar']],
      [50, ['pedido.validar'], ['pedido.validar>pago.autorizar']],
      [150, ['pedido.validar'], ['pedido.validar>pago.autorizar']],
      [160, ['pago.autorizar'], ['pago.autorizar>inventario.reservar']],
      [510, ['pago.autorizar'], ['pago.autorizar>inventario.reservar']],
      [520, ['inventario.reservar'], ['inventario.reservar>pedido.confirmar']],
      [720, ['inventario.reservar'], ['inventario.reservar>pedido.confirmar']],
      [730, ['pedido.confirmar'], ['pedido.confirmar>cliente.notificar']],
      [830, ['cliente.notificar'], []],
      [980, [], []],
      [1301, ['pedido.rechazar'], ['pedido.rechazar>cliente.notificar']],
      [1380, ['cliente.notificar'], []]
    ]) {
      timeline.value = String(Math.round(ms / dur * 1000));
      timeline.dispatchEvent(new Event('input', { bubbles: true }));
      await esperar();
      casos.push({
        ms, clock: document.getElementById('clock').textContent,
        active: [...document.querySelectorAll('.ficha.is-active')].map(n => n.dataset.id).sort(),
        edges: [...document.querySelectorAll('.edge.is-active')].map(n => n.dataset.desde + '>' + n.dataset.hasta).sort(),
        tokens: document.querySelectorAll('.token').length,
        expectedActive: activos, expectedEdges: aristas
      });
    }
    return { dur, casos };
  })()`);
  for (const c of sync.casos) {
    const ok = JSON.stringify(c.active) === JSON.stringify(c.expectedActive)
      && JSON.stringify(c.edges) === JSON.stringify(c.expectedEdges)
      && c.tokens === c.expectedEdges.length;
    console.log("SYNC", c.clock, "active=" + (c.active.join(",") || "(ninguno)"), "token=" + (c.edges.join(",") || "(ninguno)"));
    if (!ok) throw new Error("token/activation sync failed at " + c.ms + " ms: " + JSON.stringify(c));
  }
  console.log("SYNC_OK", sync.casos.length, "muestras");
  // Captura estable: Autorizar pago trabaja y su token viaja hacia Reservar stock.
  await evaluate(`(() => { const t = document.getElementById('timeline'); t.value = String(${Math.round(400 / sync.dur * 1000)}); t.dispatchEvent(new Event('input', { bubbles: true })); })()`);
  await sleep(90);
  await shot("mapa-en-movimiento.png");

  // Entrada numérica: velocidad personalizada, presets, límites y valor vacío.
  const cambiarVelocidad = async (value) => {
    await evaluate(`(() => { const v = document.getElementById('velocidad'); v.value = ${JSON.stringify(value)}; v.dispatchEvent(new Event('input', { bubbles: true })); v.dispatchEvent(new Event('change', { bubbles: true })); })()`);
    return evaluate(`({value:document.getElementById('velocidad').value, preset:document.querySelector('.speeds button.activo')?.dataset.speed || null, disabled:document.getElementById('velocidad').disabled})`);
  };
  const custom = await cambiarVelocidad("2.5");
  console.log("SPEED_CUSTOM", JSON.stringify(custom));
  if (custom.value !== "2.5" || custom.preset !== null || custom.disabled) throw new Error("custom speed not applied");
  await evaluate("document.getElementById('reset').click()");
  await sleep(80);
  const clockA = parseFloat(await evaluate("document.getElementById('clock').textContent"));
  await sleep(340);
  const clockB = parseFloat(await evaluate("document.getElementById('clock').textContent"));
  console.log("SPEED_RATE", clockA, clockB, "delta=" + (clockB - clockA).toFixed(2));
  if (clockB - clockA < 0.5) throw new Error("custom speed did not accelerate playback");
  for (const [input, expected] of [["99", "20"], ["0.01", "0.1"], ["", "1"]]) {
    const result = await cambiarVelocidad(input);
    console.log("SPEED_LIMIT", JSON.stringify(input), JSON.stringify(result));
    if (result.value !== expected) throw new Error("speed normalization failed for " + input);
  }
  const preset1 = await evaluate("document.querySelector('.speeds button[data-speed=\"1\"]').click(); document.getElementById('velocidad').value");
  if (preset1 !== "1") throw new Error("preset did not update custom speed input");

  // Poner en pausa en un momento visual rico para la portada
  await evaluate("document.getElementById('reset').click(); document.querySelector('.speeds button[data-speed=\"1\"]').click(); document.getElementById('play').click(); var t=document.getElementById('timeline'); t.value=590; t.dispatchEvent(new Event('input',{bubbles:true}))");
  await sleep(180);
  await evaluate("document.getElementById('zoom-fit').click(); document.querySelector('.ficha[data-id=\"pedido.validar\"]').dispatchEvent(new MouseEvent('click',{bubbles:true}))");
  await sleep(150);
  await shot("mapa-portada.png");

  console.log("ERRORS", JSON.stringify(errors));
  if (errors.length) throw new Error("browser console errors");
  console.log("SMOKE_OK");
} finally {
  try { if (ws) ws.close(); } catch (_) {}
  try { proc.kill(); } catch (_) {}
  await sleep(250);
  try { fs.rmSync(profile, { recursive: true, force: true }); } catch (_) {}
}
