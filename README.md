# MagataGraph

**Entiende el sistema. Míralo trabajar.**

Un toolkit mínimo para describir tus sistemas en Markdown, conectarlos con la ejecución real de tu código y verlos como un mapa semántico con actividad en movimiento. Es un punto de partida para proyectos futuros, no una plataforma cerrada.

Versión **0.4.0**: la herramienta se llama **MagataGraph**. Ahora el mapa también entiende cómo se mueve el control: ramas, bucles, recursión, retornos, excepciones, `async`, generadores e hilos. El [demo de flujos de control](ejemplos/control/dist/index.html) reúne todos esos casos en un solo grafo; el crawler web real sigue disponible y se inspecciona electrón por electrón.

- **Cero dependencias de terceros:** Python 3.10+ (probado con 3.13.17) y un navegador moderno.
- **La semántica vive en texto:** un archivo `sistema.md` legible y versionable.
- **El movimiento viene de la ejecución:** `@rt.bloque("id")` y `with rt.paso("id")` emiten spans con inicio, fin y padre.
- **Electrones inspeccionables:** cada tramo recorrido por una llamada real es un electrón con id estable, silueta propia y color según el nodo al que viaja. Puedes seleccionarlo en el mapa o en la bandeja para ver su recorrido y su estado.
- **Un solo archivo para compartir:** la grabación se incrusta en un HTML autocontenido con SVG y JavaScript vanilla.
- **También en vivo:** un servidor local y SSE muestran la actividad según llega, sin recargar.

La investigación que llevó a estas decisiones está en [INVESTIGACION.md](INVESTIGACION.md).

![MagataGraph mostrando el fetch de un crawler como electrón inspeccionable](previews/magatagraph-crawler.png)

## Prototipo nuevo: flujos de control que se ven pensar

Abre [el grafo de controles ya construido](ejemplos/control/dist/index.html) en Chrome. No necesita servidor. Para regrabarlo y reconstruirlo:

```powershell
python ejemplos\control\app.py
start ejemplos\control\dist\index.html
```

El programa ejecuta de verdad un `if/elif/else`, un `for` con `continue` y `break`, una función recursiva, un `try/except` que se recupera de una excepción, dos corrutinas con `asyncio.gather`, un generador y tres hilos. MagataGraph registra **14 bloques, 18 flujos y 22 ejecuciones**; el recorrido dibuja **30 electrones** reutilizando sus 17 formas suaves.

| Tipo de flujo | Qué dibuja | Dónde verlo |
|---|---|---|
| `llamada` | Padre activo mientras llama a un hijo | Intentar y recuperar → Pasarela externa |
| `rama` | Solo la ruta condicional que se ejecutó | Decidir compra → Aprobar o Rechazar |
| `bucle` | La misma arista se reutiliza en cada vuelta | Iterar con corte → Atender vuelta |
| `recursión` | Un autoenlace de la función a sí misma | Factorial recursivo |
| `retorno` | El electrón vuelve al padre con el resultado | Factorial, bucle, ramas, `gather`, hilos |
| `error` | La llamada falla, el electrón se marca en rojo y vuelve al padre | Pasarela externa → Intentar y recuperar |
| `paralelo` | Un hermano por trabajo concurrente; los electrones se solapan | `Lanzar en paralelo` y `Lanzar tres hilos` |

Las aristas se distinguen aunque el mapa esté en pausa: retorno en verde azulado discontinuo, error en carmesí punteado, bucle/recursión en violeta y paralelo en ámbar. Al activarse se iluminan, y cada electrón conserva su id, su forma única y el color del nodo al que viaja. Un electrón asociado a una ejecución fallida añade un anillo rojo. El recorrido del error se muestra como una llamada que falla y un regreso rojo al padre; después, ya recuperado el control, sale la llamada al respaldo. En el bucle, primero llega el retorno y luego parte la siguiente vuelta.

