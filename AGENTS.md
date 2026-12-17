# MagataGraph · guía para agentes de código

> **Empieza aquí.** Este archivo es el contrato operativo de MagataGraph: qué sabe hacer el toolkit, cómo se describe un grafo, cómo se conecta con código real y cómo se comprueba. Está pensado para que un agente pueda construir o ampliar un proyecto sin adivinar.

MagataGraph convierte un manifiesto Markdown (`sistema.md`) en un mapa semántico SVG y lo alimenta con la ejecución real del programa. Cada llamada instrumentada produce un **electrón** seleccionable que viaja por una conexión, deja ver su recorrido y muestra cuánto tardó.

## 1. Lo mínimo que debes saber

- **Lenguaje del toolkit:** Python 3.10+ y JavaScript vanilla dentro de un HTML autocontenido. Sin dependencias externas, sin build y sin base de datos.
- **La fuente semántica es texto:** bloques y conexiones viven en `sistema.md`. Los IDs del manifiesto deben coincidir con los que usas al instrumentar.
- **La verdad del movimiento es la traza:** `@rt.bloque("id")` o `with rt.paso("id"):` escriben eventos JSONL de inicio y fin. Sin ejecución no hay electrones.
- **No es análisis estático ni OpenTelemetry:** muestra lo que realmente se ejecutó en una grabación o en una sesión local. No descubre llamadas por leer el AST.
- **Empieza por un ejemplo:** `ejemplos/control/` cubre casi todos los patrones de control; `ejemplos/crawler/` es una aplicación real; la raíz contiene la demo de tienda.
- **Hay dos experiencias:** el toolkit de mapas de ejecución (secciones 1–6) y **MagataGraph Lab** (sección 7), un prototipo didáctico de señal y control con su propio visor autocontenido.

## 2. Crear un proyecto y verlo funcionar

Desde la raíz de este repositorio:

```powershell
python magatagraph.py iniciar ../mi-sistema
cd ../mi-sistema
```

`iniciar` crea un proyecto autónomo con `magatagraph.py`, el paquete `magatagraph/`, `sistema.md`, `app.py`, `grabaciones/`, `.gitignore` y `LEEME.md`. No copia los ejemplos ni necesita instalar nada.

**Modo en vivo.** En una terminal queda el servidor escuchando; en otra ejecuta el programa:

```powershell
# Terminal A
python magatagraph.py servir --abrir

# Terminal B, dentro del mismo proyecto
python app.py
```

Abre `http://127.0.0.1:8765`. El mapa recibe por SSE los eventos nuevos. Si ejecutas `app.py` antes de abrir el visor, esos eventos ya son pasado: verás la película solo si construyes una demo con ellos.

**Modo grabado, un HTML para compartir:**

```powershell
python app.py
python magatagraph.py construir --demo grabaciones/vivo.jsonl
# Abre dist/index.html en un navegador; no requiere servidor.
```

La traza se añade al archivo. Para una grabación limpia usa un archivo nuevo o vacía `grabaciones/vivo.jsonl` antes de ejecutar.

## 3. El manifiesto `sistema.md`

El formato es deliberadamente corto:

```markdown
# Facturas bajo control
> Resume en una frase qué entra, qué decide y qué sale.

# Bloques

## facturas.recibir · Recibir factura
- rol: ENTRADA
- explica: Convierte el documento en una solicitud trazable.
- hace: Toma el archivo original y prepara sus datos.
- recibe: archivo
- devuelve: borrador
- fuente: app.py
- color: #6d28d9
- pos: 80,200

## facturas.validar · Validar factura
- rol: NÚCLEO
- explica: Comprueba importes antes de continuar.
- hace: Valida el borrador y lo entrega al registro.
- recibe: borrador
- devuelve: factura válida
- fuente: app.py
- color: #1d4ed8
- pos: 420,200

# Flujos

## facturas.recibir -> facturas.validar · revisión
- tipo: llamada
- explica: La factura ya está lista para validarse.
- dato: borrador
- ms: 480
```

### Bloques y campos

