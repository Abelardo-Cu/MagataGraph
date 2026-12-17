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

## 1.1 Modus operandi: pensar el sistema antes de dibujarlo

MagataGraph no es una pizarra libre ni un generador de diagramas por IA. Es un **lenguaje visual para explicar cómo trabaja un programa y comprobarlo con lo que realmente ocurrió**. Un buen mapa se lee en tres recorridos: primero se entiende el propósito; después se sigue el camino de un dato; finalmente se inspecciona una llamada concreta. Si el lector necesita leer veinte cajas para descubrir cuál es el camino principal, el grafo está mal jerarquizado.

### Los tres planos que nunca debes confundir

| Plano | Pregunta que responde | Fuente de verdad |
|---|---|---|
| **Mapa semántico** | ¿Qué piezas existen, qué significa cada una y cómo se relacionan? | `sistema.md` y su vocabulario |
| **Traza** | ¿Qué se ejecutó, en qué orden, bajo qué padre y durante cuánto? | eventos JSONL de `@rt.bloque`, `rt.paso` o un emisor compatible |
| **Visor** | ¿Cómo se explica y se explora lo anterior? | HTML autocontenido o servidor local + SSE |

El manifiesto puede describir también arquitectura o flujos planificados, pero **solo la traza enciende electrones**. Un diagrama bonito no convierte una intención en una ejecución. A la inversa, una traza no convierte en bloque útil cada función que visitó: para tener electrón también necesita un ID declarado como bloque y una conexión padre→hijo resoluble. Si no hubo ejecución, dilo; no inventes movimientos, duraciones ni llamadas.

### Principios de diseño

1. **Explicar, no inventariar.** Un bloque responde «qué papel cumple esto en el sistema», no «qué archivo existe». El parseo sintáctico, los getters triviales y los detalles de implementación solo se convierten en bloques cuando son una etapa comprensible o una frontera que se quiere observar.
2. **Una acción, una responsabilidad.** El nombre debe decir qué ocurre. Si una descripción necesita dos verbos principales coordinados («valida, reserva y notifica»), probablemente son dos o tres bloques. Si un bloque solo reenvía datos sin cambiar significado ni añadir una frontera observable, probablemente sobra.
3. **Primero el camino principal, después las excepciones.** Empieza por el recorrido mínimo que produce valor: entrada → transformaciones esenciales → decisión → entrega. Las ramas de rechazo, reintentos, recuperación y salidas alternativas cuelgan de ese recorrido; no compiten con él.
4. **El texto manda sobre la geometría.** El autor declara intención, IDs y relaciones. El layout se encarga de orientar y separar. No escribas coordenadas para «mejorar» un grafo generado; si el resultado no se entiende, mejorar la semántica o dividir un nodo suele ser la corrección real.
5. **Lo visual debe ser demostrable.** La forma, posición y animación ayudan a seguir una historia, pero las cifras de ejecución salen de spans reales. `ms` y los colores son presentación; no son medidas inventadas de rendimiento.
6. **Empezar pequeño y crecer por necesidad.** Cinco a doce bloques suelen cubrir un flujo mediano. Si hay más de veinte, considera si estás representando el programa entero; quizá convenga un mapa del subsistema importante en lugar de un inventario exhaustivo.

## 1.2 Del programa al manifiesto: método de trabajo para un LLM

