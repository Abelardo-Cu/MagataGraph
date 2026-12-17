# De la idea al prototipo: investigación sobre mapas vivos de software

**Pregunta:** ¿existe una herramienta que convierta cualquier código en un grafo semántico, mueva los datos en tiempo real con una velocidad significativa y además sea tan sencilla de usar como escribir Markdown o programar con bloques?

**Respuesta corta:** no encontramos una sola herramienta que cubra bien las cuatro cosas a la vez. Sí existen piezas excelentes para cada capa. La combinación más simple que encontramos fue construir una capa semántica propia en Markdown, un emisor mínimo de trazas y un visor SVG autocontenido. Ese es el prototipo **MagataGraph** que acompaña a este informe.

Consulta de fuentes: **17 de diciembre de 2026**. Se revisaron documentación oficial, README y metadatos de GitHub. No se instalaron ni se hicieron benchmarks de las herramientas de terceros: las valoraciones de encaje son cualitativas y se basan en lo que cada proyecto declara y documenta. La disponibilidad y madurez de estos proyectos cambia rápido.

## 1. El hallazgo central

La idea mezcla tres productos distintos que suelen venderse por separado:

1. **Comprensión estática:** qué archivos, clases, funciones y dependencias existen, y qué significan para una persona.
2. **Observabilidad dinámica:** qué se ejecutó, cuándo, quién fue padre de quién, cuánto tardó y por qué camino pasó una solicitud.
3. **Lenguaje visual:** cómo convertir eso en una escena comprensible, con anillos, pulsos o puntos que viajan por conexiones.

Las herramientas de mapas de código suelen ser fuertes en (1) y estáticas. Las de trazas son fuertes en (2) pero no saben qué significa tu negocio. Las de flujos son fuertes en (3) pero normalmente exigen que construyas la aplicación dentro de ellas. Unir las tres capas no requiere un producto gigante; requiere un contrato pequeño entre ellas. En MagataGraph ese contrato son los **ids de bloque** que aparecen en `sistema.md` y en los spans de ejecución.

## 2. Mapas semánticos: lo más cercano a la idea

| Herramienta | Qué aporta | Límite para nuestra idea |
|---|---|---|
| **Understand Anything** (KnowifyLab) | Plugin para agentes de código que construye un grafo de archivos, funciones, clases y dependencias y lo muestra en un panel interactivo. Su README separa una parte estructural determinista (el mismo código produce la misma estructura) de una parte semántica con LLM: resúmenes en lenguaje sencillo, etiquetas, capas y recorridos guiados. Funciona con Claude Code, Codex, Cursor, Copilot, Gemini CLI y otros. | Es la referencia más directa para la capa semántica, pero necesita un agente de código y su flujo de instalación. No está pensado para mostrar la ejecución de tus funciones viajando por el grafo en tiempo real. Es más pesado que un HTML sin dependencias. |
| **DeepWiki-Open** (AsyncFuncAI) | Proyecto abierto que analiza repositorios de GitHub, GitLab o Bitbucket y genera documentación y diagramas visuales interactivos tipo wiki. El repositorio estaba activo en la consulta. | El resultado es una wiki estática generada con IA, no un visor de ejecución. Requiere configurar el generador y sus proveedores de modelos. No verifiqué la calidad de sus diagramas ni su instalación. |
| **Sourcetrail** | Buscador de código fuente interactivo libre, histórico y muy querido. | Su repositorio oficial está archivado; el último empuje observado fue el 13 de diciembre de 2021. Es una señal de mantenimiento, no de que no sirva, pero no es una base viva para un toolkit nuevo. |

**Code Wiki** de Google y **Floorplan** aparecieron en la conversación inicial como herramientas recientes de mapas generados por IA. En esta sesión no pude obtener una fuente primaria que verificara su estado actual, así que no las uso para fundamentar decisiones. Tómalas como pistas para explorar por tu cuenta, no como recomendaciones verificadas. Tampoco pude verificar el estado de CodeSee.

