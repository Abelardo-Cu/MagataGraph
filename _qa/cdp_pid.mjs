// Auditoría del laboratorio de señales: tres grafos, variables, cargas útiles e interacción.
import { spawn } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { pathToFileURL } from "node:url";

const root = path.resolve(import.meta.dirname, "..");
const chrome = "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe";
const port = 9351;
const profile = path.join(os.tmpdir(), "magatagraph-pid-" + Date.now());
const proc = spawn(chrome, ["--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run", "--disable-extensions", `--remote-debugging-port=${port}`, `--user-data-dir=${profile}`, "--window-size=1440,900", "about:blank"], { stdio: "ignore" });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const check = (ok, message) => { if (!ok) throw new Error("ASSERT: " + message); };
async function json(url) { for (let i = 0; i < 70; i++) { try { const r = await fetch(url); if (r.ok) return r.json(); } catch (_) {} await sleep(150); } throw new Error("CDP endpoint unavailable"); }
let ws;
try {
  const tabs = await json(`http://127.0.0.1:${port}/json`);
  const tab = tabs.find((t) => t.type === "page");
  ws = new WebSocket(tab.webSocketDebuggerUrl);
  await new Promise((resolve, reject) => { ws.onopen = resolve; ws.onerror = reject; });
  let nextId = 0; const pending = new Map(), errors = [];
  ws.onmessage = (event) => {
    const msg = JSON.parse(event.data);
    if (msg.id && pending.has(msg.id)) { const { resolve, reject } = pending.get(msg.id); pending.delete(msg.id); if (msg.error) reject(new Error(JSON.stringify(msg.error))); else resolve(msg.result); }
    else if (msg.method === "Runtime.exceptionThrown") errors.push(msg.params.exceptionDetails.exception?.description || msg.params.exceptionDetails.text);
    else if (msg.method === "Runtime.consoleAPICalled" && msg.params.type === "error") errors.push(msg.params.args.map((a) => a.value || a.description).join(" "));
  };
  const send = (method, params = {}) => new Promise((resolve, reject) => { const id = ++nextId; pending.set(id, { resolve, reject }); ws.send(JSON.stringify({ id, method, params })); });
  const evaluate = async (expression) => { const r = await send("Runtime.evaluate", { expression, returnByValue: true, awaitPromise: true }); if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description || r.exceptionDetails.text); return r.result.value; };
  const waitFor = async (expression, timeout = 8000) => { const start = Date.now(); while (Date.now() - start < timeout) { if (await evaluate(expression)) return true; await sleep(40); } throw new Error("waitFor timeout: " + expression); };
  const shot = async (name) => { const r = await send("Page.captureScreenshot", { format: "png" }); const target = path.join(root, "previews", name); fs.writeFileSync(target, Buffer.from(r.data, "base64")); console.log("screenshot", name, fs.statSync(target).size); };
  await send("Page.enable"); await send("Runtime.enable");
  await send("Emulation.setDeviceMetricsOverride", { width: 1440, height: 900, deviceScaleFactor: 1, mobile: false });
  const page = pathToFileURL(path.join(root, "laboratorio", "senal", "dist", "index.html")).href;
  await send("Page.navigate", { url: page });
  await sleep(800);
  await waitFor("window.Lab && document.querySelectorAll('.node').length === 11 && document.querySelectorAll('.electron-token').length === 11");
  console.log("BOOT", JSON.stringify(await evaluate(`({errors:${JSON.stringify(errors)}, title:document.title, tabs:document.querySelectorAll('.tab').length})`)));
  // 01 · Vista principal, electrón E-008 en vuelo llevando u_raw.
  await evaluate(`Lab.pausar(); Lab.irATiempo(2.48); Lab.seleccionar('electron','E-008');`);
  await sleep(220);
  const lazo = await evaluate(`(() => {
    const r=(s)=>{const n=document.querySelector(s); if(!n)return null; const b=n.getBoundingClientRect(); return {x:Math.round(b.x),y:Math.round(b.y),w:Math.round(b.width),h:Math.round(b.height),bottom:Math.round(b.bottom),right:Math.round(b.right)};};
    const nodes=[...document.querySelectorAll('.node')].map(n=>({id:n.dataset.node,kind:n.dataset.kind,state:n.dataset.state, ...r('[data-node="'+n.dataset.node+'"]')}));
    const selected=document.querySelector('.electron-token.selected');
    return {title:document.getElementById('graph-title').textContent, tabs:[...document.querySelectorAll('.tab')].map(t=>t.textContent), nodes:nodes.length, edges:document.querySelectorAll('.wire-base').length, chips:document.querySelectorAll('.electron-chip').length, shapes:[...document.querySelectorAll('.electron-chip svg')].map(s=>s.dataset.forma), vars:document.querySelectorAll('.var-row').length, pending:[...document.querySelectorAll('.var-row.pending .var-symbol')].map(n=>n.textContent), ready:[...document.querySelectorAll('.var-row:not(.pending):not(.is-const) .var-symbol')].map(n=>n.textContent), flight:[...document.querySelectorAll('.electron-token.in-flight')].map(t=>t.dataset.electron), selected:selected?.dataset.electron, shape:selected?.querySelector('svg').dataset.forma, inspector:document.getElementById('inspector-body').innerText, clock:document.getElementById('clock').textContent, scroll:[document.querySelector('.inspector').scrollHeight,document.querySelector('.inspector').clientHeight], stage:r('.stage'), viewport:r('#viewport'), header:r('.topbar'), nodesBoxes:nodes, tokensTray:r('.packet-rail'), transport:r('.transport')};
  })()`);
  console.log("LAZO", JSON.stringify({ ...lazo, inspector: undefined }));
  console.log("INSPECTOR_ELECTRON", lazo.inspector.slice(0, 650).replace(/\n/g, " | "));
  check(lazo.title === "Lazo de balanceo", "título lazo");
  check(lazo.nodes === 11 && lazo.edges === 11 && lazo.chips === 11 && lazo.vars === 12, "conteo lazo");
  check(new Set(lazo.shapes).size === 11, "11 formas únicas");
  check(lazo.selected === "E-008" && lazo.flight.includes("E-008"), "E-008 en vuelo y seleccionado");
  check(lazo.inspector.includes("u_raw") && lazo.inspector.includes("+42.708 %") && lazo.inspector.includes("PAQUETE EN EL CABLE"), "carga útil visible en inspector");
  check(lazo.inspector.includes("EN VUELO") && lazo.inspector.includes("Forma"), "estado y forma del electrón");
  check(lazo.ready.includes("θₖ") && lazo.ready.includes("eₖ") && lazo.ready.includes("u_raw"), "variables ya asignadas por la traza");
  check(lazo.pending.includes("u_sat") && lazo.pending.includes("τₖ") && lazo.pending.includes("θₖ₊₁"), "variables futuras aún sin valor");
  await shot("magatagraph-lab-lazo.png");

  // 02 · PID por dentro: tres ramas y constantes visibles.
  await evaluate(`Lab.irA('pid'); Lab.pausar(); Lab.irATiempo(0.34); Lab.seleccionar('electron','E-003');`);
  await sleep(230);
  const pid = await evaluate(`(() => {
    const sr=(n)=>{const b=document.querySelector(n).getBoundingClientRect();return [Math.round(b.x),Math.round(b.y),Math.round(b.width),Math.round(b.height),Math.round(b.bottom),Math.round(b.right)]};
    return {title:document.getElementById('graph-title').textContent,nodes:document.querySelectorAll('.node').length,edges:document.querySelectorAll('.wire-base').length,chips:document.querySelectorAll('.electron-chip').length,flight:[...document.querySelectorAll('.electron-token.in-flight')].map(n=>n.dataset.electron),vars:document.querySelectorAll('.var-row').length,constants:[...document.querySelectorAll('.var-row.is-const .var-symbol')].map(n=>n.textContent),inspector:document.getElementById('inspector-body').innerText,scroll:[document.querySelector('.inspector').scrollHeight,document.querySelector('.inspector').clientHeight],stage:sr('.stage'),viewport:sr('#viewport'),transport:sr('.transport'),tray:sr('.packet-rail')};
  })()`);
  console.log("PID", JSON.stringify({ ...pid, inspector: pid.inspector.slice(0, 480).replace(/\n/g, " | ") }));
  check(pid.title === "Un PID, tres ideas" && pid.nodes === 12 && pid.edges === 14 && pid.chips === 14 && pid.vars === 13, "conteo PID");
  check(["Kₚ", "Kᵢ", "K_d", "Δt"].every((x) => pid.constants.includes(x)), "constantes visibles como nodos");
  check(pid.flight.includes("E-003") && pid.inspector.includes("eₖ") && pid.inspector.includes("+0.052 rad"), "electrón de error con carga útil");
  await shot("magatagraph-lab-pid.png");

  // 03 · Supervisor: rombos, ramas no tomadas y variable recién calibrada.
  await evaluate(`Lab.irA('arranque'); Lab.pausar(); Lab.irATiempo(2.50); Lab.seleccionar('electron','E-005');`);
  await sleep(230);
  const arranque = await evaluate(`(() => {
    const sr=(n)=>{const b=document.querySelector(n).getBoundingClientRect();return [Math.round(b.x),Math.round(b.y),Math.round(b.width),Math.round(b.height),Math.round(b.bottom),Math.round(b.right)]};
    return {title:document.getElementById('graph-title').textContent,nodes:document.querySelectorAll('.node').length,decisions:document.querySelectorAll('.kind-decision').length,terminal:document.querySelectorAll('.kind-terminal').length,edges:document.querySelectorAll('.wire-base').length,alt:document.querySelectorAll('.wire-base.alternate').length,chips:document.querySelectorAll('.electron-chip').length,flight:[...document.querySelectorAll('.electron-token.in-flight')].map(n=>n.dataset.electron),vars:document.querySelectorAll('.var-row').length,ready:[...document.querySelectorAll('.var-row:not(.pending):not(.is-const) .var-symbol')].map(n=>n.textContent),inspector:document.getElementById('inspector-body').innerText,scroll:[document.querySelector('.inspector').scrollHeight,document.querySelector('.inspector').clientHeight],stage:sr('.stage'),viewport:sr('#viewport'),transport:sr('.transport'),tray:sr('.packet-rail')};
  })()`);
  console.log("ARRANQUE", JSON.stringify({ ...arranque, inspector: arranque.inspector.slice(0, 480).replace(/\n/g, " | ") }));
  check(arranque.title === "Permiso para controlar" && arranque.nodes === 8 && arranque.decisions === 2 && arranque.terminal === 3 && arranque.edges === 7 && arranque.alt === 2 && arranque.chips === 5, "conteo arranque");
  check(arranque.flight.includes("E-005") && arranque.inspector.includes("sesgo") && arranque.ready.includes("β"), "variable recién calibrada viaja como electrón");
  await shot("magatagraph-lab-arranque.png");

  // Interacción: pausa/reanudación, scrub, velocidad, selección de nodo/variable, enlace PID y zoom.
  await evaluate(`Lab.irA('lazo'); Lab.pausar();`);
  await evaluate(`document.querySelector('[data-node="pid"]').click();`); await sleep(100);
  const nodoPid = await evaluate(`({selected:document.querySelector('.node.selected')?.dataset.node,text:document.getElementById('inspector-body').innerText})`);
  check(nodoPid.selected === "pid" && nodoPid.text.includes("Kₚeₖ") && nodoPid.text.includes("u_raw,k"), "inspector del PID muestra álgebra");
  check(nodoPid.text.includes("ASIGNA") && nodoPid.text.includes("Abrir el PID por dentro"), "asignaciones y enlace interno");
  await evaluate(`document.querySelector('[data-open-graph="pid"]').click();`); await sleep(160);
  check(await evaluate(`Lab.estado.graph.id`) === "pid", "botón abre el PID por dentro");
  await evaluate(`Lab.pausar(); Lab.irATiempo(3.2); document.querySelector('[data-var="I"]').click();`);
  await sleep(100);
  const varI = await evaluate(`document.getElementById('inspector-body').innerText`);
  check(varI.includes("Iₖ") && varI.includes("+12.468 %") && varI.includes("anti-windup") && varI.includes("12.000 + 0.468") && varI.includes("Iₖ₋₁"), "variable Iₖ documentada con valor, origen y acumulado anterior");
  await evaluate(`Lab.irA('arranque'); Lab.pausar(); document.querySelector('[data-node="falla_bat"]').click();`); await sleep(90);
  const dormida = await evaluate(`({sel:document.querySelector('.node.selected')?.dataset.node, text:document.getElementById('inspector-body').innerText})`);
  check(dormida.sel === "falla_bat" && dormida.text.includes("no forma parte de la traza registrada") && dormida.text.includes("motores OFF"), "rama alternativa inspeccionable");
  // Reproducción real desde el botón, con avance de reloj y velocidad.
  await evaluate(`Lab.irA('arranque'); Lab.irATiempo(0); document.querySelector('#btn-play').click();`); await sleep(320);
  const avanzado = await evaluate(`({t:Lab.estado.t,playing:Lab.estado.playing,clock:document.getElementById('clock').textContent})`);
  check(avanzado.playing && avanzado.t > 0.15, "el botón reproducir avanza el tiempo");
  await evaluate(`document.querySelector('#speeds [data-speed="4"]').click();`); await sleep(160);
  check(await evaluate(`Lab.estado.speed`) === 4, "velocidad 4× disponible");
  await evaluate(`Lab.pausar();`); const t0 = await evaluate(`Lab.estado.t`); await sleep(130); check(Math.abs((await evaluate(`Lab.estado.t`)) - t0) < 0.001, "pausa detiene el tiempo");
  // Zoom y paneo no rompen la vista.
  const z0 = await evaluate(`Lab.estado.view.scale`);
  await evaluate(`document.querySelector('#zoom-in').click()`); await sleep(50);
  const z1 = await evaluate(`Lab.estado.view.scale`); check(z1 > z0 * 1.1, "acercar aumenta escala");
  await evaluate(`Lab.reiniciarVista()`); check(Math.abs((await evaluate(`Lab.estado.view.scale`)) - z0) < 0.001, "centrar restaura escala");
  check(errors.length === 0, "consola sin errores: " + JSON.stringify(errors));
  console.log("INTERACCION_OK", JSON.stringify({ nodoPid: nodoPid.selected, varI: true, dormida: dormida.sel, avanzado, zoom: [z0, z1] }));
  console.log("PID_LAB_OK");
} catch (error) {
  console.error("PID_LAB_FAILED", error.stack || error);
  process.exitCode = 1;
} finally {
  try { ws?.close(); } catch (_) {}
  try { proc.kill(); } catch (_) {}
  await sleep(250);
  try { fs.rmSync(profile, { recursive: true, force: true, maxRetries: 4, retryDelay: 120 }); } catch (_) {}
}
