"""Crawler BFS mínimo, con fetch HTTP real e instrumentado con MagataGraph.

Uso:
    python ejemplos/crawler/app.py
    python ejemplos/crawler/app.py --url https://example.com --max-paginas 5 --profundidad 1

Sin --url se usa un sitio local incluido (no requiere internet). --ritmo-ms añade
una pausa pedagógica entre etapas para que los electrones sean inspeccionables;
usa --ritmo-ms 0 para medir el crawl sin ese ritmo adicional.
"""

from __future__ import annotations

import argparse
from collections import deque
from html.parser import HTMLParser
from pathlib import Path
import posixpath
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urldefrag, urljoin, urlsplit, urlunsplit
from urllib.request import Request, urlopen

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))
if str(AQUI) not in sys.path:
    sys.path.insert(0, str(AQUI))

from magatagraph.constructor import construir  # noqa: E402
from magatagraph.runtime import MagataGraph  # noqa: E402
from sitio_demo import sitio_demo  # noqa: E402

rt = MagataGraph()
_RITMO_MS = 120
_EXTENSIONES_NO_HTML = {
    ".7z", ".avi", ".css", ".csv", ".doc", ".docx", ".gif", ".gz", ".ico", ".jpeg",
    ".jpg", ".js", ".json", ".mp3", ".mp4", ".pdf", ".png", ".ppt", ".pptx", ".rar",
    ".svg", ".tar", ".webm", ".webp", ".xls", ".xlsx", ".xml", ".zip",
}


def ritmo() -> None:
    """Pausa opcional del modo demo, fuera del algoritmo si vale cero."""
    if _RITMO_MS > 0:
        time.sleep(_RITMO_MS / 1000)