**Lección para el diseño:** la separación de Understand Anything es valiosa. La estructura y la intención semántica no son lo mismo. Un parser puede decirte que existe una función; solo una descripción humana o asistida por IA puede decir *para qué sirve en tu sistema*. En el prototipo dejamos la semántica en un archivo de texto que se revisa y versiona. Un LLM podría proponer borradores más adelante, pero la fuente de verdad seguiría siendo tu vocabulario.

## 3. Movimiento y ejecución: cómo se ve el sistema trabajando

### OpenTelemetry: el modelo de datos que conviene adoptar

OpenTelemetry define una **traza** como el registro del camino de una solicitud por una aplicación. Su unidad es el **span**: un tramo de trabajo con contexto de traza, identificador de span, identificador de padre, hora de inicio y hora de fin. La documentación oficial ejemplifica exactamente eso.

Es el estándar abierto más sólido para la capa de datos. No es un visor por sí mismo: para ver trazas necesitas instrumentación y un backend (por ejemplo, una UI compatible con OTLP). Tampoco conoce tus bloques de negocio. En MagataGraph usamos un JSONL propio con los mismos conceptos mínimos —`id`, `padre`, `inicio`, `fin`, `bloque`— para evitar dependencias en el prototipo. El formato está documentado en el [README](README.md) y es el puente natural hacia OTel.

### Kiali: la mejor referencia de "tráfico en movimiento"

Kiali visualiza la topología de una malla de servicios Istio: salud, latencia, errores, tráfico y **animación de tráfico**. Permite pausar la vista y reproducir un período. Es lo más parecido a la película que describías y una gran inspiración para colores de salud, panel lateral y replay.

Su límite es el dominio: funciona con servicios de una malla Istio, no con funciones de un programa arbitrario. Para el mapa de tu código no sirve directamente; para el vocabulario visual sí.

### Stately Inspector: estado y trazas, en vivo

Stately Inspector visualiza el estado de una aplicación. Está orientado a frontend con XState, pero su documentación declara que también puede trabajar con código backend y con otras soluciones de gestión de estado. Además permite inspeccionar trazas OpenTelemetry por OTLP/HTTP JSON mediante un relay local y deduce statecharts a partir de los spans.

Es una opción muy interesante si tus aplicaciones se modelan como **máquinas de estado y eventos**. Para código imperativo arbitrario, el modelo natural es el árbol de llamadas que implementamos; ambas visiones podrían convivir en el futuro.

### Visualizadores de ejecución y aprendizaje

- **VizTracer (Python):** herramienta de depuración y perfilado que registra y visualiza la ejecución de código Python a lo largo del tiempo. Es excelente para ver llamadas reales y cuellos de botella en Python. Su salida es una línea de tiempo de ejecución, no un mapa semántico de negocio, y se limita a Python.
- **Python Tutor:** visualiza paso a paso variables, objetos, punteros, estructuras de datos y marcos de pila. Es una herramienta didáctica para programas pequeños, no un observador de arquitectura o de tráfico de producción.
- **Gource:** muestra la historia de un repositorio como un árbol animado donde los archivos crecen y los desarrolladores participan. Es una "película" del repositorio, no de su ejecución; sirve como inspiración de narrativa visual y para explicar evolución del proyecto.
- **Glamorous Toolkit:** no es un visualizador enlatado sino un entorno de desarrollo moldeable basado en Smalltalk. Su idea central es que cada objeto o pregunta puede tener vistas hechas a medida y baratas de construir. Es la inspiración conceptual del inspector de MagataGraph: código, explicación, contrato, conexiones y métricas conviven para cada bloque. Su curva de aprendizaje es alta si no vienes de Smalltalk.

## 4. Pensar en flujos en lugar de solo en código

Si el objetivo es *construir* sistemas nuevos como redes de bloques, estas herramientas atacan directamente esa capa. Su limitación común es que el sistema vive dentro de la plataforma o del lenguaje de flujos.