**Clic para inspeccionar el error en vivo:** en la versión construida, lleva el tiempo a unos `5.30 s` y pulsa el electrón rojo sobre Pasarela externa o selecciona su chip en la bandeja. El inspector muestra `EN VUELO`, el tramo y su avance; al llegar cambia a `ERROR`. Las capturas nuevas son [mapa de controles](previews/magatagraph-controles.png), [concurrencia y retorno](previews/magatagraph-control-paralelo.png), [el electrón de error en vuelo](previews/magatagraph-control-error.png) y [telemetría real EN VIVO durante el fallo](previews/magatagraph-control-en-vivo.png).

## Prototipo nuevo: un crawler que se ve trabajar

Abre [el grafo ya construido del crawler](ejemplos/crawler/dist/index.html) en Chrome. No necesita servidor ni internet. La grabación incluida es una ejecución real de seis páginas contra un sitio local que se levanta y se apaga solo.

Para repetir el crawl completo desde la terminal:

```powershell
python ejemplos\crawler\app.py
start ejemplos\crawler\dist\index.html
```

El comando hace un crawl BFS real con `urllib`: parte de una URL semilla, pide cada página con timeout y tope de bytes, extrae los `href` de las etiquetas `<a>`, normaliza URLs relativas, descarta fragmentos, enlaces externos, esquemas que no son web, archivos no HTML y duplicados; encola los permitidos y respeta profundidad y cupo. Al terminar deja la traza y reconstruye el HTML de MagataGraph.

- **Resultado verificado:** 6 páginas HTML visitadas, 5 enlaces descubiertos por el filtro, 0 fallos y 31 llamadas instrumentadas.
- **Cómo se lee:** hay 7 bloques y 6 flujos. Orquestar crawl → Procesar página → Hacer fetch HTTP es la rama de red; Analizar HTML → Filtrar enlaces → Encolar descubiertos es la rama de política; Resumir crawl es la salida. Las 31 llamadas incluyen la raíz; se dibujan 30 electrones, uno por cada salto padre→hijo observable.
- **Movimiento:** en la bandeja están E-001…E-030, cada uno con su silueta y el color del nodo destino. Pausa, mueve el tiempo o selecciona un electrón, por ejemplo E-009 para ver el segundo fetch acercándose a Hacer fetch HTTP. El progreso y la duración salen del tramo real; la pausa educativa por defecto es de 120 ms por etapa para que el recorrido sea legible.
- **Contra otra web:** `python ejemplos\crawler\app.py --url https://example.com --max-paginas 5 --profundidad 1 --ritmo-ms 0`. Con `--ritmo-ms 0` se mide sin pausas pedagógicas. Los límites de cupo, profundidad, timeout y bytes son ajustables; la traza se guarda en `grabaciones/vivo.jsonl` y el mapa se regenera con ella. Si el destino no responde, cada fallo queda contabilizado en la terminal y en la traza.
- **Alcance del prototipo:** HTML servido por HTTP(S), sin ejecutar JavaScript, sin sitemap, robots.txt, formularios, sesiones ni descargas de PDF. Es un crawler didáctico de un solo hilo, no un motor de indexación.

La captura en movimiento está en [previews/magatagraph-crawler.png](previews/magatagraph-crawler.png). La tienda original sigue disponible como segunda grabación y como ejemplo de negocio con ramas.

## Lo que ya funciona

