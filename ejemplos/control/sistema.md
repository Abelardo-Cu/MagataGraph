# MagataGraph · flujos de control

> Ramas, bucles, recursión, errores, async e hilos en un mismo mapa.
> Cada arista lleva un tipo; cada electrón muestra qué camino tomó el programa.

# Bloques

## rama.decidir · Decidir compra
- rol: decisión
- explica: Un if/elif/else solo recorre la rama que realmente se ejecuta.
- hace: Si el monto es menor o igual a 50 llama a Aprobar; si no, a Rechazar.
- recibe: monto
- devuelve: decisión de la compra
- fuente: ejemplos/control/app.py
- color: #c2410c
- pos: 36,120

## rama.aprobar · Aprobar compra
- rol: rama sí
- explica: Esta hoja solo se enciende cuando se toma el camino aprobado.
- hace: Devuelve la compra aprobada y retorna el control a Decidir.
- recibe: monto
- devuelve: compra aprobada
- fuente: ejemplos/control/app.py
- color: #0f766e
- pos: 300,34

## rama.rechazar · Rechazar compra
- rol: rama no
- explica: La rama alternativa no se ejecuta en la misma llamada que Aprobar.
- hace: Devuelve la compra rechazada y retorna el control a Decidir.
- recibe: monto
- devuelve: compra rechazada
- fuente: ejemplos/control/app.py
- color: #b4234d
- pos: 300,190

## ciclo.iterar · Iterar con corte
- rol: bucle
- explica: for, continue y break se ven como llamadas repetidas y un final temprano.
- hace: Salta la vuelta 1 con continue; atiende las vueltas 0, 2 y 3; corta con break.
- recibe: rango de seis valores
- devuelve: suma de las vueltas atendidas
- fuente: ejemplos/control/app.py
- color: #6d28d9
- pos: 550,120

## ciclo.cuerpo · Atender vuelta
- rol: cuerpo
- explica: Cada invocación recibe un electrón nuevo y vuelve al bucle al terminar.
- hace: Multiplica la vuelta por diez; no se llama cuando continue la salta.
- recibe: número de vuelta
- devuelve: vuelta multiplicada por diez
- fuente: ejemplos/control/app.py
- color: #7c3aed
- pos: 824,120

## rec.factorial · Factorial recursivo
- rol: recursión
- explica: La función se llama a sí misma; cada nivel usa la misma arista de recursión.
- hace: Multiplica n por factorial(n-1) hasta llegar al caso base n<=1.
- recibe: n
- devuelve: factorial de n
- fuente: ejemplos/control/app.py
- color: #0369a1
- pos: 1060,72

## error.llamar · Intentar y recuperar
- rol: manejo de error
- explica: El try recibe un retorno de error; el except se recupera y continúa.
- hace: Llama a la pasarela; si lanza PasarelaCaida, llama al respaldo.
- recibe: petición
- devuelve: respuesta de la pasarela o del respaldo
- fuente: ejemplos/control/app.py
- color: #0f766e
- pos: 36,444

## error.riesgo · Pasarela externa
- rol: puede fallar
- explica: Termina con excepción; su electrón de llamada se marca en error.
- hace: Lanza PasarelaCaida después de una espera breve.
- recibe: petición
- devuelve: excepción PasarelaCaida
- fuente: ejemplos/control/app.py
- color: #be123c
- pos: 300,360

## error.respaldo · Usar respaldo
- rol: recuperación
- explica: El padre atrapa el error y sigue por este camino alternativo.
- hace: Devuelve una respuesta desde la caché local.
- recibe: petición
- devuelve: respuesta de respaldo
- fuente: ejemplos/control/app.py
- color: #0f766e
- pos: 300,520

## async.lanzar · Lanzar en paralelo
- rol: async
- explica: asyncio.gather abre dos hijos que avanzan al mismo tiempo.
- hace: Espera a que terminen Tarea A y Tarea B; sus recorridos se solapan.
- recibe: ninguna entrada
- devuelve: lista con A y B
- fuente: ejemplos/control/app.py
- color: #7c3aed
- pos: 550,444

## async.tarea_a · Tarea A lenta
- rol: tarea async
- explica: Es la hija que tarda más; su retorno llega después del de B.
- hace: Espera 260 ms de forma asíncrona sin bloquear a su hermana.
- recibe: nada
- devuelve: letra A
- fuente: ejemplos/control/app.py
- color: #0891b2
- pos: 824,350