- Encabezado: `## id · Etiqueta` (también se acepta `|`). El ID admite letras, números, `_`, `.` y `-`.
- Campos principales: `rol`, `etiqueta`, `explica` (idea en lenguaje sencillo), `hace` (descripción operativa), `recibe`, `devuelve`, `fuente`, `color`, `pos`/`x`/`y`.
- `color` es `#RRGGBB`; el valor por defecto es `#0f766e`.
- `pos: x,y` coloca el bloque. Si falta algún bloque por colocar, se calcula un layout por capas; si todos tienen posición, se respeta.
- Cualquier otra clave se conserva y aparece en el inspector como **Notas del manifiesto**. Úsala para metadatos propios.
- Un mismo ID puede usarse en varias ejecuciones; representa el mismo concepto del sistema.

### Conexiones y tipos

Un flujo se declara con `## origen -> destino · etiqueta`. Campos: `tipo`, `etiqueta`, `explica`, `dato`, `ms`. `tipo` vale `flujo` por defecto y `ms` debe ser un entero positivo.

| `tipo` | Cuándo se dibuja | Cómo declararlo |
|---|---|---|
| `flujo` | Tránsito genérico de datos | `origen -> destino`, sin tipo o con `tipo: flujo` |
| `llamada` | Padre activo que llama a un hijo | `padre -> hijo`, `tipo: llamada` |
| `rama` | Solo el camino condicional que se ejecutó | `decision -> rama_aprobada` y `decision -> rama_rechazada`, ambas `tipo: rama` |
| `bucle` | La misma arista se usa en iteraciones sucesivas del padre | `iterador -> cuerpo`, `tipo: bucle` |
| `recursion` | Una función se llama a sí misma | `factorial -> factorial`, `tipo: recursion` |
| `retorno` | Hijo que devuelve el control con éxito | `hijo -> padre`, `tipo: retorno` |
| `error` | Hijo que termina fallando y devuelve el control al padre | `hijo -> padre`, `tipo: error` |
| `paralelo` | Dos o más hijos tienen tiempos de ejecución solapados | `lanzador -> tarea_a` y `lanzador -> tarea_b`, `tipo: paralelo` |

Puedes declarar varias aristas entre el mismo par si cambian `tipo` o `etiqueta`: por ejemplo `padre -> hijo` como `llamada`, `hijo -> padre` como `retorno` y otra como `error`. Para que se vean los vuelos de ida y vuelta, declara ambas direcciones. Los autoenlaces se dibujan como lazadas exteriores.

La validación del manifiesto es intencionalmente pequeña: bloques no vacíos, IDs únicos, colores válidos, posiciones completas, extremos de flujo existentes, `ms` positivo y sin duplicados de `(origen, destino, tipo, etiqueta)`. Los ciclos y autoenlaces son válidos. Para comprobar sin construir usa `python magatagraph.py validar --entrada sistema.md`.

## 4. Instrumentar código Python

La API completa vive en `magatagraph/runtime.py`:

```python
from magatagraph.runtime import MagataGraph

rt = MagataGraph()  # escribe grabaciones/vivo.jsonl
```

Puedes pasar una ruta explícita a `MagataGraph("grabaciones/mi.jsonl")` o definir el entorno `MAGATAGRAPH_TRAZA`. El runtime usa un lock y añade una línea JSON por evento.

### Llamadas normales, excepciones y contexto

```python
@rt.bloque("pago.autorizar")
def autorizar(pedido):
    return cobrar(pedido)          # si cobrar está decorado, es hijo de autorizar

@rt.bloque("pago.cobrar")
def cobrar(pedido):
    if not pedido.get("tarjeta"):
        raise ValueError("falta la tarjeta")
    return "aprobado"
```

- El padre de un span es el último bloque decorado activo en ese contexto. Para que haya relación, **llama al hijo desde dentro del padre**.
- El retorno normal deja `ok: true`. Una excepción que escapa de la función deja `ok: false`, guarda `error: "Tipo: mensaje"` y también marca a los ancestros que se desenrollan.
- Un `try/except` dentro del padre puede capturar el error: el hijo queda fallido y el padre puede terminar correctamente.
- `with rt.paso("bloque.id", nombre="opcional"):` marca cualquier región de código sin decorar una función.
- `rt.bloque("id", nombre="Etiqueta de la llamada")` permite un nombre visible distinto del ID.

### `async`, generadores e hilos

El mismo decorador reconoce funciones normales, corrutinas (`async def`), generadores (`yield`) y generadores asíncronos (`async def` + `yield`).

