"""Un mapa pequeño de todos los controles de flujo, instrumentado con MagataGraph.

    python ejemplos/control/app.py
    python ejemplos/control/app.py --sin-grafico

Cada familia es un componente independiente: se puede copiar un decorador y
sus aristas tipadas a cualquier proyecto. La traza se escribe sin cambios de
API: los bloques siguen siendo funciones normales de Python.
"""

from __future__ import annotations

import argparse
import asyncio
from pathlib import Path
import sys
import time

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from magatagraph.constructor import construir  # noqa: E402
from magatagraph.runtime import MagataGraph  # noqa: E402

rt = MagataGraph()


def pausa(ms: int) -> None:
    time.sleep(ms / 1000)


# ── 1. if / elif / else: el camino tomado es el hijo que se llama ──────────
@rt.bloque("rama.aprobar", "Aprobar compra")
def aprobar(monto: float) -> str:
    pausa(90)
    return f"aprobada por {monto:.2f}"


@rt.bloque("rama.rechazar", "Rechazar compra")
def rechazar(monto: float) -> str:
    pausa(70)
    return f"rechazada por {monto:.2f}"


@rt.bloque("rama.decidir", "Decidir compra")
def decidir(monto: float) -> str:
    pausa(280)  # trabajo propio antes de decidir y llamar a la rama
    if monto <= 50:
        resultado = aprobar(monto)
    else:
        resultado = rechazar(monto)
    pausa(250)      # el padre sigue vivo mientras llega el retorno
    return resultado


# ── 2. for / while, continue y break: vueltas y salida temprana ────────────
@rt.bloque("ciclo.cuerpo", "Atender vuelta")
def atender_vuelta(n: int) -> int:
    pausa(80)
    return n * 10


@rt.bloque("ciclo.iterar", "Iterar con corte")
def iterar() -> int:
    pausa(250)
    total = 0
    for n in range(6):
        if n == 1:       # continue: esta vuelta no llama al cuerpo
            continue
        total += atender_vuelta(n)
        pausa(450)   # primero regresa el valor; luego sale la próxima vuelta
        if n == 3:       # break: no hay más vueltas
            break
    return total


# ── 3. recursión y pila de retornos ────────────────────────────────────────
@rt.bloque("rec.factorial", "Factorial recursivo")
def factorial(n: int) -> int:
    pausa(280)
    if n <= 1:
        return 1
    resultado = n * factorial(n - 1)
    pausa(250)
    return resultado


# ── 4. excepción: el hijo falla, devuelve error y el padre se recupera ─────
class PasarelaCaida(RuntimeError):
    pass


@rt.bloque("error.riesgo", "Pasarela externa")
def pasarela() -> str:
    pausa(65)
    raise PasarelaCaida("la pasarela no responde")


@rt.bloque("error.respaldo", "Usar respaldo")
def respaldo() -> str:
    pausa(95)
    return "desde la caché local"


@rt.bloque("error.llamar", "Intentar y recuperar")
def intentar_con_recuperacion() -> str:
    pausa(280)
    try:
        return pasarela()
    except PasarelaCaida:
        pausa(620)   # primero regresa el error; después el padre pide el respaldo
        resultado = respaldo()
        pausa(280)
        return resultado


# ── 5. async / await / gather: dos hijos avanzan a la vez ──────────────────
@rt.bloque("async.tarea_a", "Tarea A · lenta")
async def tarea_a() -> str:
    await asyncio.sleep(0.26)
    return "A"


@rt.bloque("async.tarea_b", "Tarea B · rápida")
async def tarea_b() -> str:
    await asyncio.sleep(0.12)
    return "B"


@rt.bloque("async.lanzar", "Lanzar en paralelo")
async def lanzar_async() -> list[str]:
    await asyncio.sleep(0.32)
    resultado = list(await asyncio.gather(tarea_a(), tarea_b()))
    await asyncio.sleep(0.26)
    return resultado


# ── 6. hilos: rt.en_hilo hereda el padre; join cierra la espera ────────────
@rt.bloque("hilo.trabajar", "Trabajar en un hilo")
def trabajar_hilo(i: int) -> int:
    pausa(160 + 40 * i)
    return i * i


@rt.bloque("hilo.lanzar", "Lanzar tres hilos")
def lanzar_hilos() -> list[int]:
    pausa(310)
    hilos = [rt.en_hilo(trabajar_hilo, i, nombre=f"obrero-{i}") for i in range(3)]
    for hilo in hilos:
        hilo.join()
    pausa(270)
    return [0, 1, 4]


def ejecutar() -> dict:
    return {
        "compra_1": decidir(35),
        "compra_2": decidir(90),
        "suma": iterar(),
        "factorial": factorial(4),
        "recuperacion": intentar_con_recuperacion(),
        "async": asyncio.run(lanzar_async()),
        "hilos": lanzar_hilos(),
    }


def main(argv: list[str] | None = None) -> int:
    for flujo in (sys.stdout, sys.stderr):
        try:
            flujo.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass
    parser = argparse.ArgumentParser(description="Flujos de control observables con MagataGraph.")
    parser.add_argument("--traza", default=str(AQUI / "grabaciones" / "vivo.jsonl"))
    parser.add_argument("--sin-grafico", action="store_true")
    args = parser.parse_args(argv)
    traza = Path(args.traza).expanduser().resolve()
    traza.parent.mkdir(parents=True, exist_ok=True)
    traza.unlink(missing_ok=True)
    rt.archivo = traza
    resultado = ejecutar()
    for nombre, valor in resultado.items():
        print(f"{nombre:>12}: {valor}")
    print(f"Traza JSONL: {traza}")
    if not args.sin_grafico:
        salida = construir(AQUI / "sistema.md", AQUI / "dist" / "index.html", traza)
        print(f"MagataGraph HTML: {salida['salida']} · {salida['bloques']} bloques, {salida['flujos']} flujos, {salida['tramos']} tramos.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
