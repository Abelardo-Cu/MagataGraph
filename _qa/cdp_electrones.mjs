// Electrones: identidad, color por destino, forma única, selección, avance y recorrido completo.
import { spawn } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { pathToFileURL } from "node:url";

const root = path.resolve(import.meta.dirname, "..");
const chrome = "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe";
const port = 9343;
const profile = path.join(os.tmpdir(), "mv-electron-" + Date.now());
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
  const waitFor = async (expression, timeout = 7000) => {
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
  await send("Page.navigate", { url: pathToFileURL(path.join(root, "dist", "index.html")).href });
  await waitFor("document.querySelectorAll('.ficha').length === 7 && document.querySelectorAll('.electron-chip').length === 17");
  await waitFor("document.querySelectorAll('.token').length > 0", 4000);

  const catalog = await evaluate(`(() => {
    const chips = [...document.querySelectorAll('.electron-chip')];
    return {
      count: chips.length,
      ids: chips.map(c => c.dataset.electron),
      titles: chips.map(c => c.title),
      iconMarkup: chips.map(c => c.querySelector('svg').innerHTML),
      colors: chips.map(c => c.style.getPropertyValue('--electro')),
      allEnabled: chips.every(c => !c.disabled),
      trayRows: new Set(chips.map(c => Math.round(c.getBoundingClientRect().top))).size,
      trayBottom: Math.round(document.getElementById('bandeja-electrones').getBoundingClientRect().bottom),
      mapTop: Math.round(document.querySelector('.ficha').getBoundingClientRect().top),
      trayOverflow: (() => { const r = document.getElementById('bandeja-electrones').getBoundingClientRect(); const s = document.querySelector('.stage').getBoundingClientRect(); return Math.round(r.right - s.right); })(),
      electronShapes: document.querySelectorAll('.totales > div').length
    };
  })()`);
  console.log("CATALOG", JSON.stringify({ count: catalog.count, rows: catalog.trayRows, colors: [...new Set(catalog.colors)].length, forms: new Set(catalog.iconMarkup).size, allEnabled: catalog.allEnabled, palette: [...new Set(catalog.colors)], trayBottom: catalog.trayBottom, mapTop: catalog.mapTop }));
  check(catalog.count === 17, "deben existir 17 electrones grabados");
  check(catalog.ids.every((id, i) => id === "E-" + String(i + 1).padStart(3, "0")), "IDs E-001…E-017 consecutivos");
  check(new Set(catalog.iconMarkup).size === 17, "las 17 formas deben ser distintas");
  check(new Set(catalog.colors).size === 6, "deben existir 6 colores de destino usados por los recorridos");
  check(catalog.titles.some((t) => t.includes("Estrella ahuecada")), "catálogo de formas debe incluir estrellas ahuecadas");
  check(catalog.allEnabled, "todos los electrones deben poder seleccionarse, incluso los futuros");
  check(catalog.trayRows <= 2 && catalog.trayBottom < catalog.mapTop, "la bandeja debe quedar por encima del mapa sin solaparlo");
  console.log("FORMS", catalog.titles.slice(0, 8).map(t => t.split(" · ")[1]).join(", "));

  // Pausa y sitúa la reproducción en 400 ms: E-003 viaja de Autorizar pago a Reservar stock.
  await evaluate("document.getElementById('reset').click(); document.getElementById('play').click();");
  await sleep(60);
  const paused = await evaluate("document.getElementById('play').getAttribute('aria-label')");
  check(paused.includes("Reanudar"), "la grabación debe quedar pausada");
  const setMs = async (ms) => {
    await evaluate(`(() => { const t = document.getElementById('timeline'); const total = parseFloat(document.getElementById('total').textContent) * 1000; t.value = String(Math.round(${ms} / total * 1000)); t.dispatchEvent(new Event('input', { bubbles: true })); })()`);
    await sleep(210);
  };
  await setMs(400);
  const flight = await evaluate(`(() => {
    const g = document.querySelector('.token[data-electron="E-003"]');
    const ficha = document.querySelector('.ficha[data-id="inventario.reservar"]');
    return {
      exists: !!g,
      tokens: [...document.querySelectorAll('.token')].map(t => t.dataset.electron),
      activeChips: [...document.querySelectorAll('.electron-chip.is-active')].map(c => c.dataset.electron),
      electro: g?.style.getPropertyValue('--electro'), fill: g ? getComputedStyle(g.querySelector('.forma-electron')).fill : null,
      targetColor: ficha ? getComputedStyle(ficha).getPropertyValue('--acento').trim() : null,
      tag: g?.querySelector('.forma-electron')?.tagName, viewBox: g?.querySelector('.forma-electron')?.getAttribute('viewBox') || null,
      aria: g?.getAttribute('aria-label'), tokenDiameter: g ? Math.round(g.querySelector('.forma-electron').getBoundingClientRect().width) : 0,
      contador: document.getElementById('electron-conteo').textContent
    };
  })()`);
  console.log("FLIGHT", JSON.stringify(flight));
  check(flight.exists && flight.activeChips.includes("E-003"), "E-003 debe estar viajando a 400 ms");
  check(flight.electro.toLowerCase() === flight.targetColor.toLowerCase(), "el color de E-003 debe ser el de su nodo destino");
  check(flight.aria.includes("E-003") && flight.aria.includes("Reservar stock"), "etiqueta accesible debe identificar al electrón y su destino");
  check(flight.tokenDiameter >= 12.5, "la forma del electrón debe ser visible en el mapa");

  // Clic real sobre la forma SVG: abre el inspector del electrón, no el del bloque.
  await evaluate("document.querySelector('.token[data-electron=\"E-003\"]').dispatchEvent(new MouseEvent('click', { bubbles: true }))");
  await sleep(260);
  const readInspector = async () => evaluate(`(() => {
    const bar = document.querySelector('.electron-barra');
    const datos = [...document.querySelectorAll('.electron-dato')];
    return {
      id: document.querySelector('.electron-id')?.textContent,
      badge: document.querySelector('.electron-badge')?.textContent.trim(),
      badgeClass: document.querySelector('.electron-badge')?.className,
      ruta: document.querySelector('.electron-ruta-hoy')?.textContent.replace(/\\s+/g, " ").trim(),
      resumen: document.querySelector('.electron-resumen')?.textContent,
      width: bar ? Math.round(parseFloat(bar.style.width)) : null,
      ariaNow: document.querySelector('.electron-pista')?.getAttribute('aria-valuenow'),
      datos: datos.map(d => [d.querySelector('small').textContent, d.querySelector('b').textContent]),
      swatch: (() => { const s = document.querySelector('.electron-muestra'); return s ? getComputedStyle(s).backgroundColor : null; })(),
      huella: document.querySelector('.electron-huella code')?.textContent,
      chipSelected: document.querySelector('.electron-chip.seleccionado')?.dataset.electron,
      chipCount: document.querySelectorAll('.electron-chip').length,
      inspectorOverflow: (() => { const r = document.getElementById('inspector'); return r.scrollHeight - r.clientHeight; })()
    };
  })()`);
  const during = await readInspector();
  console.log("DURING", JSON.stringify(during));
  check(during.id === "E-003" && during.badge === "EN VUELO", "inspector debe mostrar E-003 EN VUELO");
  check(during.width > 40 && during.width < 100 && during.ariaNow === String(during.width), "la barra debe reflejar el avance actual");
  check(during.datos.length === 2 && during.datos[0][1] === "Hexágono redondeado" && during.datos[1][0] === "COLOR · NODO DESTINO", "identidad visual: forma y color con destino");
  check(during.ruta.includes("Autorizar pago") && during.ruta.includes("Reservar stock"), "el inspector debe mostrar origen y destino");
  check(during.huella && during.chipSelected === "E-003", "debe mostrar traza y chip seleccionado");
  await shot("mapa-electron-en-vuelo.png");

  // El mismo electrón ya llegó: conserva la selección y permite revisar su recorrido completo.
  await setMs(800);
  const done = await readInspector();
  console.log("DONE", JSON.stringify({ id: done.id, badge: done.badge, width: done.width, resumen: done.resumen, selected: done.chipSelected }));
  check(done.id === "E-003" && done.badge === "COMPLETADO" && done.width === 100 && done.ariaNow === "100", "inspector debe reflejar llegada y 100%");
  check(done.resumen.includes("Recorrido completo") && done.resumen.includes("Reservar stock"), "resumen debe indicar recorrido completo y destino");
  check(done.chipSelected === "E-003" && done.badgeClass.includes("fase-completado"), "la selección persiste tras completar");
  check(done.inspectorOverflow <= 2, "el inspector del electrón debe caber a 1440×900");
  await shot("mapa-electron-completado.png");

  // Un electrón que todavía no ha salido también se puede seleccionar y muestra su plan.
  await evaluate("document.querySelector('.electron-chip[data-electron=\"E-017\"]').click()");
  await sleep(260);
  const future = await readInspector();
  console.log("FUTURE", JSON.stringify({ id: future.id, badge: future.badge, width: future.width, ruta: future.ruta, resumen: future.resumen }));
  check(future.id === "E-017" && future.badge === "EN ESPERA" && future.width === 0 && future.ariaNow === "0", "electrón futuro debe mostrar EN ESPERA y 0%");
  check(future.chipSelected === "E-017" && future.resumen.includes("Aún no"), "futuro seleccionado debe explicar que todavía no inicia");

  // Teclado sobre la forma: Enter selecciona el electrón sin depender del chip.
  await setMs(400);
  await evaluate("document.querySelector('.token[data-electron=\"E-003\"]').focus()");
  await send("Input.dispatchKeyEvent", { type: "keyDown", key: "Enter", code: "Enter", windowsVirtualKeyCode: 13, nativeVirtualKeyCode: 13 });
  await send("Input.dispatchKeyEvent", { type: "keyUp", key: "Enter", code: "Enter", windowsVirtualKeyCode: 13, nativeVirtualKeyCode: 13 });
  await sleep(260);
  const keyboard = await readInspector();
  check(keyboard.id === "E-003" && keyboard.badge === "EN VUELO", "Enter sobre una forma debe abrir su inspector");

  console.log("ERRORS", JSON.stringify(errors));
  check(errors.length === 0, "sin errores de consola");
  console.log("ELECTRONES_OK");
} finally {
  try { if (ws) ws.close(); } catch (_) {}
  try { proc.kill(); } catch (_) {}
  await sleep(250);
  try { fs.rmSync(profile, { recursive: true, force: true }); } catch (_) {}
}