## async.tarea_b · Tarea B rápida
- rol: tarea async
- explica: Avanza en paralelo con A y devuelve su resultado primero.
- hace: Espera 120 ms de forma asíncrona.
- recibe: nada
- devuelve: letra B
- fuente: ejemplos/control/app.py
- color: #2563eb
- pos: 824,520

## hilo.lanzar · Lanzar tres hilos
- rol: hilos
- explica: rt.en_hilo hereda el padre y conserva la trazabilidad entre hilos.
- hace: Lanza tres obreros y hace join; el mismo tramo lleva tres electrones.
- recibe: ninguna entrada
- devuelve: tres resultados
- fuente: ejemplos/control/app.py
- color: #b45309
- pos: 1060,400

## hilo.trabajar · Trabajar en un hilo
- rol: obrero
- explica: Cada hilo es un hijo independiente del lanzador; todos vuelven a él.
- hace: Duerme un tiempo distinto y devuelve el cuadrado de su índice.
- recibe: índice 0, 1 o 2
- devuelve: índice al cuadrado
- fuente: ejemplos/control/app.py
- color: #d97706
- pos: 1060,566

# Flujos

## rama.decidir -> rama.aprobar · aprobada
- tipo: rama
- dato: monto <= 50
- explica: Camino verdadero del if.
- ms: 260

## rama.aprobar -> rama.decidir · resultado
- tipo: retorno
- dato: compra aprobada
- explica: Vuelve al decidor después de aprobar.
- ms: 230

## rama.decidir -> rama.rechazar · rechazada
- tipo: rama
- dato: monto > 50
- explica: Camino falso del if.
- ms: 260

## rama.rechazar -> rama.decidir · resultado
- tipo: retorno
- dato: compra rechazada
- explica: Vuelve al decidor después de rechazar.
- ms: 230

## ciclo.iterar -> ciclo.cuerpo · cada vuelta
- tipo: bucle
- dato: siguiente número
- explica: Se reutiliza en cada iteración; no se dispara en continue.
- ms: 230

## ciclo.cuerpo -> ciclo.iterar · vuelve
- tipo: retorno
- dato: valor de la vuelta
- explica: Retorno de cada iteración antes de la siguiente o del break.
- ms: 190

## rec.factorial -> rec.factorial · n-1
- tipo: recursion
- dato: n-1
- explica: Autoenlace recursivo mientras n sea mayor que uno.
- ms: 260

## rec.factorial -> rec.factorial · factorial
- tipo: retorno
- dato: resultado del nivel
- explica: Cada nivel devuelve el resultado hacia su invocador anterior.
- ms: 230

## error.llamar -> error.riesgo · intentar
- tipo: llamada
- dato: petición
- explica: El try delega en la operación que puede fallar.
- ms: 280

## error.riesgo -> error.llamar · excepción
- tipo: error
- dato: PasarelaCaida
- explica: La llamada regresa fallida; el electrón de ida se marca en error.
- ms: 300

## error.llamar -> error.respaldo · except
- tipo: llamada
- dato: petición
- explica: El manejador de excepciones elige el camino de recuperación.
- ms: 260

## error.respaldo -> error.llamar · respuesta
- tipo: retorno
- dato: respuesta de respaldo
- explica: La recuperación termina normalmente.
- ms: 240

## async.lanzar -> async.tarea_a · gather
- tipo: paralelo
- dato: corrutina A
- explica: Primer hijo concurrente; tarda más.
- ms: 300

## async.tarea_a -> async.lanzar · A lista
- tipo: retorno
- dato: A
- explica: Retorno de la tarea lenta.
- ms: 240

## async.lanzar -> async.tarea_b · gather
- tipo: paralelo
- dato: corrutina B
- explica: Segundo hijo concurrente; comparte el intervalo con A.
- ms: 300

## async.tarea_b -> async.lanzar · B lista
- tipo: retorno
- dato: B
- explica: Retorno de la tarea rápida.
- ms: 240

## hilo.lanzar -> hilo.trabajar · obrero
- tipo: paralelo
- dato: índice
- explica: Un hilo por cada electrón; el tramo se comparte entre ellos.
- ms: 280

## hilo.trabajar -> hilo.lanzar · join
- tipo: retorno
- dato: resultado del obrero
- explica: El lanzador espera el join y recibe cada resultado.
- ms: 240
