# Pedido bajo control
> Un sistema pequeño para entender una idea grande: el código explica qué hace, la traza muestra cómo se mueve.

# Bloques

## pedido.recibir · Recibir pedido
- rol: ENTRADA
- explica: La puerta de entrada convierte una compra en un pedido trazable.
- hace: Reúne cliente, artículos y tarjeta; después entrega el pedido al resto del flujo.
- recibe: carrito + cliente
- devuelve: pedido con id
- fuente: ejemplos/tienda/app.py
- color: #0f766e
- pos: 34,166

## pedido.validar · Validar carrito
- rol: NÚCLEO
- explica: Primera decisión real del sistema.
- hace: Comprueba que haya artículos, calcula el total y elige entre cobrar o rechazar.
- recibe: pedido
- devuelve: total listo o motivo de rechazo
- fuente: ejemplos/tienda/app.py
- color: #1d4ed8
- pos: 304,166

## pago.autorizar · Autorizar pago
- rol: RIESGO / EXTERNO
- explica: Representa la llamada al banco; el sistema no controla su respuesta.
- hace: Espera la decisión del banco y continúa solo si el cobro queda aprobado.
- recibe: pedido + total
- devuelve: aprobado o rechazado
- fuente: ejemplos/tienda/app.py
- color: #c2410c
- pos: 576,110

## inventario.reservar · Reservar stock
- rol: NÚCLEO
- explica: Aparta las unidades antes de prometer el pedido.
- hace: Descuenta existencias y entrega el pedido listo para confirmar.
- recibe: pedido aprobado
- devuelve: pedido con stock apartado
- fuente: ejemplos/tienda/app.py
- color: #6d28d9
- pos: 576,282

## pedido.confirmar · Confirmar pedido
- rol: ÉXITO
- explica: La rama feliz deja de ser una intención y se vuelve un hecho.
- hace: Marca el pedido como confirmado y lo manda a notificar.
- recibe: pedido con stock
- devuelve: pedido confirmado
- fuente: ejemplos/tienda/app.py
- color: #15803d
- pos: 874,110

## pedido.rechazar · Rechazar pedido
- rol: SALIDA DE ERROR
- explica: Un rechazo también es parte del camino, no una excepción invisible.
- hace: Registra el motivo y prepara una salida ordenada en lugar de dejar el proceso a medias.
- recibe: motivo del rechazo
- devuelve: pedido rechazado
- fuente: ejemplos/tienda/app.py
- color: #be123c
- pos: 576,378

## cliente.notificar · Notificar cliente
- rol: SALIDA
- explica: Toda rama termina en el mismo lugar: una persona recibe una respuesta.
- hace: Envía el estado final del pedido y cierra la ejecución.
- recibe: pedido confirmado o rechazado
- devuelve: mensaje enviado
- fuente: ejemplos/tienda/app.py
- color: #0369a1
- pos: 874,378

# Flujos

## pedido.recibir -> pedido.validar · carrito
- explica: El pedido ya está armado y puede validarse.
- dato: id, cliente, artículos, tarjeta
- ms: 110

## pedido.validar -> pago.autorizar · a cobrar
- explica: Hay artículos y ya existe un total.
- dato: pedido + total
- ms: 380

## pedido.validar -> pedido.rechazar · inválido
- explica: El carrito no cumple una regla de negocio.
- dato: motivo del rechazo
- ms: 90

## pago.autorizar -> inventario.reservar · aprobado
- explica: El banco autorizó el cobro.
- dato: pedido + autorización
- ms: 220

## pago.autorizar -> pedido.rechazar · declinado
- explica: El banco no autorizó el cobro.
- dato: motivo del rechazo
- ms: 90

## inventario.reservar -> pedido.confirmar · stock
- explica: Las unidades ya quedaron apartadas.
- dato: pedido + reserva
- ms: 100

## pedido.confirmar -> cliente.notificar · confirmado
- explica: El pedido se confirmó y hay que contarlo.
- dato: pedido confirmado
- ms: 150

## pedido.rechazar -> cliente.notificar · motivo
- explica: El cliente necesita saber por qué no siguió su pedido.
- dato: pedido + motivo
- ms: 150