class LectorEnlaces(HTMLParser):
    """Recolector mínimo de atributos href dentro de etiquetas <a>."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.enlaces: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag.lower() != "a":
            return
        for clave, valor in attrs:
            if clave.lower() == "href" and valor:
                self.enlaces.append(valor.strip())


def normalizar_enlace(base: str, href: str) -> str | None:
    """Resuelve href contra base y devuelve una URL http(s) canónica o None."""
    href = href.strip()
    if not href or href.startswith(("#", "mailto:", "tel:", "javascript:", "data:")):
        return None
    absoluta = urldefrag(urljoin(base, href)).url
    partes = urlsplit(absoluta)
    esquema = partes.scheme.lower()
    try:
        puerto = partes.port
    except ValueError:
        return None
    if esquema not in {"http", "https"} or not partes.hostname:
        return None
    host = partes.hostname.lower()
    netloc = f"[{host}]" if ":" in host else host
    if puerto is not None and not ((esquema == "http" and puerto == 80) or (esquema == "https" and puerto == 443)):
        netloc += f":{puerto}"
    ruta = posixpath.normpath("/" + (partes.path or "").lstrip("/"))
    if not ruta.startswith("/"):
        ruta = "/" + ruta
    if ruta != "/":
        ruta = ruta.rstrip("/")
    return urlunsplit((esquema, netloc, ruta, partes.query, ""))


@rt.bloque("red.fetch")
def fetch(url: str, *, timeout: float, max_bytes: int) -> tuple[str | None, str]:
    """GET real. Devuelve (html, estado); los errores se vuelven resultado observable."""
    peticion = Request(url, headers={"User-Agent": "MagataGraphCrawler/0.3 (prototipo local)"})
    try:
        with urlopen(peticion, timeout=timeout) as respuesta:
            tipo = respuesta.headers.get_content_type()
            codigo = respuesta.status
            if tipo not in {"text/html", "application/xhtml+xml"}:
                ritmo()
                return None, f"omitida · contenido {tipo}"
            charset = respuesta.headers.get_content_charset() or "utf-8"
            datos = respuesta.read(max_bytes + 1)
        truncado = len(datos) > max_bytes
        datos = datos[:max_bytes]
        try:
            texto = datos.decode(charset, errors="replace")
        except LookupError:
            texto = datos.decode("utf-8", errors="replace")
        ritmo()
        nota = f" · truncado a {max_bytes} bytes" if truncado else ""
        return texto, f"HTTP {codigo} · {tipo} · {len(datos)} bytes{nota}"
    except (HTTPError, URLError, TimeoutError, OSError, ValueError) as exc:
        ritmo()
        return None, f"error de red · {type(exc).__name__}: {exc}"


@rt.bloque("cola.encolar")
def encolar(url: str, profundidad: int, cola: deque[tuple[str, int]]) -> int:
    cola.append((url, profundidad))
    ritmo()
    return profundidad


@rt.bloque("enlaces.filtrar")
def filtrar_enlaces(
    crudos: list[str],
    url_actual: str,
    profundidad: int,
    *,
    max_profundidad: int,
    max_paginas: int,
    netloc_semilla: str,
    descubiertas: set[str],
    vistas: set[str],
    cola: deque[tuple[str, int]],
) -> int:
    """Política de admisión: misma sede, HTML, sin duplicados y dentro del cupo."""
    if profundidad >= max_profundidad:
        ritmo()
        return 0
    aceptados = 0
    for href in crudos:
        if len(descubiertas) >= max_paginas:
            break
        url = normalizar_enlace(url_actual, href)
        if url is None:
            continue
        partes = urlsplit(url)
        if partes.netloc.lower() != netloc_semilla:
            continue
        if posixpath.splitext(partes.path)[1].lower() in _EXTENSIONES_NO_HTML:
            continue
        if url in descubiertas or url in vistas:
            continue
        descubiertas.add(url)
        ritmo()
        encolar(url, profundidad + 1, cola)
        aceptados += 1
    if aceptados == 0:
        ritmo()
    return aceptados


@rt.bloque("html.analizar")
def analizar_html(
    html_texto: str,
    url_actual: str,
    profundidad: int,
    *,
    max_profundidad: int,
    max_paginas: int,
    netloc_semilla: str,
    descubiertas: set[str],
    vistas: set[str],
    cola: deque[tuple[str, int]],
) -> int:
    lector = LectorEnlaces()
    lector.feed(html_texto)
    lector.close()
    ritmo()
    return filtrar_enlaces(
        lector.enlaces,
        url_actual,
        profundidad,
        max_profundidad=max_profundidad,
        max_paginas=max_paginas,
        netloc_semilla=netloc_semilla,
        descubiertas=descubiertas,
        vistas=vistas,
        cola=cola,
    )


@rt.bloque("pagina.procesar")
def procesar_pagina(
    url: str,
    profundidad: int,
    *,
    timeout: float,
    max_bytes: int,
    max_profundidad: int,
    max_paginas: int,
    netloc_semilla: str,
    descubiertas: set[str],
    vistas: set[str],
    cola: deque[tuple[str, int]],
) -> dict:
    ritmo()
    html_texto, estado = fetch(url, timeout=timeout, max_bytes=max_bytes)
    if html_texto is None:
        return {"url": url, "profundidad": profundidad, "ok": False, "estado": estado, "nuevos": 0}
    ritmo()
    nuevos = analizar_html(
        html_texto,
        url,
        profundidad,
        max_profundidad=max_profundidad,
        max_paginas=max_paginas,
        netloc_semilla=netloc_semilla,
        descubiertas=descubiertas,
        vistas=vistas,
        cola=cola,
    )
    return {"url": url, "profundidad": profundidad, "ok": True, "estado": estado, "nuevos": nuevos}


@rt.bloque("crawler.resumir")
def resumir_crawl(
    paginas: list[dict],
    pendientes: int,
    max_paginas: int,
    max_profundidad: int,
) -> dict:
    ritmo()
    return {
        "paginas": paginas,
        "intentadas": len(paginas),
        "correctas": sum(1 for p in paginas if p["ok"]),
        "fallidas": sum(1 for p in paginas if not p["ok"]),
        "encolados_por_filtro": sum(p["nuevos"] for p in paginas),
        "pendientes": pendientes,
        "max_paginas": max_paginas,
        "max_profundidad": max_profundidad,
    }


@rt.bloque("crawler.orquestar")
def orquestar_crawl(
    url_semilla: str,
    *,
    max_paginas: int,
    max_profundidad: int,
    timeout: float,
    max_bytes: int,
) -> dict:
    netloc_semilla = urlsplit(url_semilla).netloc.lower()
    cola: deque[tuple[str, int]] = deque([(url_semilla, 0)])
    descubiertas: set[str] = {url_semilla}
    vistas: set[str] = set()
    paginas: list[dict] = []
    while cola and len(vistas) < max_paginas:
        url, profundidad = cola.popleft()
        if url in vistas:
            continue
        vistas.add(url)
        ritmo()
        paginas.append(
            procesar_pagina(
                url,
                profundidad,
                timeout=timeout,
                max_bytes=max_bytes,
                max_profundidad=max_profundidad,
                max_paginas=max_paginas,
                netloc_semilla=netloc_semilla,
                descubiertas=descubiertas,
                vistas=vistas,
                cola=cola,
            )
        )
    ritmo()
    return resumir_crawl(paginas, len(cola), max_paginas, max_profundidad)


def ejecutar_crawl(
    url: str,
    *,
    max_paginas: int = 6,
    max_profundidad: int = 2,
    timeout: float = 4.0,
    max_bytes: int = 262144,
    ritmo_ms: int = 120,
) -> dict:
    """Punto de entrada programático; el sitio ya debe estar disponible."""
    global _RITMO_MS
    inicio = normalizar_enlace(url, url)
    if inicio is None:
        raise ValueError("la URL semilla debe ser http:// o https://")
    _RITMO_MS = max(0, ritmo_ms)
    return orquestar_crawl(
        inicio,
        max_paginas=max(1, max_paginas),
        max_profundidad=max(0, max_profundidad),
        timeout=max(0.1, timeout),
        max_bytes=max(1024, max_bytes),
    )


def _consola() -> None:
    for flujo in (sys.stdout, sys.stderr):
        try:
            flujo.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass


def _correr(args: argparse.Namespace, url: str) -> int:
    traza = Path(args.traza).expanduser().resolve()
    traza.parent.mkdir(parents=True, exist_ok=True)
    traza.unlink(missing_ok=True)
    rt.archivo = traza
    try:
        resumen = ejecutar_crawl(
            url,
            max_paginas=args.max_paginas,
            max_profundidad=args.profundidad,
            timeout=args.timeout,
            max_bytes=args.max_bytes,
            ritmo_ms=args.ritmo_ms,
        )
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
    for numero, pagina in enumerate(resumen["paginas"], 1):
        ruta = urlsplit(pagina["url"]).path or "/"
        print(
            f"[{numero:02d}] {ruta:<36} h={pagina['profundidad']}  "
            f"{pagina['estado']}  → {pagina['nuevos']} nuevo(s)"
        )
    print(
        f"\nMagataGraph · crawl terminado: {resumen['correctas']} páginas HTML de "
        f"{resumen['intentadas']} intentadas · {resumen['fallidas']} fallida(s) · "
        f"{resumen['encolados_por_filtro']} encoladas por el filtro · {resumen['pendientes']} pendiente(s)."
    )
    print(f"Traza JSONL: {traza}")
    if not args.sin_grafico:
        resultado = construir(AQUI / "sistema.md", AQUI / "dist" / "index.html", traza)
        print(
            f"MagataGraph HTML: {resultado['salida']} · {resultado['bloques']} bloques, "
            f"{resultado['flujos']} flujos, {resultado['tramos']} tramos."
        )
    return 0 if resumen["fallidas"] == 0 or resumen["correctas"] > 0 else 1


def main(argv: list[str] | None = None) -> int:
    _consola()
    parser = argparse.ArgumentParser(description="Crawler BFS mínimo instrumentado con MagataGraph.")
    parser.add_argument("--url", help="URL http(s) semilla; si se omite, usa el sitio local de demostración")
    parser.add_argument("--max-paginas", type=int, default=6, help="máximo de URLs a procesar (defecto: 6)")
    parser.add_argument("--profundidad", type=int, default=2, help="profundidad máxima de enlaces (defecto: 2)")
    parser.add_argument("--timeout", type=float, default=4.0, help="timeout por petición en segundos")
    parser.add_argument("--max-bytes", type=int, default=262144, help="tope de lectura por respuesta")
    parser.add_argument("--ritmo-ms", type=int, default=120, help="pausa pedagógica por etapa; 0 la desactiva")
    parser.add_argument("--traza", default=str(AQUI / "grabaciones" / "vivo.jsonl"), help="archivo JSONL de salida")
    parser.add_argument("--sin-grafico", action="store_true", help="solo escribe la traza; no reconstruye el HTML")
    args = parser.parse_args(argv)
    if args.max_paginas < 1 or args.profundidad < 0 or args.timeout <= 0 or args.max_bytes < 1024 or args.ritmo_ms < 0:
        parser.error("revisa los límites: max-paginas≥1, profundidad≥0, timeout>0, max-bytes≥1024, ritmo-ms≥0")
    if args.url:
        return _correr(args, args.url)
    with sitio_demo() as url_local:
        print(f"MagataGraph · crawler sobre el sitio local {url_local}")
        return _correr(args, url_local)


if __name__ == "__main__":
    raise SystemExit(main())