| Capacidad | Estado |
|---|---|
| Crawler web BFS de ejemplo, con fetch HTTP real, política de enlaces y sitio local inclusivo | Funciona: 6 páginas, 7 bloques, 6 flujos, 31 llamadas, 30 electrones; probado en Chrome |
| Flujos de control tipados: llamada, rama, bucle, recursión, retorno, error y paralelo | Funciona en grabación y EN VIVO: 14 bloques, 18 aristas, 22 ejecuciones, 30 electrones; probado en Chrome |
| Concurrencia y cierres: `async`/`await`/`gather`, generadores sync/async y `rt.en_hilo` | Funciona; `en_hilo` hereda el padre y los resultados de generadores se conservan |
| Grafo semántico desde Markdown: bloques, roles, contratos, explicaciones, colores y posiciones | Funciona |
| Validación de manifiesto: referencias, duplicados, colores y ciclos | Funciona |
| Grabación reproducible con electrones que activan el bloque destino al llegar | Funciona: demo de 7 bloques, 8 flujos, 21 ejecuciones y 17 electrones |
| Electrones: identificador, 17 siluetas redondeadas, color por nodo destino, bandeja, selección en mapa/bandeja/teclado e inspector de recorrido | Funciona en grabación y en vivo |
| Inspector: qué hace el bloque, qué recibe/devuelve, código fuente, conexiones, métricas y registro | Funciona |
| Reproducción: pausa, reanudar, arrastrar el tiempo, presets 0.5×/1×/2×/4×, velocidad personalizada de 0.1× a 20× y reinicio | Funciona |
| Cámara: zoom, restablecer y arrastrar el fondo | Funciona |
| Traza en vivo: Python síncrono y `async def`, con spans anidados | Funciona |
| Streaming al navegador por SSE | Funciona y está probado de extremo a extremo |
| Andamiaje para un proyecto nuevo | Funciona: `python magatagraph.py iniciar ../mi-sistema` |

## Inicio rápido

### 1. Ver el prototipo sin servidor

Abre [dist/index.html](dist/index.html) en Chrome. Funciona con `file://`, sin instalar nada. La grabación incluida reproduce una tienda en miniatura; los pedidos rechazados son caminos de negocio normales, no excepciones.

### 2. Crear tu propio esqueleto

Desde esta carpeta:

```powershell
python magatagraph.py iniciar ..\mi-sistema
cd ..\mi-sistema
```

Se crea un proyecto autónomo con el toolkit copiado dentro, un `sistema.md` de ejemplo y una `app.py` ya instrumentada.

### 3. Verlo en vivo

En la primera terminal, dentro de `mi-sistema`:

```powershell
python magatagraph.py servir --abrir
```

Se abre `http://127.0.0.1:8765/`. En una segunda terminal:

```powershell
python app.py
```

La aplicación imprime `Resultado: HOLA, MAGATAGRAPH`. El navegador pasa a **EN VIVO**, recorre Recibir → Procesar → Entregar y deja tres llamadas en el registro. El servidor consume por defecto `grabaciones/vivo.jsonl`.

### 4. Ver una grabación real, sin servidor

```powershell
python app.py
python magatagraph.py construir --demo grabaciones/vivo.jsonl
start dist\index.html
```

`app.py` añade eventos a `grabaciones/vivo.jsonl`. `construir` empareja cada `inicio` con su `fin` y guarda esas ejecuciones en el HTML. El comando `servir` siempre sirve solo lo que llega nuevo mientras la página está conectada; si ejecutaste `app.py` antes de abrirla, esos eventos antiguos no aparecen en modo vivo.

## El método: tres capas

```text
sistema.md  ──(reglas y validación)──►  grafo semántico  ─┐
                                                          ├─► HTML único + SVG + JS
app.py      ──@rt.bloque / rt.paso──►  spans JSONL  ──────┤
                                                          └─► SSE en vivo (/api/eventos)
```

1. **Describe.** Cada bloque es un encabezado `##` con un id estable y viñetas en lenguaje sencillo. Cada flujo es `origen -> destino` con su etiqueta, dato y duración orientativa.
2. **Instrumenta.** El decorador abre un span, registra al hijo dentro del padre gracias a `contextvars` y cierra el span aunque haya una excepción. No necesitas cambiar la lógica de tu función.
3. **Observa.** El visor reproduce la grabación o escucha SSE. Selecciona un bloque para ver su explicación, contrato, fuente, conexiones y métricas. Los números de llamadas, promedio, errores y duración salen de los spans reales.

### El manifiesto `sistema.md`