```python
import asyncio

@rt.bloque("async.tarea")
async def tarea(retraso):
    await asyncio.sleep(retraso)

@rt.bloque("async.lanzar")
async def lanzar():
    return await asyncio.gather(tarea(0.15), tarea(0.06))

@rt.bloque("ciclo.iterar")
def vueltas():
    for n in range(3):
        yield n

@rt.bloque("hilos.lanzar")
def lanzar_hilos():
    hijos = [rt.en_hilo(tarea_en_hilo, n, nombre=f"obrero-{n}") for n in range(3)]
    for hilo in hijos:
        hilo.join()

@rt.bloque("hilos.trabajar")
def tarea_en_hilo(n):
    ...
```

- Las corrutinas lanzadas con `asyncio.gather` o `asyncio.create_task` comparten bucle y contexto; sus intervalos solapados se muestran como paralelos.
- `rt.en_hilo(funcion, *args, nombre=None, **kwargs)` copia el contexto actual, arranca un `threading.Thread` daemon y lo devuelve. Haz `join()` o espera dentro del padre.
- Un generador decorado mantiene abierto su span mientras se consume. Si el consumidor lo abandona, el wrapper lo cierra y registra el fin.
- Un hilo creado directamente con `threading.Thread` no hereda el padre automáticamente. Usa `rt.en_hilo` si quieres que sea hijo del bloque que lo lanza.

### Traer actividad desde otro lenguaje

No hay adaptador OTel incluido, pero el protocolo es JSONL y se puede emitir desde cualquier lenguaje. Escribe un objeto por línea, con milisegundos de época (float) para los tiempos:

```json
{"tipo":"inicio","id":"a1b2c3d4e5f60718","padre":null,"bloque":"entrada.recibir","nombre":"Recibir","inicio":1790000000000.0,"hilo":"main"}
{"tipo":"inicio","id":"b1c2d3e4f5061728","padre":"a1b2c3d4e5f60718","bloque":"nucleo.procesar","nombre":"Procesar","inicio":1790000000012.0,"hilo":"main"}
{"tipo":"fin","id":"b1c2d3e4f5061728","bloque":"nucleo.procesar","fin":1790000000060.0,"ok":true,"error":null}
{"tipo":"fin","id":"a1b2c3d4e5f60718","bloque":"entrada.recibir","fin":1790000000082.0,"ok":true,"error":null}
```

El visor empareja por `id` y usa los intervalos reales para situar los vuelos; `ms` regula la duración visual de los retornos y de las animaciones en vivo. Si un idioma no puede escribir el archivo incrementalmente, puede emitir el JSONL y luego construirlo como grabación.

## 5. Las capacidades que debes aprovechar

| Capacidad | Cómo se activa | Qué obtienes |
|---|---|---|
| Mapa semántico | Bloques y flujos en `sistema.md` | Título, resumen, rol, explicación, contrato de entrada/salida, fuente, color, notas, layout y conexiones navegables |
| Grabación reproducible | `construir --demo archivo.jsonl` | HTML único con reproducción temporal, pausa, reinicio, arrastre y velocidad |
| Actividad en vivo | `servir` + `python app.py` | Nuevos spans por SSE; el visor cambia a modo EN VIVO sin recargar |
| Electrones con identidad | Cualquier span hijo con un flujo padre→hijo declarado | ID de sesión `E-001`, `E-002`…, forma única, color del nodo destino, ruta, progreso, tiempos y estado |
| Inspección del electrón | Clic en el electrón del mapa o en su chip de la bandeja | Origen→destino, porcentaje de avance, tiempo transcurrido, duración, span y si está EN ESPERA, EN VUELO, COMPLETADO o con ERROR |
| Flujos de control | Instrumentación + tipos de conexión | Llamadas, retornos, ramas, bucles, recursión, errores y paralelismo con trazos y colores distintos |
| Navegación del grafo | Arrastrar el fondo, rueda, botones del mapa o teclado | Pan, zoom, centrar; seleccionar bloque o electrón cambia el inspector |
| Crawler web real | `ejemplos/crawler/` | Búsqueda en anchura con `urllib`, extracción de enlaces y política de mismo host, profundidad, cupo y tiempo |
| Proyecto nuevo | `python magatagraph.py iniciar ../nombre` | Toolkit copiado, plantilla mínima y dos formas de visualización |
| Cero instalación | Python estándar + navegador | Los HTML construidos se abren con `file://`; el servidor en vivo usa solo `127.0.0.1` |

