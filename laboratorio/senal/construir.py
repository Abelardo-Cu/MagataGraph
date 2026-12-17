"""Empaqueta el laboratorio de señales en un único HTML sin dependencias."""
from __future__ import annotations

import json
from pathlib import Path

from .datos import VERSION, construir_datos

AQUI = Path(__file__).resolve().parent


def construir(salida: Path | None = None) -> Path:
    salida = Path(salida) if salida else AQUI / "dist" / "index.html"
    activos = AQUI / "activos"
    html = (activos / "instrumento.html").read_text(encoding="utf-8")
    css = "\n".join(
        (activos / nombre).read_text(encoding="utf-8")
        for nombre in ("instrumento.css", "tema-ide.css")
    )
    js = (activos / "instrumento.js").read_text(encoding="utf-8")
    datos = construir_datos()
    # Dentro de un <script> de tipo JSON basta impedir el cierre prematuro de etiqueta.
    empaquetado = json.dumps(datos, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    html = html.replace("/*__CSS__*/", css).replace("/*__DATA__*/", empaquetado).replace("/*__JS__*/", js)
    salida.parent.mkdir(parents=True, exist_ok=True)
    salida.write_text(html, encoding="utf-8", newline="\n")
    return salida


if __name__ == "__main__":
    import sys

    destino = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    archivo = construir(destino)
    datos = construir_datos()
    print(f"MagataGraph Lab {VERSION}: {archivo}")
    for g in datos["grafos"].values():
        print(f"  {g['index']} {g['id']}: {len(g['nodes'])} nodos, {len(g['edges'])} conexiones, {g['electrones']} electrones, {len(g['variables'])} símbolos")