- **Node-RED:** programación visual de bajo código orientada a eventos: un editor en el navegador donde los cables conectan nodos y los mensajes viajan entre ellos. Si decides que tus próximos sistemas serán flujos de eventos, Node-RED ya te da editor, runtime y ecosistema. No convierte mágicamente código existente en ese flujo.
- **Apache NiFi:** diseño de flujos de datos con trazabilidad de procedencia, contrapresión, entrega garantizada o tolerante a pérdida y control de prioridades. Muy fuerte para pipelines de datos; excesivo como esqueleto general de aplicaciones.
- **XState:** modela comportamiento complejo con máquinas de estado, statecharts y actores. El diagrama y la lógica pueden mantenerse alineados, y el inspector aporta la visión en vivo. Requiere pensar en estados y transiciones, no solo en funciones que se llaman.
- **Node-RED, NiFi y XState** son plataformas de ejecución. MagataGraph no compite con ellas: se coloca encima de código Python existente con una fricción mucho menor.

## 5. Piezas para construir el kit

| Pieza | Fortaleza | Papel en MagataGraph |
|---|---|---|
| **Tree-sitter** | Parser incremental con gramáticas para muchos lenguajes; convierte fuente en árboles sintácticos concretos. | No está integrado en el prototipo. Es la base recomendada para una futura extracción automática de funciones, clases y llamadas. No sustituye la semántica de negocio. |
| **Mermaid** | Convierte definiciones de texto en diagramas SVG o ASCII; se integra en Markdown y soporta flowchart, secuencia, clases, estados y más. | Excelente para documentación estática y para que un LLM proponga diagramas. No está pensado para puntos viajando según spans. MagataGraph redibuja un grafo interactivo propio en SVG. |
| **React Flow (xyflow)** | Librería muy pulida para interfaces de nodos y conexiones; el ecosistema xyflow incluye React Flow, Svelte Flow y Vue Flow. Permite nodos, aristas y paneles personalizados. | La mejor opción si el prototipo evoluciona a una aplicación web rica con edición de bloques. Hoy añadiría un bundler, React y dependencias; el prototipo usa SVG y JS vanilla para seguir siendo un único HTML. |
| **Graphviz** | Software clásico de visualización de grafos con lenguaje DOT y layouts automáticos muy probados. | Gran opción para diagramas generados por lotes y documentación. La interacción y animación en vivo no son su foco. |

Otras herramientas que vale la pena tener en el radar si el proyecto crece: **D3** para visualizaciones SVG personalizadas, **Cytoscape.js** para redes grandes con interacción y **ELK.js** para layout automático de grafos complejos. No las evaluamos en profundidad en esta ronda.

## 6. Comparación de encaje

Valoración cualitativa: ● buena cobertura, ◐ parcial, ○ fuera de su foco. "Simple" significa baja fricción para un individuo que quiere empezar hoy, no solo facilidad de uso una vez instalado.

| Opción | Mapa semántico | Actividad en vivo | Cualquier código | Simple de arrancar |
|---|---:|---:|---:|---:|
| Understand Anything | ● | ○ | ◐ (análisis estático) | ◐ (requiere agente de código) |
| OpenTelemetry + backend de trazas | ○ | ● | ● (instrumentando) | ○ (son varias piezas) |
| Kiali | ◐ (servicios) | ● | ○ (solo malla Istio) | ○ |
| Stately Inspector / XState | ◐ (estados) | ● | ◐ | ◐ |
| VizTracer | ○ | ● (línea de tiempo) | ○ (Python) | ● para Python |
| Python Tutor | ○ | ◐ (paso a paso) | ◐ | ● (didáctico) |
| Node-RED / NiFi | ● (si construyes ahí) | ● | ○ (reescribir en flujos) | ◐ |
| Glamorous Toolkit | ● (vistas propias) | ◐ (según lo que construyas) | ◐ | ○ (Smalltalk) |
| **MagataGraph (este prototipo)** | ● (curado a mano) | ● (Python + SSE) | ◐ (manifiesto abierto; emisor Python) | ● (sin dependencias) |

Ninguna fila es dominante en todo. La fila de MagataGraph es honesta sobre sus límites: no analiza código automáticamente ni instrumenta lenguajes que no sean Python.