1. **Fijar la historia en una frase.** Completa «cuando entra X, el sistema hace A, decide B y produce Y». Si no cabe, el objetivo aún está difuso. Usa esa frase para el `# Título` y el `>` resumen inicial.
2. **Observar el código que se ejecutará.** Identifica entradas reales, funciones con efecto o decisión, llamadas externas costosas, puntos de fallo y concurrencia. No construyas el grafo desde el árbol de carpetas. Los ejemplos `ejemplos/control/app.py`, `ejemplos/crawler/app.py` y `ejemplos/tienda/app.py` muestran código real distinto.
3. **Elegir las fronteras.** Un nodo puede ser una función decorada o una región delimitada con `rt.paso`. La frontera debe corresponder a una unidad que importa al negocio o al diagnóstico. Prefiere llamadas reales entre funciones: el runtime deduce la paternidad de la pila de ejecución.
4. **Bautizar de forma estable.** Usa IDs semánticos con namespace (`pedido.recibir`, `crawler.filtrar`, `pid.sumar`), no nombres de archivo ni posiciones como `nodo1`. Mismo ID ↔ mismo concepto en todas las ejecuciones. Cambiar de invoke a otro no crea otro nodo.
5. **Escribir el contrato antes de embellecer.** Para cada bloque concreta al menos `rol` y `explica`; en sistemas reales añade `hace`, `recibe`, `devuelve` y `fuente`. El contrato debe coincidir con lo que realmente pasa entre bloques.
6. **Declarar relaciones una por una.** Pregunta para cada arista: ¿qué derecho tiene el origen a influir en el destino?, ¿qué viaja?, ¿es una llamada de control, un dato que se transforma, una rama, un retorno? Elige `tipo` según el cuadro de 1.5 y ponle una etiqueta corta de negocio.
7. **No declarar `pos`.** El layout automático es parte del contrato para autores nuevos. Declara primero los bloques en orden narrativo y luego sus conexiones; ese orden es el desempate determinista cuando dos vecinos empatan en la reducción de cruces.
8. **Instrumentar y ejecutar.** El manifiesto y el código son dos mitades. Sin `@rt.bloque("mismo.id")` no hay movimiento. Instrumenta primero el camino principal, ejecuta, inspecciona la grabación; añade después ramas, errores y concurrencia.
9. **Validar y verificar.** `python magatagraph.py validar --entrada sistema.md` comprueba sintaxis y referencias. Después ejecuta el programa, construye la demo y mira si los electrones muestran todo lo que afirmaste. Un mapa que compila pero no explica no está terminado.

### Esqueleto recomendado para un proyecto nuevo

```mermaid
flowchart LR
  E[entrada.recibir] -->|solicitud| N[nucleo.procesar]
  N -->|resultado| S[salida.entregar]
```

No escribas ese Mermaid en `sistema.md`: es solo la imagen mental. El manifiesto real usa secciones `# Bloques`, `# Flujos`, encabezados `## id · Etiqueta` y líneas `- clave: valor`. La plantilla que copia `magatagraph.py iniciar` ya viene sin coordenadas y se renderiza automáticamente.

## 1.3 Nodos: qué unidad merece existir

### Identidad, nombre y jerarquía de la información

- **ID:** letras, números, `_`, `.` y `-`; en la práctica usa `dominio.accion` en minúsculas. Es una clave estable, no una frase. Ejemplos: `pedido.validar`, `inventario.reservar`, `red.fetch`.
- **Etiqueta visible:** infinitivo breve para una acción (`Validar carrito`, `Filtrar enlaces`) o sustantivo claro para un concepto (`Robot balancín`, `Puente H`). Debe caber en una tarjeta de 170×96 sin perder significado.
- **Rol:** una palabra o expresión corta que sitúa la pieza en la arquitectura narrativa. La guía no impone un enum cerrado. Convenciones útiles: `ENTRADA`, `NÚCLEO`, `ANÁLISIS`, `POLÍTICA`, `RED / EXTERNO`, `RIESGO / EXTERNO`, `SALIDA DE ERROR`, `SALIDA`, `COLA`, `PARÁMETRO`, `SENSOR`, `ACTUADOR`, `PLANTA`. No son estados de ejecución; describen responsabilidad.
- **Explicación simple:** `explica` es una frase para alguien que aún no conoce el código. `hace` es la descripción operativa. No pegues código fuente en ninguno de los dos campos.
- **Contrato visible:** `recibe` y `devuelve` nombran las entradas y salidas con el vocabulario del dominio. Sirven para detectar una unión incoherente: si A devuelve «borrador» y B recibe «factura validada», falta explicar quién valida o cómo se llama el dato entre ambos.
- **Fuente:** `fuente` puede apuntar al archivo, módulo o concepto que origina el bloque. Es trazabilidad, no una orden de parseo. También se admiten claves extra; se conservan como notas del manifiesto.
- **Color:** usa `#RRGGBB`. El valor por defecto es `#0f766e`. Sirve para reconocer una familia semántica o un rol, no para codificar el resultado de una llamada. Mantén pocos colores y con significado estable dentro del sistema.

