"""Sitio local mínimo para que el crawler tenga páginas reales que visitar.

No usa internet: levanta un servidor HTTP en 127.0.0.1 y un puerto libre.
Las páginas incluyen enlaces repetidos, relativos, externos, de ancla y a un
PDF para que la etapa de filtrado tenga algo que decidir.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from urllib.parse import urlsplit


_NAV = """
<nav>
  <a href="/">Inicio</a>
  <a href="/noticias">Noticias</a>
  <a href="/productos">Productos</a>
  <a href="/contacto">Contacto</a>
</nav>
"""

PAGINAS: dict[str, tuple[str, str]] = {
    "/": (
        "Semillas del Sur",
        """
        <p>Un vivero de barrio que comparte cómo cultiva y aprende.</p>
        <p><a href="/noticias">Ver todas las noticias</a></p>
        <p><a href="/productos">Explorar el catálogo</a></p>
        <p><a href="/contacto">Escríbenos</a></p>
        <aside>
          <a href="https://example.org/">Revista amiga</a>
          <a href="mailto:hola@semillas.local">Correo</a>
          <a href="#contenido">Saltar al contenido</a>
          <a href="/recursos/calendario.pdf">Calendario en PDF</a>
        </aside>
        """,
    ),
    "/noticias": (
        "Noticias · Semillas del Sur",
        """
        <p>Lo último del vivero y de la red que lo rodea.</p>
        <article>
          <h2><a href="./noticias/red-micelial">La red micelial del huerto</a></h2>
          <p><a href="/noticias/red-micelial/#detalle">Leer el detalle</a></p>
        </article>
        <p><a href="/productos">Productos del mes</a></p>
        """,
    ),
    "/productos": (
        "Productos · Semillas del Sur",
        """
        <p>Semillas locales, tierra viva y guías para cultivar.</p>
        <p><a href="/productos/guia-de-cultivo">Guía de cultivo</a></p>
        <p><a href="/productos/guia-de-cultivo/">Guía de cultivo (enlace repetido)</a></p>
        <p><a href="/contacto">Haz un pedido</a></p>
        <p><a href="/noticias">Volver a noticias</a></p>
        """,
    ),
    "/contacto": (
        "Contacto · Semillas del Sur",
        """
        <p>Visítanos de martes a sábado en el mercado del barrio.</p>
        <p><a href="/">Volver al inicio</a></p>
        <p><a href="/noticias#equipo">Conoce al equipo</a></p>
        <p><a href="/productos">Ver productos</a></p>
        <p><a href="mailto:hola@semillas.local">Escríbenos un correo</a></p>
        """,
    ),
    "/noticias/red-micelial": (
        "La red micelial del huerto",
        """
        <p>Bajo la tierra, los hongos conectan raíces y comparten recursos.</p>
        <p><a href="https://example.org/redes-subterraneas">Artículo externo</a></p>
        <p><a href="/productos">Productos relacionados</a></p>
        <p><a href="/noticias/red-micelial/parte-2">Parte 2 (demasiado profunda)</a></p>
        """,
    ),
    "/productos/guia-de-cultivo": (
        "Guía de cultivo · Semillas del Sur",
        """
        <p>Luz, sustrato vivo y riego cuidadoso: lo esencial para empezar.</p>
        <p><a href="/productos/guia-de-cultivo/descargar">Descargar la guía (demasiado profunda)</a></p>
        <p><a href="/noticias">Noticias recomendadas</a></p>
        <p><a href="/contacto">Preguntas al equipo</a></p>
        """,
    ),
}


class _Manejador(BaseHTTPRequestHandler):
    def log_message(self, formato: str, *args: object) -> None:
        return

    def do_GET(self) -> None:  # noqa: N802 — API de BaseHTTPRequestHandler
        ruta = urlsplit(self.path).path or "/"
        ruta = ruta.rstrip("/") or "/"
        pagina = PAGINAS.get(ruta)
        if pagina is None:
            cuerpo = "<h1>404 · Esta página no existe</h1>".encode("utf-8")
            self.send_response(404)
        else:
            titulo, contenido = pagina
            cuerpo = (
                "<!doctype html><html lang=\"es\"><head><meta charset=\"utf-8\">"
                f"<title>{titulo}</title></head><body><header><h1>{titulo}</h1>"
                f"{_NAV}</header><main id=\"contenido\">{contenido}</main>"
                "<footer><p>MagataGraph · sitio local de demostración</p></footer>"
                "</body></html>"
            ).encode("utf-8")
            self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(cuerpo)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(cuerpo)


@contextmanager
def sitio_demo() -> Iterator[str]:
    """Arranca el sitio solo durante el bloque `with` y devuelve su URL raíz."""
    servidor = ThreadingHTTPServer(("127.0.0.1", 0), _Manejador)
    servidor.daemon_threads = True
    hilo = Thread(target=servidor.serve_forever, kwargs={"poll_interval": 0.02}, daemon=True)
    hilo.start()
    try:
        yield f"http://127.0.0.1:{servidor.server_address[1]}/"
    finally:
        servidor.shutdown()
        servidor.server_close()
        hilo.join(timeout=2)