## 7. Decisiones del prototipo y por qué

1. **Manifiesto Markdown en vez de base de datos o DSL visual.** Un archivo de texto es fácil de leer, editar, versionar y también de generar con un LLM bajo supervisión. El parser convierte encabezados y viñetas en un grafo validado. La sintaxis se explica completa en el README.
2. **Ids semánticos como contrato.** `entrada.recibir` existe en el manifiesto y también en `@rt.bloque("entrada.recibir")`. No hace falta que el nombre de la función sea el id. Un decorador de tres líneas conecta semántica y ejecución.
3. **Contextvars en el runtime.** El padre activo se guarda en un `ContextVar`; una llamada anidada hereda el id y escribe su span con `padre`. Funciona con funciones normales y con `async`/`await` dentro del mismo contexto de tarea. Es la misma idea de propagación de contexto que usan las bibliotecas de tracing, reducida a su mínima expresión. Los hilos o procesos nuevos requieren propagación explícita.
4. **JSONL propio en vez de exigir un Collector.** Cada inicio y fin es una línea legible y añadible. Eso permitió tener un servidor SSE de biblioteca estándar en unas decenas de líneas. El costo es que aún no hablamos OTLP; el beneficio fue prototipar rápido y sin instalar nada.
5. **Trazas guardadas y trazadas en vivo por el mismo visor.** El HTML incrusta los spans emparejados de una grabación. Si se sirve por HTTP, `EventSource` abre `/api/eventos`; el servidor sigue el archivo JSONL desde el byte actual y reenvía solo líneas nuevas. El primer evento recibido cambia la interfaz a EN VIVO y desactiva los controles de reproducción. El replay y el vivo comparten el modelo de tokens y el inspector.
6. **El token es el testigo del relevo: el bloque destino se activa cuando llega.** En una grabación, los spans son anidados: el padre sigue abierto mientras espera al hijo, pero su código está suspendido. La escena considera activo solo el trabajo propio de cada bloque. El token viaja por la arista durante el trabajo del padre inmediatamente anterior a la llamada y el hijo se enciende en su `inicio` real, nunca antes. En vivo, el token usa una duración visual derivada de `ms` del flujo, acotada entre 260 y 1150 ms; el hijo se enciende al llegar y, si ya había terminado, se mantiene visible al menos 320 ms. Las métricas de llamadas, promedio y errores siempre salen de los timestamps reales. Los números son medición; la animación es representación.
7. **Un solo HTML, SVG y JS vanilla.** El constructor incrusta CSS, JS y datos. Se puede abrir con doble clic y enviar por correo o guardar como artefacto. La desventaja es que el layout y la interacción son propios; React Flow o Mermaid quedan como alternativas si el producto crece.

## 8. Qué demostró el prototipo

- **Demo de negocio:** tienda con 7 bloques y 8 flujos; 21 ejecuciones grabadas. El mapa abierto con `file://` reproduce los pedidos, muestra tokens, distingue bloques activos y terminados y permite inspeccionar cada uno.
- **Navegador real:** una prueba con Chrome y CDP verificó selección, inspector, navegación por conexiones, pausa, reanudación, arrastre temporal, presets, velocidad personalizada, reinicio y cámara, sin errores de consola. Trece muestras temporales comprobaron que, justo antes de cada llegada, el destino sigue inactivo y el token viaja; justo después, el destino es el bloque activo.
- **Andamiaje:** `python magatagraph.py iniciar` creó un proyecto fuera del árbol fuente; `app.py` emitió una cadena de tres spans anidados y el mapa los reprodujo.
- **En vivo de extremo a extremo:** se sirvió el proyecto nuevo por HTTP, se conectó Chrome, se ejecutó la app y la interfaz pasó a EN VIVO sin recargar. La prueba observó el token viajando mientras el destino seguía inactivo, luego al destino encenderse al llegar y finalmente las tres llamadas contabilizadas en el registro y el inspector. El servidor SSE también se prueba directo en la suite Python.
- **Pruebas:** siete pruebas unitarias/de integración pasan, incluyendo `async`, propagación de errores y el servidor SSE real en loopback.