```markdown
# Mi sistema
> Una frase clara: qué entra, qué decide y qué sale.

# Bloques

## entrada.recibir · Recibir
- rol: ENTRADA
- explica: La puerta por la que entra una solicitud.
- hace: Toma el dato original y lo prepara para el núcleo.
- recibe: solicitud
- devuelve: tarea
- fuente: app.py
- color: #0f766e
- pos: 80,220

## nucleo.procesar · Procesar
- rol: NÚCLEO
- explica: Aquí vive la decisión más importante.
- hace: Transforma la tarea y produce un resultado.
- recibe: tarea
- devuelve: resultado
- fuente: app.py

# Flujos

## entrada.recibir -> nucleo.procesar · solicitud
- explica: La entrada ya fue preparada.
- dato: tarea
- ms: 550
```

- Los **ids** de bloque (`entrada.recibir`) son la unión entre semántica y traza. Deben ser únicos y coincidir exactamente con los usados en `rt.bloque(...)`.
- `color` acepta `#RRGGBB`; si lo omites, se usa `#0f766e`. `pos` es `x,y` en píxeles del SVG; si lo omites, se asigna un layout automático.
- **Tipos de arista:** en un flujo añade `- tipo: rama`, `retorno`, `bucle`, `recursion`, `error` o `paralelo`; `llamada` es el valor por defecto. Se puede repetir el par origen→destino con tipos distintos (por ejemplo `rec.factorial -> rec.factorial` como `recursion` y como `retorno`); el tipo los distingue. La única autoarista permitida es la de una función consigo misma para recursión o retorno.
- **Retornos y errores:** si un hijo termina con `ok: true`, su vuelta busca una arista `retorno` hacia el padre; si termina con `ok: false`, busca `error` y pinta el electrón con anillo rojo. Si no hay arista de vuelta, solo se ve la llamada.
- **Orientación y colocación:** las aristas entre bloques distintos se trazan como curvas; una autoarista se dibuja como un lazo exterior a la derecha del nodo. En grafos con varios bucles conviene fijar `pos` a mano, como en el [manifiesto de controles](ejemplos/control/sistema.md). En el resto se calcula un layout automático por capas.
- Una viñeta desconocida se conserva como dato adicional del bloque. En los flujos se usan `explica`, `dato`, `ms` y `tipo`.
- El validador rechaza flujos que apunten a bloques inexistentes, ids duplicados, autoaristas que no sean de recursión/retorno y ciclos entre bloques distintos.

### Instrumentar código

```python
from magatagraph.runtime import MagataGraph

rt = MagataGraph()  # por defecto: grabaciones/vivo.jsonl

@rt.bloque("nucleo.procesar")
async def procesar(texto: str) -> str:
    return texto.upper()

@rt.bloque("entrada.recibir")
async def recibir(texto: str) -> str:
    # El hijo se llama dentro del padre: el span hijo hereda su id.
    return await procesar(texto.strip())
```

- Para funciones normales usa `def`; para corrutinas usa `async def`. El decorador detecta ambos casos.
- También instrumenta generadores (`yield`) y generadores asíncronos (`async for`): el span abarca la iteración completa y conserva el valor devuelto por `return` al agotarse. Un generador pausado no deja el contexto contaminado para la siguiente llamada raíz.
- Para marcar un bloque de código sin envolver una función completa: `with rt.paso("nucleo.procesar", nombre="Calcular total"): ...`.
- **La anidación es lo que crea el recorrido.** Si llamas dos funciones decoradas de forma independiente, ambas son raíces y no hay arista padre→hijo que animar. Decora la función que orquesta y llama dentro a las demás, como en `app-inicial.py`.
- Los ids de inicio desconocidos para el manifiesto se ignoran en el visor. Revisa que coincidan.
- Si una excepción sale de una función decorada, su span y los ancestros por los que se propaga cierran con `ok: false`; el error aparece en el inspector. Un rechazo de negocio devuelto normalmente es `ok: true`.
- Para lanzar hilos que heredan el padre actual usa `rt.en_hilo(funcion, *args, nombre="obrero")`. Devuelve un `threading.Thread` normal ya iniciado; puedes hacer `join()`. El emisor protege el JSONL con un lock y copia el contexto de `contextvars` a cada hilo.