### Detalles finos que conviene conocer

- **17 formas redondeadas:** círculo, cuadrado, hexágono, pentágono, heptágono, octágono, rombo, triángulo y familias de estrellas y estrellas ahuecadas. Si un recorrido supera 17 electrones, las formas se reutilizan con rotación y proporción para mantener las identidades distinguibles.
- **Color por destino:** el electrón toma el color del bloque al que viaja, no el del origen. El inspector muestra la forma y el color exactos.
- **Varios hijos:** la grabación reparte el tiempo del padre entre sus hijos. Un electrón de llamada vuela mientras el padre está activo esperando; al terminar el hijo, el tiempo vuelve a contar para el padre.
- **Retorno y error:** un hijo con `ok: false` marca error. Para ver el vuelo de regreso debe existir un flujo `hijo -> padre` de tipo `retorno` o `error`; MagataGraph lo usa si está declarado.
- **Paralelo real:** el tipo `paralelo` se aprecia cuando hay solapamiento temporal y la arista está declarada; no convierte por sí solo una ejecución secuencial en paralela.
- **Velocidad:** los botones ofrecen 0.5×, 1×, 2× y 4×; el campo admite un valor personalizado entre 0.1× y 20×. En vivo la línea de tiempo y la velocidad quedan deshabilitadas.
- **En vivo es efímero:** SSE empieza en el tamaño actual de la traza; no manda eventos anteriores. En vivo se conservan hasta 5000 spans en catálogo y 400 terminados para no crecer sin límite.
- **Un HTML autocontenido:** CSS, JavaScript, grafo y grabación quedan embebidos; se puede enviar o abrir sin servidor. Para editar el mapa hay que editar `sistema.md` y reconstruir.

## 6. Ejemplos del repositorio

| Ejemplo | Qué demuestra | Cifras de su demo | Cómo ejecutarlo |
|---|---|---|---|
| [`ejemplos/control/`](ejemplos/control/) | `if/elif/else`, `for` con `continue`/`break`, factorial recursivo, `try/except` con respaldo, `asyncio.gather`, generador y tres hilos | 14 bloques, 18 flujos tipados, 22 ejecuciones, 30 electrones | `python ejemplos/control/app.py`; su traza está en `ejemplos/control/grabaciones/vivo.jsonl` |
| [`ejemplos/crawler/`](ejemplos/crawler/) | Fetch HTTP real, HTMLParser, resolución de URLs, filtro de mismo host, cola BFS y límites | 7 bloques, 6 flujos, 31 llamadas, 30 electrones | `python ejemplos/crawler/app.py` o apuntarlo a otra URL con `--url`, `--max-paginas`, `--profundidad`, `--timeout` |
| [`sistema.md`](sistema.md) + [`ejemplos/tienda/app.py`](ejemplos/tienda/app.py) | Flujo de negocio con ramas de éxito, rechazo y notificación | 7 bloques, 8 flujos, 21 ejecuciones | `python ejemplos/tienda/app.py`; demo en `grabaciones/demo.jsonl` |

Los tres HTML ya construidos están en `ejemplos/control/dist/index.html`, `ejemplos/crawler/dist/index.html` y `dist/index.html`. Para regenerar una demo desde la raíz:

```powershell
python magatagraph.py construir --entrada ejemplos\control\sistema.md --salida ejemplos\control\dist\index.html --demo ejemplos\control\grabaciones\vivo.jsonl
python magatagraph.py construir --entrada ejemplos\crawler\sistema.md --salida ejemplos\crawler\dist\index.html --demo ejemplos\crawler\grabaciones\demo.jsonl
python magatagraph.py construir --entrada sistema.md --salida dist\index.html --demo grabaciones\demo.jsonl
```

El crawler solo hace peticiones a la URL que le indiques; para una prueba local usa `ejemplos/crawler/sitio_demo.py`. Es un ejemplo educativo de BFS, no un sustituto de un crawler de producción.

## 7. MagataGraph Lab: señal y control