### Cómo decidir la granularidad

| Situación | Decisión recomendada |
|---|---|
| Orquestador que prepara y luego llama a un hijo duradero | Conserva el orquestador si su trabajo propio o sus decisiones importan; el hijo será otro bloque |
| Función grande que hace tres cosas distintas con fallos posibles | Sepáralas si cada cosa tiene contrato y resultado observable |
| Wrapper o getter sin cambio de significado | Absórbelo en su consumidor |
| Mismo cálculo llamado cinco veces | Un solo bloque; produce cinco ejecuciones/electrones, no cinco nodos |
| Iteración de un bucle | Un nodo para el iterador y otro para el cuerpo; no numeres nodos por vuelta |
| Tarea asíncrona o hilo | Su función decorada es un bloque propio si quieres mostrar su vuelo individual |
| Servicio externo | Un nodo frontera si necesitas representar la espera y el contrato; no dibujes su interior si no está instrumentado |

La jerarquía del grafo no es la jerarquía organizativa ni la de carpetas. Es, sobre todo, la **jerarquía causal de llamadas**: quien está activo, quién lo invocó, quién espera y quién devuelve. Un padre puede tener varios hijos; un hijo puede aparecer bajo distintos padres si el flujo real lo permite, y allí se declara una arista por relación.

## 1.4 Conexiones: una arista es una afirmación

Las aristas se escriben `## origen -> destino · etiqueta` (el separador `·` también puede ser `|`). La flecha expresa dirección de influencia, llamada o entrega. La etiqueta debe ser el mínimo lenguaje natural que distingue el motivo: `a cobrar`, `aprobado`, `inválido`, `pedir HTML`, `cuerpo HTML`, `stock`, `fin normal`. Evita etiquetas como `flujo 1` o `relación`.

| `tipo` | Qué afirmas al declararlo | Cómo/comportamiento esperado |
|---|---|---|
| `flujo` | Tránsito genérico de datos o etapa planificada | Puede servir de llamada sin tipificar entre padre e hijo observados; también dibuja relaciones conceptuales que no producen electrones por sí solas. Sin traza no hay movimiento |
| `llamada` | El origen activo invoca al destino y espera su trabajo | El caso normal padre→hijo. El runtime debe registrar al hijo mientras el padre está activo. Usa la etiqueta para nombrar la intención de la llamada |
| `rama` | Desde una decisión se sigue una alternativa concreta | Declara una arista por alternativa, p. ej. decisión→aprobar y decisión→rechazar. La ejecución de una no significa que la otra haya ocurrido |
| `bucle` | El padre vuelve a invocar el cuerpo en iteraciones distintas | Se observa cuando el mismo hijo aparece repetido secuencialmente. Decláralo como `bucle`; el visor reconoce la repetición por sus intervalos |
| `recursion` | Un bloque se contiene/llama a sí mismo | Autoarista `factorial -> factorial`; el span hijo tiene el mismo ID que el padre. El layout reserva margen exterior para la lazada |
| `retorno` | El hijo termina bien y regresa el control | Dirección hijo→padre. El visor busca primero un `retorno` explícito y muestra el viaje de vuelta si existe |
| `error` | El hijo falla y el control vuelve al padre | Dirección hijo→padre. Un span con `ok: false` o una arista de error hace fallar la vuelta; si el padre captura la excepción, el hijo sigue siendo un error y el padre puede acabar bien |
| `paralelo` | Dos hijos del mismo padre pueden estar activos a la vez | Se enciende cuando los intervalos se solapan de verdad y la arista está declarada. No convierte por sí solo una ejecución secuencial en paralela |