```python
@rt.bloque("hilo.lanzar")
def lanzar():
    hilos = [rt.en_hilo(trabajar, i, nombre=f"obrero-{i}") for i in range(3)]
    for h in hilos:
        h.join()

@rt.bloque("hilo.trabajar")
def trabajar(i: int) -> int:
    time.sleep(0.1)
    return i * i
```

- Para usar otra ruta de traza: `MagataGraph("ruta/vivo.jsonl")` o la variable `MAGATAGRAPH_TRAZA`. Si el servidor escucha otra ruta, pásala con `--vivo`.

Formato de cada línea JSONL (dos eventos por ejecución):

```json
{"tipo":"inicio","id":"a1b2c3d4e5f60718","padre":null,"bloque":"entrada.recibir","nombre":"recibir","inicio":1797497068265.983}
{"tipo":"fin","id":"a1b2c3d4e5f60718","bloque":"entrada.recibir","fin":1797497069372.553,"ok":true,"error":null}
```

El `id` del hijo y su `padre` son ids de span. El visor usa la jerarquía para animar cada llamada como un relevo: primero se enciende el bloque que trabaja, el electrón recorre la arista y el bloque hijo solo se enciende cuando el electrón llega. Los eventos nuevos incluyen además `"hilo": "nombre-del-hilo"` para distinguir obreros.

- **Grabación:** mientras un padre espera a un hijo su código está suspendido; por eso el bloque activo es el que ejecuta trabajo propio. El electrón viaja durante ese tramo, desde que el padre empieza (o retoma) hasta que invoca al hijo, y llega exactamente en el `inicio` real del hijo. Si un padre tiene varios hijos secuenciales, los intervalos se calculan por separado; tras un retorno o error, la siguiente llamada espera a que el electrón de vuelta haya llegado. Los hijos de `gather` o hilos que arrancan juntos pueden solapar sus vuelos. En huecos reales demasiado cortos para dibujar ambos relevos se conserva la visibilidad con un ligero solapamiento. Las métricas del inspector siguen usando los spans completos originales.
- **En vivo:** el electrón de ida usa como duración una metáfora visual derivada de `ms` del flujo, acotada entre 260 y 1150 ms; el de vuelta usa el `ms` de su arista de retorno/error, acotado entre 180 y 720 ms. El hijo no se enciende al recibir su evento `inicio`, sino al llegar el electrón; al recibir el `fin` se lanza el electrón de retorno o error, que hereda el anillo rojo si falló. El cierre visual espera a la llegada, pero las métricas y la duración registrada usan los timestamps reales. Si un electrón era una llamada que falló, su inspector muestra `ERROR` al completar el recorrido.
- **Controles:** además de los presets, el campo numérico junto a ellos acepta cualquier valor entre `0.1` y `20` (por ejemplo `0.25` para ver los relevos con calma o `2.5` para acelerar). Los valores fuera de rango se ajustan al límite al confirmar; vacío vuelve a `1×`. En modo EN VIVO los controles de reproducción quedan deshabilitados.

### Electrones: cómo leer el movimiento

Cada electrón representa un salto padre→hijo: una llamada real que cruza un flujo del manifiesto. Su recorrido va del nodo origen al nodo destino; su color es el del nodo destino y su silueta es su identidad visual.