**Qué es.** Un prototipo visual e interactivo para estudiar un lazo de control de un robot balancín. Tiene tres mapas oscuros: *Lazo completo*, *PID por dentro* y *Arranque seguro*. Los electrones transportan cargas útiles con unidades y las variables de la izquierda se encienden cuando la señal llega a su nodo. Es una experiencia didáctica independiente: sus datos están curados a mano, **no** los deduce el runtime ni el parser de `sistema.md`.

**Abrir o reconstruir.** No necesita servidor ni instalar nada:

```powershell
# Abrir directamente en el navegador
laboratorio\senal\dist\index.html

# Reconstruir el HTML único tras editar datos, CSS, JS o HTML
python -m laboratorio.senal.construir
# También: python -m laboratorio.senal.construir ruta\salida.html
```

| Mapa | Qué enseña | Contenido |
|---|---|---|
| **Lazo completo** | Cómo una inclinación viaja por sensor, fusión, error, PID, saturación, actuador y planta hasta realimentar la siguiente inclinación | 11 nodos, 11 electrones, 12 símbolos; `θₖ`, `eₖ` y `u_raw` se crean durante la muestra; `u_sat`, `τₖ` y `θₖ₊₁` aún esperan |
| **PID por dentro** | P responde al error presente, I lo acumula en el tiempo y D mide su pendiente; cada término es una variable con unidades | 12 nodos, 14 electrones, 13 símbolos; constantes `Kₚ`, `Kᵢ`, `K_d`, `Δt`, `I_max`; ejemplo numérico `P=21.840 %`, `I=12.468 %`, `D=8.400 %`, `u_raw=42.708 %` |
| **Arranque seguro** | Primero energía, después postura, después calibración; las ramas rojas discontinuas son alternativas que **no** se recorrieron | 8 nodos, 7 conexiones, 5 electrones; `V_bat ≥ 10.8 V`, `|θ₀| ≤ 0.35 rad`, `β ← −media(ω_reposo)` y luego `on ← 1` |

**Cómo interactuar.**

- Cambia de pestaña en la barra superior; cada mapa arranca su propia reproducción. Haz clic en nodos, variables de la señal o chips/electrones para cambiar el inspector derecho. El inspector muestra explicación sencilla, ecuación, desarrollo técnico, unidades, origen, consumidores y capas desplegables.
- Los controles inferiores reproducen o pausan, reinician, mueven la línea de tiempo y eligen velocidad `0.5×`, `1×`, `2×` o `4×`. Con el foco en la página, `Espacio` también reproduce o pausa.
- En el mapa del lazo, el nodo PID ofrece **«Abrir el PID por dentro»**; en el mapa del PID, el nodo suma ofrece **«Volver al lazo completo»**. En el arranque, al seleccionar una variable o nodo se resalta el tramo relacionado; las ramas alternativas se muestran apagadas.
- El mapa permite arrastrar el fondo, acercar con rueda o botones `+`/`−` y reencuadrar con el botón central.

**Dónde se edita.**

| Archivo | Responsabilidad |
|---|---|
| `laboratorio/senal/datos.py` | Única fuente de verdad: `construir_datos()` devuelve `orden`, `grafos`, nodos, aristas, electrones, variables, textos, valores y utilidades como `payload()` y `param_node()`; los tres mapas se ensamblan con `main_graph()`, `pid_graph()` y `start_graph()` |
| `laboratorio/senal/construir.py` | Inyecta datos JSON, CSS y JS en un único HTML y lo guarda en `dist/index.html` |
| `laboratorio/senal/activos/instrumento.html` | Estructura, cabecera con marca LAB · 0.6 y paneles |
| `laboratorio/senal/activos/instrumento.css` | Tema oscuro azul-petróleo, tipografía y estados |
| `laboratorio/senal/activos/instrumento.js` | Escena SVG, 17 formas de electrón, reproducción, variables que nacen con su señal, inspector, capas, zoom y enlaces entre grafos |

**Si lo amplías:** edita primero `datos.py` (o añade un grafo y regístralo en `construir_datos()`), reconstruye y añade pruebas en `pruebas/test_laboratorio.py`. Valores, ecuaciones y textos deben ser coherentes entre nodo, electrón, variable e inspector. El laboratorio no guarda el estado en red ni ejecuta código del usuario; es una visualización didáctica preparada, no un simulador numérico general.

