// Comprueba ambos visores a tamaños de escritorio, tableta y móvil.
import { spawn } from "node:child_process";
import fs from "node:fs"; import os from "node:os"; import path from "node:path"; import { pathToFileURL } from "node:url";
const root = path.resolve(import.meta.dirname, ".."), chrome = "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe";
const port = 9362, profile = path.join(os.tmpdir(), "magatagraph-responsive-" + Date.now());
const proc = spawn(chrome, ["--headless=new","--disable-gpu","--no-first-run","--disable-extensions",`--remote-debugging-port=${port}`,`--user-data-dir=${profile}`,"about:blank"], { stdio: "ignore" });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
async function json(url) { for (let i=0;i<70;i++) { try { const r=await fetch(url); if(r.ok)return r.json(); } catch(_){} await sleep(150); } throw new Error("CDP unavailable"); }
let ws;
try {
  const tab=(await json(`http://127.0.0.1:${port}/json`)).find((t)=>t.type==="page");
  ws=new WebSocket(tab.webSocketDebuggerUrl); await new Promise((res,rej)=>{ws.onopen=res;ws.onerror=rej;});
  let id=0; const pending=new Map(), errors=[];
  ws.onmessage=(e)=>{const m=JSON.parse(e.data); if(m.id&&pending.has(m.id)){const p=pending.get(m.id);pending.delete(m.id);m.error?p.reject(new Error(JSON.stringify(m.error))):p.resolve(m.result);}else if(m.method==="Runtime.exceptionThrown")errors.push(m.params.exceptionDetails.text);};
  const send=(method,params={})=>new Promise((resolve,reject)=>{const i=++id;pending.set(i,{resolve,reject});ws.send(JSON.stringify({id:i,method,params}));});
  const ev=async(expression)=>{const r=await send("Runtime.evaluate",{expression,returnByValue:true,awaitPromise:true});if(r.exceptionDetails)throw new Error(r.exceptionDetails.text);return r.result.value;};
  const sizes=[[1920,1080,"1920"],[1536,768,"1536"],[1366,768,"1366"],[1230,614,"zoom"],[1024,768,"1024"],[768,1024,"768"],[390,844,"390"]];
  const pages=[
    {id:"lab",url:pathToFileURL(path.join(root,"laboratorio","senal","dist","index.html")).href,wait:"window.Lab && document.querySelectorAll('.node').length===11",prep:"Lab.pausar();Lab.irATiempo(2.48);Lab.seleccionar('electron','E-008');",measure:`(()=>{const q=s=>document.querySelector(s),r=s=>{const b=q(s).getBoundingClientRect();return {x:Math.round(b.x),y:Math.round(b.y),w:Math.round(b.width),h:Math.round(b.height),right:Math.round(b.right),bottom:Math.round(b.bottom)}};return {vw:innerWidth,vh:innerHeight,sw:document.documentElement.scrollWidth,sh:document.documentElement.scrollHeight,stage:r('.stage'),viewport:r('#viewport'),rail:r('.rail'),inspector:r('.inspector'),transport:r('.transport'),head:r('.stage-head'),toolbar:r('.packet-rail'),world:r('#world'),title:r('#graph-title'),display:getComputedStyle(q('.workspace')).display};})()`},
    {id:"mapa",url:pathToFileURL(path.join(root,"dist","index.html")).href,wait:"document.querySelectorAll('.ficha').length===7",prep:"",measure:`(()=>{const q=s=>document.querySelector(s),r=s=>{const b=q(s).getBoundingClientRect();return {x:Math.round(b.x),y:Math.round(b.y),w:Math.round(b.width),h:Math.round(b.height),right:Math.round(b.right),bottom:Math.round(b.bottom)}};return {vw:innerWidth,vh:innerHeight,sw:document.documentElement.scrollWidth,sh:document.documentElement.scrollHeight,stage:r('.stage'),mapa:r('#mapa'),rail:r('.rail'),inspector:r('.inspector'),dock:r('.dock'),head:r('.stage-head'),tray:r('.electron-tray'),display:getComputedStyle(q('.layout')).display};})()`}
  ];
  await send("Page.enable"); await send("Runtime.enable");
  for(const page of pages){
    await send("Page.navigate",{url:page.url}); await sleep(450);
    for(let i=0;i<60;i++){if(await ev(page.wait))break;await sleep(80);} if(!(await ev(page.wait)))throw new Error("No cargó "+page.id);
    for(const [width,height,label] of sizes){
      errors.length=0;
      await send("Emulation.setDeviceMetricsOverride",{width,height,deviceScaleFactor:1,mobile:width<700});
      await sleep(180); if(page.prep){await ev(page.prep);await sleep(180);}
      const m=await ev(page.measure);
      const cap=await send("Page.captureScreenshot",{format:"png",captureBeyondViewport:width<700}); const name=`responsive-${page.id}-${label}.png`; fs.writeFileSync(path.join(root,"previews",name),Buffer.from(cap.data,"base64"));
      console.log(page.id,label,JSON.stringify(m));
      if(m.sw>m.vw+1) throw new Error(`${page.id} ${label}: overflow horizontal ${m.sw}>${m.vw}`);
      const canvas=m.viewport??m.mapa;
      if(canvas.w<280||canvas.h<260) throw new Error(`${page.id} ${label}: lienzo demasiado pequeño ${canvas.w}x${canvas.h}`);
      if((m.transport??m.dock).bottom>m.vh+1) throw new Error(`${page.id} ${label}: transporte recortado ${(m.transport??m.dock).bottom}>${m.vh}`);
      if(m.head.right>m.vw+1||(m.transport??m.dock).right>m.vw+1) throw new Error(`${page.id} ${label}: control fuera de pantalla`);
      if(errors.length)throw new Error(page.id+" "+label+" "+errors.join(";"));
    }
  }
  console.log("RESPONSIVE_OK");
} finally { try{ws?.close();}catch(_){} proc.kill(); }