- **Bandeja de electrones:** debajo del rótulo de la escena hay un chip por electrón, con el mismo icono y color que en el mapa. El contador muestra cuántos están en vuelo ahora mismo. Los chips de electrones ya terminados conservan la silueta rellena; los futuros se ven apagados, pero también se pueden seleccionar.
- **Selección:** haz clic en un electrón del mapa o en su chip. También puedes enfocar un electrón con `Tab` y activarlo con `Enter` o `Espacio`. El inspector lateral cambia al electrón y muestra qué tramo recorre, su avance, estado, tiempo transcurrido, duración y el span de ejecución asociado.
- **Estados:** `EN VUELO` muestra el porcentaje y los milisegundos transcurridos hasta ese punto del trayecto. `COMPLETADO` conserva el recorrido completo con 100 % y la duración total. `EN ESPERA` indica que el electrón todavía no inicia su tramo. Un electrón que corresponde a un span fallido se marca con anillo rojo y, al llegar, usa el estado `ERROR`.
- **Identidad visual:** los primeros 17 electrones usan 17 siluetas base distintas, todas con esquinas o puntas suavizadas: círculo, cuadrado, hexágono, pentágono, heptágono, octágono, rombo, triángulo y estrellas de cuatro, cinco, seis, siete y ocho puntas, además de cuatro estrellas ahuecadas. Si una ejecución tiene más de 17 electrones, las siguientes reutilizan una familia de silueta con rotación, proporción y orientación distintas.
- **Ids:** en una sesión de reproducción los ids son `E-001`, `E-002`, … en orden de salida. En modo EN VIVO cada electrón nuevo recibe el siguiente id de la sesión; al refrescar la página la numeración de la nueva sesión comienza de nuevo.
- **Color:** el borde, el halo y el progreso del electrón usan el color del bloque destino. En la tienda de ejemplo hay seis destinos con color, por lo que hay seis colores de electrón; los electrones que comparten destino comparten color, pero no forma ni id.
- **Grabación y vivo:** en grabación el electrón sigue el intervalo real padre→hijo de cada llamada. En vivo cada hijo crea su electrón con un vuelo visual acotado; la bandeja y el inspector se actualizan sin recargar la página. El inspector del bloque activo no se reemplaza solo: selecciona un electrón para cambiar a su ficha y vuelve a seleccionar un bloque cuando quieras volver al inspector del sistema.

## CLI

```text
python magatagraph.py validar  [--entrada sistema.md]
python magatagraph.py construir [--entrada sistema.md] [--salida dist/index.html] [--demo grabaciones/demo.jsonl]
python magatagraph.py servir   [--entrada sistema.md] [--puerto 8765] [--demo ...] [--vivo ...] [--salida ...] [--abrir]
python magatagraph.py iniciar  DESTINO
```

- `construir` sin `--demo` o con un archivo inexistente genera el mapa sin grabación (visor vacío pero funcional).
- `servir` compila el HTML al arrancar, lo sirve en `http://127.0.0.1:PUERTO/`, expone `/api/estado` y abre SSE en `/api/eventos`. Solo escucha en `127.0.0.1`.
- En una página abierta por HTTP, si no hay demo, el botón de reproducción queda deshabilitado hasta que llegue actividad; al primer evento cambia a EN VIVO.

## Probar

Desde `MagataGraph`:

```powershell
python -m unittest discover -s pruebas -v
node _qa/cdp_smoke.mjs
node _qa/cdp_electrones.mjs
node _qa/cdp_live.mjs
node _qa/cdp_crawler.mjs
node _qa/cdp_control.mjs
node _qa/cdp_control_live.mjs
```

