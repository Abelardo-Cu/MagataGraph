// QA de flujos de control: aristas tipadas, autoenlaces, retornos, error y concurrencia.
import { spawn } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { pathToFileURL } from "node:url";

const root = path.resolve(import.meta.dirname, "..");
const chrome = "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe";
const port = 9346;
const profile = path.join(os.tmpdir(), "magatagraph-control-" + Date.now());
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
      await sleep(35);
    }
    throw new Error("waitFor timeout: " + expression);
  };
  const shot = async (name) => {
    const r = await send("Page.captureScreenshot", { format: "png" });
    const target = path.join(root, "previews", name);
    fs.writeFileSync(target, Buffer.from(r.data, "base64"));
    console.log("screenshot", name, fs.statSync(target).size);
  };
  const seek = async (p) => {
    await evaluate(`(() => { const t = document.getElementById("timeline"); t.value = ${p}; t.dispatchEvent(new Event("input", { bubbles: true })); })()`);
    await sleep(45);
  };
  const snapshot = () => evaluate(`(() => ({
    tokens: document.querySelectorAll(".token").length,
    tokenIds: [...document.querySelectorAll(".token")].map(t => t.dataset.electron),
    errors: document.querySelectorAll(".token.error").length,
    active: [...document.querySelectorAll(".edge.is-active")].map(e => e.dataset.desde+"→"+e.dataset.hasta+":"+e.dataset.tipo),
    activeNodes: [...document.querySelectorAll(".ficha.is-active")].map(e => e.dataset.id),
    current: document.getElementById("clock").textContent
  }))()`);
  await send("Page.enable");
  await send("Runtime.enable");
  await send("Emulation.setDeviceMetricsOverride", { width: 1440, height: 900, deviceScaleFactor: 1, mobile: false });
  const page = pathToFileURL(path.join(root, "ejemplos", "control", "dist", "index.html")).href;
  await send("Page.navigate", { url: page });
  await sleep(900);
  console.log("DEBUG_BOOT", JSON.stringify(await evaluate(`({fichas:document.querySelectorAll(".ficha").length,chips:document.querySelectorAll(".electron-chip").length,edges:document.querySelectorAll(".edge").length})`)), JSON.stringify(errors));
  await waitFor("document.querySelectorAll('.ficha').length === 14 && document.querySelectorAll('.electron-chip').length === 30");
  await evaluate(`(() => { const t = document.getElementById("timeline"); t.value = 0; t.dispatchEvent(new Event("input", { bubbles: true })); })()`);
  await sleep(150);
  const overview = await evaluate(`(() => {
    const tray = document.getElementById("bandeja-electrones").getBoundingClientRect();
    const nodes = [...document.querySelectorAll(".ficha")].map(n => n.getBoundingClientRect());
    const por = {};
    for (const e of document.querySelectorAll(".edge")) por[e.dataset.tipo] = (por[e.dataset.tipo] || 0) + 1;
    return {
      version: document.getElementById("version").textContent, brand: document.querySelector("header").textContent.includes("MagataGraph"),
      nodes: nodes.length, edges: document.querySelectorAll(".edge").length, types: por,
      chips: document.querySelectorAll(".electron-chip").length,
      loops: [...document.querySelectorAll(".edge")].filter(e => e.dataset.desde === e.dataset.hasta).map(e => e.querySelector(".flujo-base").getAttribute("d")),
      trayBottom: Math.round(tray.bottom), trayRight: Math.round(tray.right), trayTop: Math.round(tray.top),
      trayRows: new Set([...document.querySelectorAll(".electron-chip")].map(c => Math.round(c.getBoundingClientRect().top))).size,
      minNodeTop: Math.round(Math.min(...nodes.map(n => n.top))), minNodeLeft: Math.round(Math.min(...nodes.map(n => n.left))),
      width: innerWidth, height: innerHeight
    };
  })()`);
  console.log("OVERVIEW", JSON.stringify(overview));
  check(overview.nodes === 14 && overview.edges === 18 && overview.chips === 30, "modelo visible");
  check(overview.types.retorno === 8 && overview.types.paralelo === 3 && overview.types.rama === 2 && overview.types.error === 1 && overview.types.recursion === 1 && overview.types.bucle === 1, "tipos de arista");
  check(overview.loops.length === 2 && overview.loops.every(d => /^M .* C /.test(d)), "autoenlaces con curvas");
  await shot("magatagraph-controles.png");
  // Recorremos la línea de tiempo completa, en pasos de 0.5 %.
  const seen = { tokens: new Set(), activeTypes: new Set(), parallelPeak: 0, recursion: 0, error: 0, branchTokens: new Set(), returnTokens: new Set() };
  let example = {};
  for (let i = 0; i <= 200; i++) {
    await seek(i * 5);
    const s = await snapshot();
    for (const id of s.tokenIds) seen.tokens.add(id);
    for (const a of s.active) seen.activeTypes.add(a.split(":").pop());
    const paralelos = s.active.filter(a => a.includes(":paralelo")).length;
    seen.parallelPeak = Math.max(seen.parallelPeak, paralelos);
    if (s.active.some(a => a.includes("rec.factorial→rec.factorial:recursion"))) { seen.recursion++; example.recursion ??= i * 5; }
    if (s.active.some(a => a.includes(":error"))) { seen.error++; example.error ??= i * 5; }
    if (!example.rama && s.active.some(a => a.includes(":rama"))) example.rama = i * 5;
    if (!example.paralelo && paralelos >= 2) example.paralelo = i * 5;
    if (!example.retorno && s.active.some(a => a.includes(":retorno"))) example.retorno = i * 5;
  }
  console.log("RECORRIDO", JSON.stringify({ tokensVistos: seen.tokens.size, tiposActivos: [...seen.activeTypes].sort(), paraleloMax: seen.parallelPeak, muestrasRecursion: seen.recursion, muestrasError: seen.error, example }));
  check(seen.tokens.size === 30, "los 30 electrones participan en la reproducción");
  for (const tipo of ["llamada", "rama", "bucle", "recursion", "retorno", "error", "paralelo"]) check(seen.activeTypes.has(tipo), "tipo activo " + tipo);
  check(seen.recursion > 0 && seen.error > 0 && seen.parallelPeak >= 2, "recursión, error y paralelismo visibles");
  if (example.rama) { await seek(example.rama); await shot("magatagraph-control-rama.png"); }
  if (example.recursion) { await seek(example.recursion); await shot("magatagraph-control-recursion.png"); }
  if (example.paralelo) { await seek(example.paralelo); await shot("magatagraph-control-paralelo.png"); }
  if (example.error) { await seek(example.error); await shot("magatagraph-control-error.png"); }
  check(errors.length === 0, "consola sin errores: " + JSON.stringify(errors));
  console.log("CONTROL_OK");
} catch (error) {
  console.error("CONTROL_FAILED", error.stack || error);
  process.exitCode = 1;
} finally {
  try { ws?.close(); } catch (_) {}
  try { proc.kill(); } catch (_) {}
  await sleep(300);
  try { fs.rmSync(profile, { recursive: true, force: true, maxRetries: 4, retryDelay: 120 }); } catch (_) {}
}
