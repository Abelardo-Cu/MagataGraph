"""Demo ejecutable del toolkit: cuatro pedidos, tres finales posibles.

Cada función es un bloque real. El decorador no cambia la lógica de negocio:
solo abre y cierra una traza para que el mapa pueda reproducirla.

Uso:
    python ejemplos/tienda/app.py --salida grabaciones/demo.jsonl
    python ejemplos/tienda/app.py --salida grabaciones/vivo.jsonl --sin-pausa
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
import time

RAIZ = Path(__file__).resolve().parents[2]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from magatagraph.runtime import MagataGraph  # noqa: E402


def construir_flujo(rt: MagataGraph):
    """Devuelve funciones instrumentadas; así cada ejecución usa su propia traza."""

    @rt.bloque("cliente.notificar", "Enviar respuesta al cliente")
    def notificar(pedido: dict) -> dict:
        time.sleep(0.14)
        if pedido["estado"] == "confirmado":
            mensaje = f"Tu pedido {pedido['id']} está confirmado. Total: ${pedido['total']:.2f}."
        else:
            mensaje = f"Tu pedido {pedido['id']} no pudo completarse: {pedido['motivo']}."
        pedido["mensaje"] = mensaje
        return pedido

    @rt.bloque("pedido.rechazar", "Cerrar con rechazo")
    def rechazar(pedido: dict, motivo: str) -> dict:
        time.sleep(0.09)
        pedido["estado"] = "rechazado"
        pedido["motivo"] = motivo
        return notificar(pedido)

    @rt.bloque("pedido.validar", "Validar reglas del carrito")
    def validar(pedido: dict) -> dict:
        time.sleep(0.11)
        if not pedido["articulos"]:
            return rechazar(pedido, "el carrito está vacío")
        pedido["total"] = round(sum(a["precio"] * a["cantidad"] for a in pedido["articulos"]), 2)
        return autorizar(pedido)

    @rt.bloque("pago.autorizar", "Solicitar autorización al banco")
    def autorizar(pedido: dict) -> dict:
        # En un sistema real: cliente HTTP, timeout, reintentos e idempotencia.
        time.sleep(0.36)
        if pedido["tarjeta"] == "rechazada":
            return rechazar(pedido, "el banco declinó el cobro")
        return reservar(pedido)

    @rt.bloque("inventario.reservar", "Apartar unidades del inventario")
    def reservar(pedido: dict) -> dict:
        time.sleep(0.21)
        pedido["reserva"] = f"RES-{pedido['id']}"
        return confirmar(pedido)

    @rt.bloque("pedido.confirmar", "Marcar el pedido como confirmado")
    def confirmar(pedido: dict) -> dict:
        time.sleep(0.1)
        pedido["estado"] = "confirmado"
        return notificar(pedido)

    def procesar(pedido: dict) -> dict:
        # recibir es la raíz de cada historia. Las demás funciones se llaman
        # dentro de ella, de modo que la jerarquía de spans coincide con el flujo.
        with rt.paso("pedido.recibir", nombre=f"Pedido {pedido['id']} · {pedido['cliente']}"):
            time.sleep(0.04)
            return validar(pedido)

    return procesar


def escenarios() -> list[dict]:
    return [
        {
            "id": "1042",
            "cliente": "Ana",
            "tarjeta": "aprobada",
            "articulos": [{"nombre": "Café", "precio": 48.0, "cantidad": 1}, {"nombre": "Taza", "precio": 32.0, "cantidad": 1}],
        },
        {"id": "1043", "cliente": "Beto", "tarjeta": "aprobada", "articulos": []},
        {
            "id": "1044",
            "cliente": "Carla",
            "tarjeta": "rechazada",
            "articulos": [{"nombre": "Libro", "precio": 120.0, "cantidad": 1}],
        },
        {
            "id": "1045",
            "cliente": "Diego",
            "tarjeta": "aprobada",
            "articulos": [{"nombre": "Lámpara", "precio": 89.5, "cantidad": 2}],
        },
    ]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--salida", default="grabaciones/vivo.jsonl", help="archivo JSONL de eventos")
    parser.add_argument("--pausa", type=float, default=0.16, help="segundos entre pedidos")
    parser.add_argument("--sin-pausa", action="store_true", help="no espera entre pedidos (modo en vivo)")
    args = parser.parse_args()
    pausa = 0.0 if args.sin_pausa else max(0.0, args.pausa)

    rt = MagataGraph(args.salida)
    procesar = construir_flujo(rt)
    resultados = []
    for indice, pedido in enumerate(escenarios()):
        resultados.append(procesar(pedido))
        if pausa and indice < len(escenarios()) - 1:
            time.sleep(pausa)

    print(json.dumps({"traza": str(Path(args.salida).resolve()), "pedidos": resultados}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
