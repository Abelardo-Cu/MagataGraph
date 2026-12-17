<div align="center">

<img src="assets/magatagraph-logo.svg" width="118" alt="Logo de MagataGraph: cuatro electrones morado, rosa, azul y rojo conectados">

<h1>MagataGraph</h1>

**Entiende el sistema. Míralo trabajar.**

Tu código explica qué hace. La traza muestra cómo se mueve.

![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat-square&logo=python&logoColor=white)
![Cero dependencias](https://img.shields.io/badge/dependencias-0-a978ff?style=flat-square)
![Versión 0.5.0](https://img.shields.io/badge/versi%C3%B3n-0.5.0-ff5f8f?style=flat-square)

</div>

MagataGraph es un toolkit pequeño para describir un sistema en **Markdown**, conectarlo con la ejecución real de tu código y verlo como un mapa animado. Cada llamada se vuelve un **electrón**: una pequeña pieza con identificador, forma y color que viaja por el grafo. Al seleccionarla puedes reconstruir su recorrido, su avance y sus tiempos.

![MagataGraph mostrando flujos de control en tiempo real](previews/magatagraph-control-en-vivo.png)

> **¿Eres un agente de código?** Lee **[AGENTS.md](AGENTS.md)** antes de tocar nada. Es el manual completo: manifiesto, instrumentación, todos los tipos de flujo, capacidades del visor, ejemplos y verificación.

## Lo que puedes hacer

- **Mapear:** describe bloques, conexiones, roles y explicaciones en un `sistema.md` legible.
- **Instrumentar:** decora funciones con `@rt.bloque("id")`; también funcionan `async`, generadores, hilos y `with rt.paso("id")`.
- **Observar en vivo:** los eventos viajan por SSE hasta el visor, sin recargar la página.
- **Rebobinar:** construye una demo y reproduce la ejecución con pausa, línea de tiempo, zoom y velocidad ajustable.
- **Seguir electrones:** cada uno tiene una de 17 siluetas redondeadas y el color de su nodo destino. Selecciónalo en el mapa o en la bandeja para inspeccionarlo.
- **Entender el control:** la demo principal distingue llamadas, retornos, ramas, bucles, recursión, errores y tareas en paralelo.
- **Partir de una base:** `iniciar` crea un proyecto nuevo listo para ejecutar. Sin instalar paquetes.

## Prueba en 30 segundos

Necesitas Python 3.10 o superior y un navegador.

```powershell
git clone https://github.com/Abelardo-Cu/MagataGraph.git
cd MagataGraph
python magatagraph.py iniciar ../mi-sistema
cd ../mi-sistema
python magatagraph.py servir --abrir
```

El último comando deja el visor escuchando en `http://127.0.0.1:8765`. En **otra terminal**, dentro de `mi-sistema`, ejecuta tu programa y míralo trabajar:

```powershell
python app.py
```

¿Prefieres una película que puedas compartir? Ejecuta `python app.py`, luego `python magatagraph.py construir --demo grabaciones/vivo.jsonl` y abre `dist/index.html`. Ese archivo ya lleva dentro el mapa, el motor de animación y la grabación.

## Tres piezas, todo lo demás sale de ahí

| Tú escribes | MagataGraph registra | Tú ves |
|---|---|---|
| `sistema.md`: qué existe y qué significa | `@rt.bloque("id")`: qué se ejecutó de verdad | Un mapa semántico con electrones inspeccionables |
| Conexiones con etiqueta, tipo, dato y duración visual | Spans con inicio, fin, padre, hilo y errores | Movimiento, recorridos, cuellos de botella y fallos |

La instrumentación es una línea por función. El grafo cambia cuando cambias tu descripción; la animación cambia cuando cambias tu código.

## Demos incluidas

| Demo | Qué vas a ver | Abrir |
|---|---|---|
| **Flujos de control** | Ramas, bucle con corte, factorial recursivo, recuperación de errores, `asyncio`, generador e hilos | [Ver mapa](ejemplos/control/dist/index.html) |
| **Crawler web** | Un crawl BFS real: petición HTTP, análisis HTML, filtrado de enlaces y cola de descubrimientos | [Ver mapa](ejemplos/crawler/dist/index.html) |
| **Tienda** | El punto de partida original: recibir, validar, cobrar, reservar, confirmar o rechazar | [Ver mapa](dist/index.html) |

Los mapas ya están construidos: tras clonar el repositorio, ábrelos directamente en tu navegador. Para regenerarlos o crear los tuyos propios, consulta los [ejemplos](ejemplos/) y la guía de [AGENTS.md](AGENTS.md).

## Simple por diseño

- **Sin dependencias:** solo la biblioteca estándar de Python y HTML, SVG, CSS y JavaScript vanilla.
- **Sin servidor para grabar:** un HTML autocontenido contiene todo lo necesario para reproducir.
- **Sin cajas negras:** el manifiesto es texto versionable y la traza es JSONL legible.
- **Sin límites de lenguaje para el visor:** cualquier programa que emita el mismo JSONL puede alimentar el mapa. El runtime incluido es para Python.
- **Con límites claros:** es un prototipo local para entender sistemas, no un APM de producción ni un analizador estático.

## Para agentes de código

**[AGENTS.md](AGENTS.md)** es el punto de entrada operativo. Incluye un proyecto mínimo, la referencia completa del manifiesto, los siete tipos de flujo, la API del runtime, el protocolo JSONL, las capacidades del inspector, cómo extender el toolkit, cómo versionarlo y cómo verificarlo. Los ejemplos más completos están en [control](ejemplos/control/) y [crawler](ejemplos/crawler/).

## Verificación y versiones

```powershell
python -m unittest discover -s pruebas -v
```

13 pruebas unitarias y 6 auditorías de navegador cubren el parser, el runtime, SSE, el crawler real, la reproducción y los flujos de control. El historial de cambios está en [CHANGELOG.md](CHANGELOG.md) y las versiones publicadas se etiquetan como `v0.4.0`, `v0.5.0`, etc. La investigación que originó el proyecto está en [INVESTIGACION.md](INVESTIGACION.md).

---

Hecho para pensar sistemas con las manos en el código. **MagataGraph v0.5.0.**