Los tipos no son adornos: el visor usa el `tipo` como pieza de Lego para elegir qué arista ilumina. Para una llamada normal, si no existe `llamada` intenta un `flujo` genérico; los retornos y errores solo usan su tipo explícito. Por eso una conexión de retorno ausente puede hacer que el árbol se entienda a medias. Declara la ida y, cuando importe, también la vuelta.

### Patrones que debes reconocer al modelar

- **Cadena lineal:** `entrada -> validar -> persistir -> responder`. Cada salida encaja con la entrada siguiente. Es el esqueleto por defecto.
- **Decisión:** la decisión llama solo a la rama tomada. Si más adelante hay una etapa compartida, modela quién la invoca realmente; no dibujes una flecha «de convergencia» que el runtime no pueda atribuir a un padre.
- **Bucle:** el padre permanece activo mientras llama repetidamente al cuerpo; una arista `bucle` explica por qué la misma conexión se reutiliza. El número de electrones es el de ejecuciones reales, no el número de aristas.
- **Recursión:** misma práctica que una llamada, pero la arista es un autoenlace `recursion`; el inspector y el contador muestran el descenso real.
- **Fork/join:** un lanzador activa A y B con `asyncio.gather` o `rt.en_hilo`; declara `paralelo` hacia cada tarea. Si después existe un combinador, tendrá su propia conexión de llamada. La concurrencia debe verse en las marcas de tiempo, no solo en el dibujo.
- **Fallo y recuperación:** si el hijo falla y el padre captura, declara hijo→padre `error` y, si hace falta, la llamada posterior al respaldo. El error no desaparece porque el padre termine con éxito.
- **Frontera externa:** envuelve una llamada HTTP, banco o sensor en un nodo `RED / EXTERNO` o equivalente. Así la espera y el fallo tienen nombre propio sin modelar el interior de un sistema que no controlas.

### Reglas de coherencia

- No puede haber aristas con extremos inexistentes. Cada flujo debe tener origen y destino declarados.
- No se permiten dos flujos con la misma tupla `(origen, destino, tipo, etiqueta)`; el mismo par sí puede llevar varias aristas si cambian tipo o etiqueta. Un patrón legítimo es ida `llamada` y vuelta `retorno` y vuelta alternativa `error`.
- El mismo bloque puede ser hijo de varios padres en momentos distintos; no dupliques el bloque para cada llamada. Declara una arista por cada relación padre→hijo que quieras poder encender.
- Un bucle, retorno, error o paralelo que el código nunca produjo puede estar declarado como posibilidad, pero no aparecerá como suceso. No presentes la posibilidad como evidencia.
- Etiqueta el **motivo** de la conexión, no repitas el título del destino. El `dato` describe la carga que viaja; `explica` aclara el traspaso; `ms` solo da ritmo visual a vuelos/animaciones (en retorno se limita a 100–420 ms). La duración real del span se mide con sus timestamps.

## 1.5 Semántica de los electrones y relación con el código

Un electrón representa una llamada o retorno observado entre dos bloques declarados; no es un paquete mágico que el navegador arranca por leer el Markdown. En código Python, decora la función hija y llama a esa función desde el padre decorado. El runtime registra `inicio`/`fin`, un `id` de span y el `padre`; el constructor empareja los eventos y el visor calcula los tramos activos del padre excluyendo el tiempo de sus hijos, para que el token viaje mientras el padre trabaja y aterrice cuando empieza el hijo. El flujo de retorno o error se dibuja después de que el hijo termina si la arista correspondiente existe. En vivo ocurre lo mismo con los eventos nuevos que llegan por SSE.

La forma y color identifican al electrón durante la sesión: hasta 17 formas redondeadas únicas y luego reutilización rotada; el color del vuelo es el del nodo destino. Son recursos de lectura visual. No interpretes una forma como un estado de negocio. El estado de ejecución (en espera, en vuelo, completado, error) sí se muestra en el inspector, junto con progreso, origen, destino, span y tiempos.

## 1.6 Layout automático: cómo trabajan juntos jerarquía y repulsión

El algoritmo vive en `asignar_layout` de `magatagraph/modelo.py`. No es una simulación física aleatoria: es un layout determinista por capas con separación garantizada.

