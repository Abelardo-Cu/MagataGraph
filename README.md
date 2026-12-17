<div align="center">

<img src="assets/magatagraph-logo.svg" width="118" alt="Logo de MagataGraph: cuatro electrones morado, rosa, azul y rojo conectados">

<h1>MagataGraph</h1>

**Entiende el sistema. Míralo trabajar.**

Tu código explica qué hace. La traza muestra cómo se mueve.

![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat-square&logo=python&logoColor=white)
![Cero dependencias](https://img.shields.io/badge/dependencias-0-a978ff?style=flat-square)
![Versión 0.6.0](https://img.shields.io/badge/versi%C3%B3n-0.6.0-ff5f8f?style=flat-square)

</div>

MagataGraph convierte un sistema en un **mapa animado**. Describes sus bloques y conexiones en Markdown, instrumentas tu código y ves la ejecución real como **electrones** con identificador, forma, color, recorrido y tiempos. También incluye un **laboratorio visual de señal y control** para explorar cómo viaja una variable, cómo nace una orden PID y por qué se cumple una guarda de arranque.

![MagataGraph Lab mostrando el lazo de control con sus variables y electrones](previews/magatagraph-lab-lazo.png)

> **¿Eres un agente de código?** Lee **[AGENTS.md](AGENTS.md)** primero. Es el manual operativo completo: manifiesto, instrumentación, tipos de flujo, electrones, laboratorio, ejemplos, comandos y verificación.

## Lo que puedes hacer

- **Mapear:** describe bloques, conexiones, roles y explicaciones en un `sistema.md` legible.
- **Olvidarte de coordenadas:** escribe qué va conectado a qué; MagataGraph reparte el grafo por capas, separa ramas y ciclos y evita que las tarjetas se toquen.
- **Instrumentar:** decora funciones con `@rt.bloque("id")`; también funcionan `with rt.paso("id")`, `async`, generadores e hilos.
- **Observar en vivo:** los eventos viajan por SSE hasta el visor, sin recargar.
- **Rebobinar:** reproduce una grabación con pausa, línea de tiempo, zoom y velocidad ajustable.
- **Seguir electrones:** cada uno tiene una de 17 siluetas redondeadas y el color de su nodo destino. Selecciónalo para ver su recorrido, avance, tiempos y estado.
- **Entender el control:** distingue llamadas, retornos, ramas, bucles, recursión, errores y paralelismo.
- **Experimentar con señales:** abre el laboratorio, elige una variable o un electrón y lee su explicación, ecuación, unidades y función en el sistema.

## Pruébalo en un minuto

Solo necesitas Python 3.10 o superior y un navegador. Los mapas ya están construidos: tras clonar el repositorio puedes abrirlos directamente.

```powershell
git clone https://github.com/Abelardo-Cu/MagataGraph.git
cd MagataGraph
```

Para crear tu propio mapa:

```powershell
python magatagraph.py iniciar ../mi-sistema
cd ../mi-sistema
python magatagraph.py servir --abrir
```

El servidor queda escuchando en `http://127.0.0.1:8765`. En **otra terminal**, dentro de `mi-sistema`, ejecuta `python app.py` y mira tu programa moverse por el grafo. Para una película compartible: ejecuta `python app.py`, luego `python magatagraph.py construir --demo grabaciones/vivo.jsonl` y abre `dist/index.html`.

## Tres piezas, todo lo demás sale de ahí

| Tú escribes | MagataGraph registra | Tú ves |
|---|---|---|
| `sistema.md`: qué existe y qué significa | `@rt.bloque("id")`: qué se ejecutó de verdad | Un mapa semántico con electrones inspeccionables |
| Conexiones con etiqueta, tipo, dato y duración | Spans con inicio, fin, padre, hilo y errores | Movimiento, recorridos, cuellos de botella y fallos |

## MagataGraph Lab

Un prototipo visual, oscuro y autocontenido para estudiar un robot balancín. Los electrones transportan cargas útiles con unidades y las variables se encienden cuando su señal llega.

| Pestaña | Lo que descubres |
|---|---|
| **Lazo completo** | De la inclinación medida a la orden motriz, la planta y la siguiente inclinación. |
| **PID por dentro** | Qué aportan P, I y D, con ecuaciones, números y constantes visibles. |
| **Arranque seguro** | Energía, postura y calibración antes de habilitar el control; también las ramas que no se recorrieron. |

[**Abrir MagataGraph Lab →**](laboratorio/senal/dist/index.html) · Se regenera con `python -m laboratorio.senal.construir`.

## Demos incluidas

| Demo | Qué vas a ver | Abrir |
|---|---|---|
| **Lab · Señal y control** | Tres mapas interactivos: lazo completo, PID por dentro y arranque seguro | [Ver laboratorio](laboratorio/senal/dist/index.html) |
| **Flujos de control** | Ramas, bucle con corte, recursión, errores, `asyncio`, generadores e hilos | [Ver mapa](ejemplos/control/dist/index.html) |
| **Crawler web** | Un crawl BFS real: petición HTTP, análisis HTML, filtrado y cola de descubrimientos | [Ver mapa](ejemplos/crawler/dist/index.html) |
| **Tienda** | Recibir, validar, cobrar, reservar, confirmar o rechazar un pedido | [Ver mapa](dist/index.html) |

## Simple por diseño

- **Sin dependencias ni build:** Python estándar y HTML, SVG, CSS y JavaScript vanilla.
- **Sin servidor para grabar:** un HTML autocontenido lleva dentro el mapa, la animación y la grabación.
- **Sin cajas negras:** el manifiesto es texto versionable y la traza es JSONL legible.
- **Abierto a otros lenguajes:** cualquier programa que emita el mismo JSONL alimenta el visor. El runtime incluido es para Python.
- **Con límites claros:** es un prototipo local para entender sistemas; no es un APM de producción ni un analizador estático. El laboratorio es una experiencia didáctica con datos curados, no un simulador general.

## Verificación y versiones

```powershell
python -m unittest discover -s pruebas -v
```

**17 pruebas unitarias** y **7 auditorías de navegador** cubren el parser, el runtime, SSE, el crawler real, la reproducción, los flujos de control y el laboratorio. El historial está en [CHANGELOG.md](CHANGELOG.md); las versiones publicadas se etiquetan como `v0.4.0`, `v0.5.0`, `v0.6.0`, etc. La investigación que originó el proyecto vive en [INVESTIGACION.md](INVESTIGACION.md).

---

Hecho para pensar sistemas con las manos en el código. **MagataGraph v0.6.0.**