| Prueba | Qué cubre | Resultado en esta máquina |
|---|---|---|
| `pruebas/test_magatagraph.py` | Manifiesto y demo, referencia rota, anidación y errores, `async`, proyecto nuevo, HTML autocontenido, SSE real en loopback, hilos, generadores y manifiesto de controles | 11 pruebas, todas pasan |
| `pruebas/test_crawler.py` | Política de URLs relativas, fragmentos y esquemas; crawl HTTP real contra el sitio local, jerarquía de 31 spans, traza y construcción del grafo | 2 pruebas, todas pasan; 13 en total |
| `_qa/cdp_smoke.mjs` | Chrome real sobre `file://`: estructura, 13 muestras de sincronía electrón→activación, selección, inspector, conexiones, pausa, velocidades por preset y por campo numérico, límites, reinicio, zoom y consola | `SMOKE_OK`, 0 errores de consola |
| `_qa/cdp_electrones.mjs` | Demo: catálogo de 17 formas, 6 colores de destino, selección real de E-003 en el mapa, avance y estado completado en el inspector, electrón futuro seleccionable, activación con teclado, bandeja y consola | `ELECTRONES_OK`, 0 errores de consola |
| `_qa/cdp_live.mjs` | Proyecto recién creado → `servir` → `app.py` → EN VIVO sin recargar: el electrón viaja en el mapa y en la bandeja, el destino sigue inactivo, se enciende al llegar, terminan los 3 spans y el chip completado conserva su ficha | `LIVE_OK`, 0 errores de consola |
| `_qa/cdp_crawler.mjs` | Grafo real del crawler: portada MagataGraph, 7 bloques, 6 aristas, 30 electrones, E-009 en vuelo hacia Hacer fetch HTTP con 30 % de avance, inspector EN VUELO → COMPLETADO, bandeja sin solapar el mapa y consola | `CRAWLER_OK`, 0 errores de consola |
| `_qa/cdp_control.mjs` | Grafo de controles: 14 bloques, 18 aristas con 7 tipos, 30 electrones, lazos de recursión visibles, todos los tipos activos durante la reproducción, hasta dos llamadas paralelas simultáneas, inspección de retorno y error | `CONTROL_OK`, 0 errores de consola |
| `_qa/cdp_control_live.mjs` | Servidor SSE real sobre la demo de controles: 30 electrones, los 7 tipos activos, hasta 6 en vuelo, selección de electrón fallido EN VUELO → `ERROR`, panel del bloque con el error contabilizado, cierre limpio | `CONTROL_LIVE_OK`, 0 errores de consola |

Los scripts de `_qa` son utilidades de desarrollo para esta máquina: usan Chrome en `C:\Program Files\Google\Chrome\Application\chrome.exe` y CDP por loopback. No son necesarios para usar el toolkit. La suite Python usa solo la biblioteca estándar.

Capturas verificadas en esta sesión: [flujos de control](previews/magatagraph-controles.png), [electrón de error en vivo](previews/magatagraph-control-en-vivo.png), [crawler con E-009 en vuelo](previews/magatagraph-crawler.png), [crawler con E-009 completado](previews/magatagraph-crawler-completado.png), [portada de la tienda](previews/mapa-portada.png), [electrón E-003 en vuelo](previews/mapa-electron-en-vuelo.png), [electrón E-003 completado](previews/mapa-electron-completado.png), [modo EN VIVO real](previews/mapa-en-vivo.png). Los nombres antiguos de esas capturas son solo nombres de archivo; el visor ya muestra MagataGraph.

## Estructura

```text
MagataGraph/
├─ magatagraph.py                     # CLI: validar, construir, servir, iniciar
├─ sistema.md                  # manifiesto de la tienda de ejemplo
├─ ejemplos/tienda/app.py      # lógica de negocio real, instrumentada
├─ ejemplos/crawler/
│  ├─ app.py                   # crawler BFS real e instrumentado
│  ├─ sitio_demo.py            # sitio local de seis páginas para el demo
│  ├─ sistema.md               # 7 bloques y 6 flujos del crawler
│  ├─ grabaciones/demo.jsonl   # 31 llamadas reales de una corrida local
│  └─ dist/index.html          # grafo del crawler listo para abrir
├─ ejemplos/control/
│  ├─ app.py                   # ramas, bucles, recursión, error, async, generador e hilos
│  ├─ sistema.md               # 14 bloques y 18 flujos tipados
│  ├─ grabaciones/vivo.jsonl   # 44 eventos / 22 ejecuciones reales
│  └─ dist/index.html          # mapa de controles listo para abrir
├─ grabaciones/demo.jsonl      # 42 eventos / 21 ejecuciones
├─ dist/index.html             # demo autocontenida para abrir directamente
├─ magatagraph/
│  ├─ modelo.py                # parser Markdown, validación, layout, dimensiones
│  ├─ runtime.py               # MagataGraph, @bloque, paso(), en_hilo(), JSONL, contextvars
│  ├─ constructor.py           # grabación + plantilla + CSS + JS → HTML único
│  ├─ servidor.py              # HTTP local, SSE y seguimiento incremental del JSONL
│  ├─ activos/                 # plantilla.html, estilos.css, visor.js (SVG vanilla)
│  └─ plantillas/              # sistema-inicial.md y app-inicial.py
├─ pruebas/test_magatagraph.py   # suite sin dependencias
├─ pruebas/test_crawler.py         # política de URLs + crawl real → grafo
├─ _qa/                        # pruebas de navegador con Chrome/CDP
├─ previews/                   # capturas del prototipo
├─ README.md
└─ INVESTIGACION.md
```

