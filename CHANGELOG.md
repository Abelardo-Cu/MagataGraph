# Historial de cambios

MagataGraph usa versiones semánticas `MAYOR.MENOR.PARCHE` y publica cada versión con un tag anotado y un GitHub Release.

## [0.6.0] — 2026-12-17

### Añadido

- **MagataGraph Lab:** laboratorio visual autocontenido de señal y control con tres mapas interactivos —*Lazo completo*, *PID por dentro* y *Arranque seguro*—, variables que se encienden con la señal, ecuaciones explicadas, inspector técnico y enlaces entre el PID y el lazo.
- **Electrones con carga útil:** cada tramo del laboratorio transporta un símbolo, valor, unidad, ecuación, significado y paquete JSON inspeccionables; el color identifica el destino y la forma la identidad.
- **Pruebas del laboratorio:** cuatro pruebas nuevas cubren la coherencia de grafos, ecuaciones, guardas y empaquetado HTML, para un total de 17 pruebas unitarias.
- **Capturas del laboratorio:** vista del lazo, desglose PID y arranque seguro en `previews/`.

### Cambiado

- README y AGENTS.md documentan el laboratorio, cómo abrirlo, reconstruirlo y ampliarlo.
- Nueva versión del toolkit: `0.6.0` en la CLI, el HTML generado y las pruebas; el laboratorio se rotula `LAB · 0.6`.

## [0.5.0] — 2026-12-17

### Añadido

- **AGENTS.md:** guía operativa para agentes de código con el manifiesto completo, los siete tipos de flujo, la API de instrumentación, el protocolo JSONL, las capacidades del visor, ejemplos y verificación.
- **Marca renovada:** nuevo logo con cuatro formas más grandes en morado, rosa, azul y rojo; también se actualizó el logo embebido en los mapas.
- **CHANGELOG.md:** historial de versiones del proyecto.

### Cambiado

- README más breve y visual, centrado en empezar rápido y descubrir las demos.
- Nueva versión del toolkit: `0.5.0` en la CLI, el HTML generado y las pruebas.
- Las instrucciones de inicio en vivo indican arrancar primero el visor y después el programa.

## [0.4.0] — 2026-12-17

### Añadido

- Siete tipos de conexión: llamada, retorno, rama, bucle, recursión, error y paralelo, con trazos, colores y comportamiento propios.
- Demo de flujos de control con ramas, bucles, recursión, excepciones, `asyncio`, generadores e hilos: 14 bloques, 18 flujos, 22 ejecuciones y 30 electrones.
- Soporte de runtime para funciones `async`, generadores y `rt.en_hilo`.
- Primera versión pública del repositorio y tag `v0.4.0`.

## [0.3.0] — 2026-12-17

### Añadido

- Prototipo de crawler web BFS con fetch HTTP real, análisis de HTML, filtro de enlaces y límites configurables.
- Demo del crawler con 7 bloques, 6 flujos y 31 llamadas.
- Renombre del toolkit a MagataGraph en la CLI, el visor y la documentación.

## [0.2.0] — 2026-12-17

### Añadido

- Electrones con identidad: identificador de sesión, 17 siluetas redondeadas, color según el nodo destino y bandeja de selección.
- Inspector de electrón con recorrido, avance, tiempos, ejecución asociada y estados.
- Activación sincronizada de los vuelos con la línea de tiempo y velocidad personalizable.

## [0.1.1] — 2026-12-17

### Corregido

- Ajustes de diseño responsive del panel de mapa para 1440×900.
- Mejor precisión de la reproducción, velocidad personalizada y captura de trazas en vivo.

## [0.1.0] — 2026-12-17

### Añadido

- Primera versión: manifiesto Markdown, parser y validador, layout automático.
- Runtime de instrumentación para Python con spans JSONL.
- Constructor de HTML autocontenido, servidor local con SSE y visor SVG con reproducción.
- Andamiaje para proyectos nuevos y demo inicial de tienda.