1. Si **todos** los bloques tienen posición, se respeta la composición manual. Si falta **uno solo**, se calcula la posición de todos los que no tienen coordenadas alrededor de los fijos.
2. Se construye el grafo dirigido con los flujos declarados. Las autoaristas no intervienen en el rango de capas. Los ciclos se condensan con Kosaraju iterativo en componentes fuertemente conectados; así un ciclo no bloquea el cálculo y sus nodos no se desplazan indefinidamente.
3. Cada componente se coloca en la capa más larga alcanzable desde las raíces del DAG condensado: el rango crece por camino máximo desde las fuentes. Las raíces sin entradas quedan en la primera columna; ramas y convergencias avanzan hacia la derecha.
4. Un barrido de barycentro, tres pasadas hacia delante y hacia atrás, acerca cada tarjeta a la posición media de sus vecinas para reducir cruces. Los empates usan el orden de declaración.
5. Cada columna se centra respecto de la más alta. Las medidas son tarjeta 170×96, avance horizontal 170+112=282, avance vertical 96+64=160, márgenes base 44 y 56.
6. La **repulsión** es la separación determinista final: para cada nodo generado, si su rectángulo o su halo de protección (56 horizontal, 48 vertical) toca el de cualquier tarjeta ya colocada, incluida una manual, se desplaza hacia abajo en saltos completos de 160 hasta dejar aire. Así cada nodo generado queda separado de todos los demás con `|dx| >= 226` o `|dy| >= 144`. Las posiciones manuales no se mueven, incluso si el autor las solapó entre sí.

Los IDs mandan en la semántica, no en el layout: el cálculo usa la conectividad, no el texto del nombre. El tamaño final se amplía según el extremo derecho e inferior ocupado y reserva espacio extra para autoenlaces. Un grafo con muchos nodos sigue siendo determinista, pero puede quedar ancho: dividir en subsistemas o mapas temáticos es una decisión de comunicación, no un error del algoritmo.

## 1.7 Lista de comprobación del autor LLM

Antes de escribir, responde estas preguntas. Si falla una, corrige el diseño; no lo tapes con coordenadas.

- ¿El título y el resumen explican el sistema sin mirar el grafo?
- ¿Cada bloque es una acción o un concepto que un humano reconocería al leer su etiqueta?
- ¿El ID expresa dominio y acción, y sobrevivirá a renombrar el archivo o la interfaz?
- ¿El camino feliz está claro de izquierda a derecha y las ramas tienen un motivo visible?
- ¿Cada flecha tiene un verbo, un dato o un motivo que justifique su etiqueta y su `tipo`?
- ¿Distingo una llamada actual de un flujo solo conceptual, una repetición de un bucle, un fallo de una salida normal y solapamiento de simple orden?
- ¿Los campos `recibe`/`devuelve` forman una cadena coherente entre vecinos?
- ¿Cada nodo con movimiento tiene su instrumentación correspondiente en el código ejecutado?
- ¿Estoy usando `pos`? Si la respuesta es sí para un proyecto nuevo, justifícalo: la regla es omitirlo.
- ¿El resultado sigue siendo comprensible con cinco a doce tarjetas? Si no, ¿puedo eliminar detalle o separar el mapa?

**Antipatrones:** inventar coordenadas; duplicar bloques por invocación; convertir cada función en tarjeta; usar una sola bola para todo el programa; poner aristas decorativas sin dirección; etiquetar `paralelo` sin concurrencia; llamar `error` a una rama de negocio; esconder un fallo porque el padre lo capturó; adornar con métricas que no salieron de la traza; o presentar el mapa como análisis estático cuando solo refleja instrumentación.

## 1.8 Diagramas de referencia: de la señal a la causa