## Límites y siguientes pasos

Este es un prototipo funcional y deliberadamente pequeño:

- **El crawler es didáctico.** Lee HTML estático con `urllib` y `HTMLParser`, sigue solo enlaces `<a>` del mismo host y no ejecuta JavaScript ni interpreta políticas de rastreo. No pretende ser un crawler de producción.
- **No adivina la arquitectura.** El mapa semántico se escribe a mano; un LLM o Tree-sitter pueden proponer borradores más adelante, pero no están integrados.
- **El emisor incluido es Python.** El visor y el protocolo JSONL son independientes del lenguaje; publicar los mismos eventos desde Node, Go, Java u otro runtime requiere un adaptador pequeño que todavía no existe.
- **No hay integración con OpenTelemetry todavía.** El formato propio es un subconjunto conceptual de spans. El siguiente paso natural es un exportador OTLP/JSON o un puente desde el Collector.
- **La propagación cubre la cadena de llamadas dentro del mismo contexto y los hilos creados con `rt.en_hilo`.** `contextvars` funciona con `async`/`await` y generadores. Hilos creados por fuera del runtime o procesos nuevos necesitan su propio adaptador; `rt.en_hilo` no sustituye a un pool de alto rendimiento.
- **Los flujos ilustran la ejecución, no la garantizan.** MagataGraph no analiza estáticamente el código para deducir el control: el manifiesto describe los caminos posibles y los spans reales dicen cuál se recorrió. Un `if` no ejecutado no enciende su rama; una arista no declarada no se inventa.
- **EN VIVO muestra lo nuevo.** El servidor comienza a leer al final del archivo cuando el navegador se conecta. El visor conserva en memoria hasta 400 ejecuciones terminadas; al refrescar la página empieza una sesión limpia. No hay base de datos ni historial.
- **Sin autenticación ni multiusuario.** Está pensado para desarrollo local; el servidor solo escucha en loopback.
- **Interfaz validada a 1440×900.** No se probó en móvil ni en otros tamaños.
- **No se midió rendimiento con miles de nodos.** Para grafos grandes convendría zoom semántico, agrupación por módulos y un layout automático más elaborado.
- **El toolkit se copia al crear el proyecto.** No hay paquete instalable ni actualización automática de proyectos anteriores.

Ruta de crecimiento recomendada: (1) usar el esqueleto en un proyecto real; (2) añadir un validador que avise de ids usados en el código pero ausentes en `sistema.md`; (3) integrar spans de OpenTelemetry; (4) añadir un inventario con Tree-sitter o AST; (5) pedir a un LLM borradores de `explica`/`hace` y revisarlos; (6) solo si el grafo crece, evaluar React Flow, Svelte Flow o Cytoscape en lugar del SVG propio.

## Investigación relacionada

El informe [INVESTIGACION.md](INVESTIGACION.md) resume herramientas de mapas de código, trazas, visualización de ejecución, programación en flujos, máquinas de estado y librerías de diagramas; incluye qué aporta cada una, sus límites y las fuentes oficiales consultadas.