## 8. Referencia de la CLI

| Comando | Opciones útiles | Resultado |
|---|---|---|
| `python magatagraph.py validar` | `--entrada sistema.md` | Código 0 y resumen si el manifiesto es válido; código 2 si hay un error de mapa |
| `python magatagraph.py construir` | `--entrada`, `--salida dist/index.html`, `--demo grabaciones/demo.jsonl` | HTML autocontenido y resumen de bloques, flujos y tramos |
| `python magatagraph.py servir` | `--entrada`, `--puerto 8765`, `--demo`, `--vivo grabaciones/vivo.jsonl`, `--salida`, `--abrir` | Servidor local HTTP + SSE en `127.0.0.1`; sirve el mapa y escucha la traza nueva |
| `python magatagraph.py iniciar` | `../mi-proyecto` como argumento posicional | Copia el toolkit y las plantillas a una carpeta nueva o vacía |

Los errores esperados de manifiesto o grabación se imprimen como `Error: ...` y devuelven código 2. `iniciar` devuelve error si el destino ya existe y tiene contenido.

## 9. Mapa del código y cómo extenderlo

| Archivo | Responsabilidad |
|---|---|
| `magatagraph.py` | CLI y códigos de salida |
| `magatagraph/modelo.py` | Parser y validación de `sistema.md`, layout y dimensiones |
| `magatagraph/runtime.py` | Decorador, contexto, corrutinas, generadores, hilos y escritura JSONL |
| `magatagraph/constructor.py` | Lectura de trazas, asociación por ID, HTML único y creación de proyectos |
| `magatagraph/servidor.py` | HTTP local, estado y flujo SSE |
| `magatagraph/activos/visor.js` | Grafo SVG, reproducción, electrones, inspector, navegación y SSE |
| `magatagraph/activos/estilos.css` | Sistema visual y estados animados |
| `magatagraph/activos/plantilla.html` | Estructura semántica y logo embebido |
| `magatagraph/plantillas/` | `sistema.md` y `app.py` mínimos que copia `iniciar` |
| `laboratorio/senal/` | Laboratorio de señal y control: datos, empaquetador, activos y HTML generado |

**Si añades un patrón de control:** actualiza la tabla de tipos del manifiesto, el trazado y color en `visor.js`, los estilos si hace falta, un ejemplo en `ejemplos/control/`, esta guía y las pruebas/QA.

**Si añades un lenguaje o exportador:** emite el mismo JSONL de inicio/fin y pásalo a `construir`. Mantén `id` y `padre`; los demás campos de presentación son opcionales.

**Si cambias la versión:** actualiza `__version__` en `magatagraph/__init__.py`, `VERSION` en `laboratorio/senal/datos.py` si cambia el laboratorio, el valor esperado en `pruebas/test_magatagraph.py`, `CHANGELOG.md`, la insignia del README, reconstruye las tres demos y el laboratorio, y crea commit y tag anotado `vX.Y.Z`.

**Si añades un ejemplo:** crea su `sistema.md`, instrumenta el programa, genera una demo JSONL, construye su HTML y añade una fila a la tabla de ejemplos y una prueba si aporta un patrón nuevo.

## 10. Verificar antes de decir que está listo

```powershell
python -m unittest discover -s pruebas -v
```

Son 17 pruebas: manifiesto, errores, runtime con anidamiento, excepciones, async, generadores e hilos, SSE, crawler real, construcción, andamiaje y coherencia del laboratorio. Las auditorías de navegador están en `_qa/`: `cdp_smoke.mjs`, `cdp_electrones.mjs`, `cdp_live.mjs`, `cdp_crawler.mjs`, `cdp_control.mjs`, `cdp_control_live.mjs` y `cdp_pid.mjs`; usan Chrome/Node en Windows y generan las capturas de `previews/`. Si tocas el visor, ejecuta las que correspondan además de las pruebas unitarias.

Las capturas de referencia están en `previews/`; el diseño se validó a 1440×900. Los límites conocidos: no hay autenticación ni acceso remoto, no es un APM de producción, no sustituye a OpenTelemetry, no analiza código estáticamente y un proyecto creado con `iniciar` no se actualiza solo cuando evoluciona este repositorio.