Estos esquemas son **ejemplos didácticos para razonar**, no manifiestos listos para copiar ni trazas reales. La notación `── tipo · etiqueta ──▶` indica la clase de relación y el dato o motivo que la justifica. Los corchetes son bloques con `id` y etiqueta visible; las fórmulas dentro o junto a ellos muestran qué variable nace o cambia en esa operación. Una variable intermedia puede viajar como `dato` y aparecer en el inspector; no necesariamente es un nodo. Convierte el esquema a `sistema.md` con la sintaxis de la sección 3 y elimina toda coordenada. Para que tenga electrones, la llamada debe existir de verdad entre funciones instrumentadas con esos IDs.

### Ejemplo 1 · Sensor, lectura, magnitud, comparación y consecuencia

```text
[sensor.leer · Leer temperatura]              rol: SENSOR / ENTRADA
    recibe: sensor disponible                 devuelve: crudo ADC
    │
    └── llamada · muestra cruda ──▶ [magnitud.convertir · Convertir a temperatura]
                                      recibe: crudo ADC
                                      operación: T ← crudo × escala + offset
                                      devuelve: T en °C       ◀ nace la variable T
                                      │
                                      └── llamada · T en °C ──▶ [control.evaluar · Evaluar umbral]   rol: POLÍTICA
                                   recibe: T, T_max
                                   decisión: ¿T > T_max?
                                   │
                                   ├── rama · T > T_max ──▶ [enfriador.activar]
                                   │                         causa: encender ventilador
                                   │                         devuelve: salida = ON
                                   │
                                   └── rama · T ≤ T_max ──▶ [control.mantener]
                                                             causa: no cambiar la salida
                                                             devuelve: salida = estado actual
```

**Lectura:** el primer bloque no «es» el termómetro físico; representa la frontera observable donde el programa lo lee. La conversión es una operación con nombre propio porque transforma una señal sin unidades en una magnitud interpretable. `T`, `T_max`, `crudo ADC` y `salida` son datos; los nodos son las operaciones. La decisión tiene dos aristas `rama` declaradas, pero una ejecución concreta solo enciende la alternativa elegida. Si el código real llama a ambas funciones sin condición, no son ramas excluyentes: corrige el modelo o la instrumentación.

### Ejemplo 2 · PID: tres operaciones cooperan para producir una orden

```text
[imu.adquirir · Adquirir postura]                         rol: SENSOR
    devuelve: θ_k [rad]
    │
    └── flujo · θ_k ──▶ [error.calcular · Calcular error]
                             θ_ref ──┐
                             θ_k ────┴──▶ e_k ← θ_ref − θ_k       ◀ nace e_k
                             │
             ┌───────────────┼───────────────────┐
             │ flujo · e_k   │ flujo · e_k       │ flujo · e_k
             ▼               ▼                   ▼
   [p.calcular]           [i.acumular]       [d.calcular]
   P_k ← Kp · e_k         I_k ← saturar(     D_k ← Kd · (e_k − e_k−1) / Δt
                              I_k−1 + Ki · e_k · Δt)
             │               │                   │
             └──── flujo · P_k, I_k, D_k ────────┘
                             ▼
                  [pid.sumar · Sumar contribuciones]          rol: NÚCLEO
                      u_raw ← P_k + I_k + D_k                  ◀ nace u_raw [%]
                      │
                      └── flujo · u_raw ──▶ [salida.saturar · Limitar orden]
                                                u_sat ← clip(u_raw, −100, +100)   ◀ nace u_sat
                                                │
                                                └── flujo · u_sat ──▶ [motor.aplicar · Aplicar tensión]
                                                                          τ_k [N·m]      ◀ nace τ_k
                                                                          │
                                                                          └── flujo · τ_k ──▶ [planta.evolucionar · Mover balancín]
                                                                                                  θ_k+1 [rad]  ◀ nueva medición
                                                                                                  └── flujo · realimentación ──▶ [imu.adquirir]
```

