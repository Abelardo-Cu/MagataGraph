"""Ejecuta este archivo y mira cómo la actividad llega a tu mapa."""

from __future__ import annotations

import time

from magatagraph.runtime import MagataGraph

rt = MagataGraph()


@rt.bloque("nucleo.procesar")
def procesar(texto: str) -> str:
    time.sleep(0.55)
    return entregar(texto.upper())


@rt.bloque("salida.entregar")
def entregar(texto: str) -> str:
    time.sleep(0.30)
    print("Resultado:", texto)
    return texto


@rt.bloque("entrada.recibir")
def recibir(texto: str) -> str:
    time.sleep(0.25)
    # Cada llamada vive dentro de la anterior: recibir -> procesar -> entregar.
    # Así los spans forman la misma cadena que muestra el mapa.
    return procesar(texto.strip())


if __name__ == "__main__":
    recibir("hola, MagataGraph")
