# Crawler bajo control
> Un crawl BFS pequeño: visita una URL, lee sus enlaces y encola los permitidos.

# Bloques

## crawler.orquestar · Orquestar crawl
- rol: ENTRADA
- explica: El recorrido empieza con una URL semilla y termina cuando la cola se vacía o se alcanza el límite.
- hace: Mantiene la cola BFS y la memoria de URLs descubiertas; llama a Procesar página una vez por URL.
- recibe: URL semilla + límites
- devuelve: resumen del crawl
- fuente: ejemplos/crawler/app.py
- color: #0f766e
- pos: 30,220

## pagina.procesar · Procesar página
- rol: NÚCLEO
- explica: Una unidad de trabajo del crawl: de una URL sale cero o más enlaces nuevos.
- hace: Pide el documento, lo analiza y devuelve cuántos enlaces nuevos quedaron encolados.
- recibe: URL + profundidad actual
- devuelve: estado HTTP + conteo de nuevos
- fuente: ejemplos/crawler/app.py
- color: #1d4ed8
- pos: 300,220

## red.fetch · Hacer fetch HTTP
- rol: RED / EXTERNO
- explica: Aquí ocurre la única llamada de red real; el resto del crawler es lógica local.
- hace: Hace un GET con timeout y User-Agent propio, lee un máximo de bytes y solo acepta HTML.
- recibe: URL http(s)
- devuelve: texto HTML o motivo de descarte
- fuente: ejemplos/crawler/app.py
- color: #c2410c
- pos: 570,100

## html.analizar · Analizar HTML
- rol: ANÁLISIS
- explica: El HTML es texto plano hasta que se convierte en una lista de destinos.
- hace: Recorre el documento con HTMLParser y reúne los atributos href de las etiquetas a.
- recibe: HTML + URL base
- devuelve: href crudos
- fuente: ejemplos/crawler/app.py
- color: #6d28d9
- pos: 570,325

## enlaces.filtrar · Filtrar enlaces
- rol: POLÍTICA
- explica: No todo lo que aparece en una página merece una petición.
- hace: Resuelve URLs relativas, quita fragmentos, compara host y descarta duplicados, externos y archivos no HTML.
- recibe: href crudos + profundidad
- devuelve: enlaces aceptados
- fuente: ejemplos/crawler/app.py
- color: #be123c
- pos: 840,325

## cola.encolar · Encolar descubiertos
- rol: COLA
- explica: Un descubrimiento solo cuenta cuando entra en la cola con su profundidad.
- hace: Agrega la URL aceptada al final de la cola BFS para procesarla en el siguiente nivel.
- recibe: URL normalizada + profundidad hija
- devuelve: cola actualizada
- fuente: ejemplos/crawler/app.py
- color: #15803d
- pos: 840,480

## crawler.resumir · Resumir crawl
- rol: SALIDA
- explica: Cerrar con números vuelve observable el resultado del recorrido.
- hace: Cuenta páginas correctas, fallos y pendientes; devuelve el resumen que imprime la terminal.
- recibe: páginas procesadas + pendientes
- devuelve: resumen final
- fuente: ejemplos/crawler/app.py
- color: #0369a1
- pos: 300,440

# Flujos

## crawler.orquestar -> pagina.procesar · siguiente URL
- explica: La cola BFS entrega la próxima URL y su profundidad.
- dato: url + profundidad
- ms: 120

## crawler.orquestar -> crawler.resumir · al terminar
- explica: La cola quedó vacía o se alcanzó el máximo de páginas.
- dato: páginas + límites
- ms: 120

## pagina.procesar -> red.fetch · pedir HTML
- explica: Procesar página necesita el cuerpo del documento.
- dato: URL http(s) + timeout
- ms: 120

## pagina.procesar -> html.analizar · cuerpo HTML
- explica: Si el fetch devolvió HTML, se convierte en destinos.
- dato: HTML + URL base
- ms: 120

## html.analizar -> enlaces.filtrar · href crudos
- explica: Los enlaces encontrados pasan por la política de admisión.
- dato: lista de href + profundidad
- ms: 120

## enlaces.filtrar -> cola.encolar · aceptado
- explica: La URL es misma sede, no se repite, es HTML y cabe en el límite de profundidad.
- dato: URL normalizada + profundidad hija
- ms: 120
