// Prueba de extremo a extremo: proyecto nuevo -> app con spans -> SSE -> visor EN VIVO.
import { spawn, spawnSync } from "node:child_process";
import fs from "node:fs";
import net from "node:net";
import os from "node:os";
import path from "node:path";
import { once } from "node:events";

const root = path.resolve(import.meta.dirname, "..");
const chrome = "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe";
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const py = process.env.PYTHON || "python";
const liveDir = path.join(os.tmpdir(), "mv-live-" + Date.now());
const profile = path.join(os.tmpdir(), "mv-cdp-live-" + Date.now());
let server;
let chromeProc;
let ws;
let appRun;

const freePort = () => new Promise((resolve, reject) => {
  const s = net.createServer();
  s.once("error", reject);
  s.listen(0, "127.0.0.1", () => { const p = s.address().port; s.close(() => resolve(p)); });
});

try {
  const init = spawnSync(py, [path.join(root, "magatagraph.py"), "iniciar", liveDir], { encoding: "utf8" });
  if (init.status !== 0) throw new Error("iniciar failed: " + init.stderr + init.stdout);
  const port = await freePort();
  server = spawn(py, ["magatagraph.py", "servir", "--puerto", String(port)], { cwd: liveDir, stdio: ["ignore", "pipe", "pipe"] });
  let serverLog = "";
  server.stdout.on("data", (d) => { serverLog += d; });
  server.stderr.on("data", (d) => { serverLog += d; });
  let ready = false;
  for (let i = 0; i < 80; i++) {
    try { const r = await fetch(`http://127.0.0.1:${port}/api/estado`); if (r.ok) { ready = true; break; } } catch (_) {}
    await sleep(100);
  }
  if (!ready) throw new Error("server not ready: " + serverLog);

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
  if (!tab) throw new Error("CDP tab unavailable");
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
  const waitFor = async (expression, timeout = 5000, step = 25) => {
    const start = Date.now();
    while (Date.now() - start < timeout) {
      if (await evaluate(expression)) return true;
      await sleep(step);
    }
    throw new Error("waitFor timeout: " + expression);
  };
  await send("Page.enable");
  await send("Runtime.enable");
  await send("Emulation.setDeviceMetricsOverride", { width: 1440, height: 900, deviceScaleFactor: 1, mobile: false });
  await send("Page.navigate", { url: `http://127.0.0.1:${port}/` });
  await waitFor("document.querySelectorAll('.ficha').length === 3 && document.querySelectorAll('.edge').length === 2", 7000);
  const before = await evaluate(`({mode: document.getElementById('modo-texto').textContent, title: document.title, nodes: document.querySelectorAll('.ficha').length})`);
  console.log("BEFORE", JSON.stringify(before));
  if (before.mode !== "GRABACIÓN" || before.nodes !== 3) throw new Error("unexpected initial state");

  // La app escribe seis eventos durante ~1.1 s. El mapa debe reaccionar sin recargar.
  appRun = spawn(py, ["app.py"], { cwd: liveDir, stdio: ["ignore", "pipe", "pipe"] });
  let appOut = "";
  appRun.stdout.on("data", (d) => { appOut += d; });
  appRun.stderr.on("data", (d) => { appOut += d; });
  await waitFor("document.getElementById('modo-texto').textContent === 'EN VIVO'", 4000, 15);
  await waitFor("document.querySelectorAll('.token').length > 0", 2500, 15);
  const during = await evaluate(`({mode:document.getElementById('modo-texto').textContent, tokens:document.querySelectorAll('.token').length, tokenElectron:document.querySelector('.token')?.dataset.electron, chips:[...document.querySelectorAll('.electron-chip')].map(c=>c.dataset.electron), activeChip:document.querySelector('.electron-chip.is-active')?.dataset.electron, active:[...document.querySelectorAll('.ficha.is-active')].map(n=>n.dataset.id), nota:document.getElementById('dock-nota').textContent, disabled:document.getElementById('play').disabled})`);
  console.log("DURING", JSON.stringify(during));
  if (during.active.includes("nucleo.procesar") || !during.active.includes("entrada.recibir") || during.active.includes("salida.entregar")) throw new Error("destination activated before token arrived");
  if (!during.chips.length || !during.tokenElectron || !during.chips.includes(during.tokenElectron)) throw new Error("live electron chip missing");
  const snap = await send("Page.captureScreenshot", { format: "png" });
  const target = path.join(root, "previews", "mapa-en-vivo.png");
  fs.writeFileSync(target, Buffer.from(snap.data, "base64"));
  console.log("screenshot", "mapa-en-vivo.png", fs.statSync(target).size);

  await waitFor("document.querySelector('.ficha[data-id=\"nucleo.procesar\"]').classList.contains('is-active')", 2000, 15);
  const arrived = await evaluate(`({active:[...document.querySelectorAll('.ficha.is-active')].map(n=>n.dataset.id), tokens:document.querySelectorAll('.token').length})`);
  console.log("ARRIVED", JSON.stringify(arrived));
  if (!arrived.active.includes("nucleo.procesar")) throw new Error("destination did not activate on arrival");
  await once(appRun, "exit");
  if (appRun.exitCode !== 0) throw new Error("app.py exit " + appRun.exitCode + ": " + appOut);
  await waitFor("document.querySelectorAll('.reg-item').length >= 3", 3000, 40);
  await sleep(120);
  const after = await evaluate(`({mode:document.getElementById('modo-texto').textContent, logs:document.querySelectorAll('.reg-item').length, done:[...document.querySelectorAll('.ficha.is-done')].map(n=>n.dataset.id), active:document.querySelectorAll('.ficha.is-active').length, tokens:document.querySelectorAll('.token').length, chips:[...document.querySelectorAll('.electron-chip')].map(c=>c.dataset.electron), llamadas:document.querySelector('[data-metrica="llamadas"] b')?.textContent})`);
  console.log("AFTER", JSON.stringify(after));
  if (after.mode !== "EN VIVO" || after.logs < 3 || after.active !== 0 || after.llamadas !== "1") throw new Error("live state not finalized");
  if (!during.disabled || !during.nota.includes("SSE")) throw new Error("live controls not in live mode");
  if (after.chips.length !== 2 || after.chips.some((id, i) => id !== "E-" + String(i + 1).padStart(3, "0"))) throw new Error("live electron registry incomplete");
  await evaluate("document.querySelector('.electron-chip[data-electron=\"E-001\"]').click()");
  await waitFor("document.querySelector('.electron-badge')?.textContent.trim() === 'COMPLETADO'", 2000, 20);
  const liveElectron = await evaluate(`({id:document.querySelector('.electron-id')?.textContent, badge:document.querySelector('.electron-badge')?.textContent.trim(), width:Math.round(parseFloat(document.querySelector('.electron-barra')?.style.width || '0')), huella:document.querySelector('.electron-huella code')?.textContent})`);
  console.log("LIVE_ELECTRON", JSON.stringify(liveElectron));
  if (liveElectron.id !== "E-001" || liveElectron.badge !== "COMPLETADO" || liveElectron.width !== 100) throw new Error("live electron inspector not finalized");
  console.log("APP_OUTPUT", appOut.trim().split(/\r?\n/).at(-1));
  console.log("ERRORS", JSON.stringify(errors));
  if (errors.length) throw new Error("browser console errors");
  console.log("LIVE_OK");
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
