# Mi sistema
> Una frase clara: qué entra, qué decide y qué sale de este sistema.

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
- color: #1d4ed8
- pos: 460,220

## salida.entregar · Entregar
- rol: SALIDA
- explica: Convierte el resultado en algo observable.
- hace: Devuelve o comunica el resultado final.
- recibe: resultado
- devuelve: respuesta
- fuente: app.py
- color: #15803d
- pos: 840,220

# Flujos

## entrada.recibir -> nucleo.procesar · solicitud
- explica: La entrada ya fue preparada.
- dato: tarea
- ms: 550

## nucleo.procesar -> salida.entregar · resultado
- explica: El núcleo terminó su trabajo.
- dato: resultado
- ms: 320