**Lectura:** la señal se ensancha en tres ramas de cálculo que representan el error actual, su historia acumulada y su pendiente; luego se vuelven a juntar en una suma. Aquí las flechas de cálculo se etiquetan `flujo` porque el diagrama muestra **dependencia de datos**, no necesariamente quién llama a quién en el código. En una implementación concreta, el padre que invoque a los tres cálculos y a la suma debe ser el que registre el runtime; si se ejecutan secuencialmente, no declares `paralelo`. La realimentación es un flujo de señal: si el programa repite el ciclo llamando de nuevo a la etapa de adquisición, la repetición observada podrá modelarse como proceso repetido y `bucle` según la jerarquía real. El laboratorio cuenta esta historia con datos curados propios; no es una traza de este hipotético PID.

### Ejemplo 3 · Guardas de arranque: primero una condición, después la consecuencia

```text
[arranque.verificar · Iniciar comprobación]
    recibe: V_bat, θ_0
    │
    ├── rama · V_bat < V_min ──▶ [arranque.rechazar_bateria · Batería baja]
    │                               causa: detener; el motor no se habilita
    │
    └── rama · V_bat ≥ V_min ──▶ [postura.verificar · Comprobar inclinación]
                                      recibe: θ_0
                                      │
                                      ├── rama · |θ_0| > θ_max ──▶ [arranque.rechazar_postura]
                                      │                               causa: fuera de rango seguro
                                      │
                                      └── rama · |θ_0| ≤ θ_max ──▶ [giroscopio.calibrar · Calibrar reposo]
                                                                          β ← −media(ω_reposo)   ◀ nace β
                                                                          │
                                                                          └── llamada · β ──▶ [pid.habilitar · Habilitar PID]
                                                                                                  on ← 1 ; I ← 0
                                                                                                  causa: permiso para controlar
```

**Lectura:** las salidas de rechazo son estados terminales del intento de arranque, no errores de programación; por eso no se modelan como `error` si el programa no lanza una excepción. Cada verificación intermedia puede ser un bloque porque tiene contrato y decide si el siguiente puede existir. El camino feliz es `verificar → postura.verificar → giroscopio.calibrar → pid.habilitar`; las ramas rojas de un visor son alternativas no recorridas. Un `on ← 1` es una variable de estado dentro del bloque, no un nodo separado llamado «on».

### Ejemplo 4 · Falla, reintento y respaldo: tres causas distintas

```text
[datos.cargar · Cargar información]                       rol: NÚCLEO
    │
    ├── llamada · solicitud ──▶ [red.obtener · Consultar servicio]    rol: RED / EXTERNO
    │                                  │
    │                                  ├── error · tiempo agotado ──┐
    │                                  └── error · HTTP 5xx ────────┴──▶ [datos.cargar]
    │                                                                     │
    │                                     ┌───────────────────────────────┘
    │                                     │
    ├── bucle · otro intento ──▶ [red.obtener]           causa: quedan intentos
    │
    └── llamada · intentos agotados ──▶ [datos.usar_respaldo · Usar caché local]
                                           causa: entregar una respuesta degradada
                                           devuelve: datos_marcados_como(cache)
```

**Lectura:** el hijo `red.obtener` falla y devuelve el control por una arista `error`. El padre decide entonces reintentar mediante un `bucle` (si hay otra llamada secuencial al mismo hijo) o continuar por el respaldo mediante una `llamada`; el respaldo no borra el error anterior. Si la arista de error no se declara, se pierde el viaje de regreso aunque el runtime sí haya marcado el span como fallido. El mensaje concreto (`timeout`, `HTTP 5xx`) pertenece al error de la ejecución; la etiqueta de la arista resume el motivo estructural.

### Ejemplo 5 · Abanico asíncrono y unión de resultados

```text
[panel.cargar · Cargar panel]                               rol: NÚCLEO
    │
    ├── paralelo · perfil ────▶ [perfil.obtener · Pedir perfil]       ── retorno ──┐
    ├── paralelo · precios ───▶ [precios.obtener · Pedir precios]     ── retorno ──┤
    └── paralelo · envíos ────▶ [envios.calcular · Estimar envíos]    ── retorno ──┘
                                                                                     │
    [panel.cargar] espera a que terminen los hijos y reúne sus resultados ◀──────────┘
    │
    └── llamada · resultados completos ──▶ [panel.componer · Componer respuesta]
```