Esto valida la idea como **prototipo local para Python**, no como producto universal. Lo que funciona es el patrón de tres capas y la experiencia de uso; la cobertura de lenguajes y el análisis automático son trabajo futuro.

## 9. Ruta recomendada

1. **Úsalo en un proyecto real pequeño.** Escribe 5–10 bloques en `sistema.md` que cuenten una historia clara. Instrumenta solo las funciones que cruzan esas fronteras. El valor está en el vocabulario, no en la cantidad de nodos.
2. **Añade detección de deriva.** Un comando que lea las etiquetas `@rt.bloque` del código y avise si falta el bloque en el manifiesto o si un bloque del mapa no se ejecuta nunca. Es poco código y evita mapas mentirosos.
3. **Conecta OpenTelemetry.** Lo primero sería un pequeño receptor OTLP/HTTP JSON o un exportador de spans al mismo SSE. El visor ya necesita solo `id`, `padre`, `bloque`, `inicio`, `fin`, `ok` y error; el adaptador debe mapear atributos de recurso/span a ids del manifiesto.
4. **Automatiza el inventario, no la intención.** Tree-sitter (o el AST de cada lenguaje) puede listar archivos, clases, funciones y llamadas para proponer nodos y flechas. Las explicaciones pueden venir de un LLM y ser revisadas. Mantén separado lo que se deduce del código de lo que alguien afirma sobre él.
5. **Otros lenguajes.** Publica un emisor mínimo en Node/TypeScript y otro en Go; el protocolo JSONL es pequeño. Solo entonces se puede decir con propiedad "para cualquier código".
6. **Si crece la interfaz**, prueba React Flow o Svelte Flow, o Cytoscape para redes grandes. Si lo que buscas es construir nuevos sistemas como flujos, prueba Node-RED para eventos, NiFi para datos o XState + Stately para máquinas de estado. MagataGraph puede coexistir con todas ellas.

## 10. Fuentes oficiales consultadas

**Mapas de código y semántica**

- Understand Anything — README y repositorio: <https://github.com/KnowifyLab/Understand-Anything>
- DeepWiki-Open — repositorio y README: <https://github.com/AsyncFuncAI/deepwiki-open>
- Sourcetrail — repositorio oficial archivado: <https://github.com/CoatiSoftware/Sourcetrail>

**Trazas, estado y ejecución**

- OpenTelemetry — concepto de Traces y Spans: <https://opentelemetry.io/docs/concepts/signals/traces/>
- Kiali — Topology, Traffic Animation, Replay: <https://kiali.io/docs/features/topology/>
- Stately Inspector — documento oficial: <https://stately.ai/docs/inspector>
- XState — documentación: <https://stately.ai/docs/xstate>
- VizTracer — repositorio: <https://github.com/gaogaotiantian/viztracer>
- Python Tutor — sitio oficial: <https://pythontutor.com/>
- Gource — sitio oficial: <https://gource.io/>

**Flujos, datos y entornos moldeables**

- Node-RED — guía de usuario: <https://nodered.org/docs/user-guide/> y sitio: <https://nodered.org/>
- Apache NiFi — sitio y componentes: <https://nifi.apache.org/> y <https://nifi.apache.org/components/>
- Glamorous Toolkit — sitio oficial: <https://gtoolkit.com/>

**Infraestructura para diagramas y parsing**

- Tree-sitter — documentación oficial: <https://tree-sitter.github.io/tree-sitter/>
- Mermaid — introducción y sintaxis: <https://mermaid.js.org/intro/>
- React Flow — documentación: <https://reactflow.dev/learn> y repositorio xyflow: <https://github.com/xyflow/xyflow>
- Graphviz — sitio oficial: <https://graphviz.org/>
- D3 — <https://d3js.org/>; Cytoscape.js — <https://js.cytoscape.org/>; ELK.js — <https://github.com/kieler/elkjs> (mencionadas como alternativas futuras, no evaluadas en profundidad)