**Lectura:** las tres salidas `paralelo` cuelgan del mismo padre lanzador; se declaran así porque las tareas se lanzan con concurrencia real (`asyncio.gather`, `rt.en_hilo`, etc.) y sus intervalos se solapan. Si el lanzador las ejecuta una tras otra, no hay paralelismo aunque el diagrama lo parezca. Los retornos vuelven al padre que espera; la composición final ocurre después y es otra llamada hija. Las duraciones de cada rama pueden diferir: el contador de electrones en vuelo debe leerse junto a la línea temporal, no como una promesa de que todas terminen juntas.

### Cómo usar estos ejemplos al pedirle un grafo a un LLM

1. Pide primero la historia y el vocabulario: «lee este sensor», «convierte a esta magnitud», «compara con este umbral», «si ocurre esto, causa aquello».
2. Pide distinguir operaciones de variables. Las operaciones son candidatas a nodos; las variables son contratos o datos transportados.
3. Pide clasificar cada unión como llamada, flujo de datos, rama, retorno, error, bucle, recursión o paralelo, con su motivo. No aceptes una lista de flechas sin semántica.
4. Pide que omita coordenadas y que use IDs `dominio.accion`, una explicación sencilla y el contrato visible en cada bloque.
5. Pide señalar qué afirmaciones son teóricas y cuáles provienen de una traza ejecutada. Solo estas últimas pueden presentarse como llamadas o tiempos observados.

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

## facturas.validar · Validar factura
- rol: NÚCLEO
- explica: Comprueba importes antes de continuar.
- hace: Valida el borrador y lo entrega al registro.
- recibe: borrador
- devuelve: factura válida
- fuente: app.py
- color: #1d4ed8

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
- **No escribas coordenadas para proyectos nuevos.** Declara `## id · Etiqueta` y las relaciones en `# Flujos`; MagataGraph calcula el layout por capas, orienta las aristas y separa las tarjetas automáticamente. Los ciclos se agrupan en componentes, las ramas se reparten en filas y la repulsión evita invasiones entre columnas. El orden de declaración es el desempate determinista.
- `pos: x,y` es opcional y sirve solo para conservar una composición manual. Si **algún** bloque carece de posición, se recolocan los nodos sin coordenadas alrededor de los que sí la tienen.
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
| Grafo sin coordenadas | Declarar bloques y flujos, omitiendo `pos` | Capas causales, menos cruces y separación automática sin solapes; el autor solo expresa qué se conecta con qué |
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
| `laboratorio/senal/activos/instrumento.css` + `tema-ide.css` | Estructura adaptable y tema grafito/azul inspirado en JetBrains (se concatenan al construir) |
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
| `magatagraph/activos/estilos.css` + `tema-ide.css` | Estructura base y tema grafito/azul inspirado en JetBrains (se concatenan al construir) |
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

Son 19 pruebas: manifiesto, errores, layout automático sin colisiones, runtime con anidamiento, excepciones, async, generadores e hilos, SSE, crawler real, construcción, andamiaje y coherencia del laboratorio. Las auditorías de navegador están en `_qa/`: `cdp_smoke.mjs`, `cdp_electrones.mjs`, `cdp_live.mjs`, `cdp_crawler.mjs`, `cdp_control.mjs`, `cdp_control_live.mjs`, `cdp_pid.mjs` y `cdp_responsive.mjs`; usan Chrome/Node en Windows y generan las capturas de `previews/`. La auditoría responsiva comprueba escritorio, tableta, móvil y alturas reducidas en ambos visores. Si tocas el visor, ejecuta las que correspondan además de las pruebas unitarias.

Las capturas de referencia están en `previews/`; el diseño se validó originalmente a 1440×900 y la adaptación a 1920×1080, 1536×768, 1366×768, 1230×614, 1024×768, 768×1024 y 390×844. Los límites conocidos: no hay autenticación ni acceso remoto, no es un APM de producción, no sustituye a OpenTelemetry, no analiza código estáticamente y un proyecto creado con `iniciar` no se actualiza solo cuando evoluciona este repositorio.
