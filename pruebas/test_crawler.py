"""Pruebas del prototipo de crawler: política de URLs, crawl real y grafo MagataGraph."""

from __future__ import annotations

from collections import Counter
import importlib.util
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from magatagraph.constructor import construir, leer_grabacion

RAIZ = Path(__file__).resolve().parent.parent
CRAWLER = RAIZ / "ejemplos" / "crawler"


def _cargar_app():
    spec = importlib.util.spec_from_file_location("crawler_app_prueba", CRAWLER / "app.py")
    modulo = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    sys.modules[spec.name] = modulo
    try:
        spec.loader.exec_module(modulo)
    finally:
        sys.modules.pop(spec.name, None)
    return modulo


class PoliticaDeEnlaces(unittest.TestCase):
    def test_normaliza_y_descarta_esquemas_que_no_son_web(self):
        app = _cargar_app()
        normalizar = app.normalizar_enlace
        self.assertEqual(
            normalizar("http://127.0.0.1:8080/noticias", "./noticias/red-micelial"),
            "http://127.0.0.1:8080/noticias/red-micelial",
        )
        self.assertEqual(
            normalizar("http://127.0.0.1:8080/productos", "/productos/guia-de-cultivo/"),
            "http://127.0.0.1:8080/productos/guia-de-cultivo",
        )
        self.assertEqual(
            normalizar("http://127.0.0.1:8080/noticias", "/noticias/red-micelial/#detalle"),
            "http://127.0.0.1:8080/noticias/red-micelial",
        )
        self.assertEqual(
            normalizar("http://127.0.0.1:8080/", "https://example.org/noticias"),
            "https://example.org/noticias",
        )
        self.assertTrue(
            normalizar("http://127.0.0.1:8080/", "/recursos/calendario.pdf").endswith(".pdf")
        )
        for href in ("", "#contenido", "mailto:hola@example.org", "javascript:alert(1)", "data:text/plain,x"):
            self.assertIsNone(normalizar("http://127.0.0.1:8080/", href), href)


class CrawlerDeExtremoAExtremo(unittest.TestCase):
    def test_crawl_local_traza_real_y_grafo_magatagraph(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            traza = tmp / "crawl.jsonl"
            proceso = subprocess.run(
                [
                    sys.executable, str(CRAWLER / "app.py"), "--ritmo-ms", "0",
                    "--traza", str(traza), "--sin-grafico",
                ],
                cwd=RAIZ, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30,
            )
            self.assertEqual(proceso.returncode, 0, proceso.stdout + proceso.stderr)
            self.assertIn("6 páginas HTML de 6 intentadas", proceso.stdout)
            self.assertIn("5 encoladas por el filtro", proceso.stdout)
            for ruta in ("/noticias/red-micelial", "/productos/guia-de-cultivo"):
                self.assertIn(ruta, proceso.stdout)

            spans = leer_grabacion(traza)
            self.assertEqual(len(spans), 31)
            self.assertTrue(all(span["ok"] for span in spans))
            conteo = Counter(span["bloque"] for span in spans)
            self.assertEqual(
                conteo,
                {
                    "crawler.orquestar": 1, "pagina.procesar": 6, "red.fetch": 6,
                    "html.analizar": 6, "enlaces.filtrar": 6, "cola.encolar": 5,
                    "crawler.resumir": 1,
                },
            )
            por_id = {span["id"]: span for span in spans}
            relaciones = Counter(
                (
                    span["bloque"],
                    por_id[span["padre"]]["bloque"] if span["padre"] is not None else None,
                )
                for span in spans
            )
            self.assertEqual(
                relaciones,
                {
                    ("crawler.orquestar", None): 1,
                    ("pagina.procesar", "crawler.orquestar"): 6,
                    ("crawler.resumir", "crawler.orquestar"): 1,
                    ("red.fetch", "pagina.procesar"): 6,
                    ("html.analizar", "pagina.procesar"): 6,
                    ("enlaces.filtrar", "html.analizar"): 6,
                    ("cola.encolar", "enlaces.filtrar"): 5,
                },
            )

            salida = tmp / "crawler.html"
            construido = construir(CRAWLER / "sistema.md", salida, traza)
            self.assertEqual((construido["bloques"], construido["flujos"], construido["tramos"]), (7, 6, 31))
            html = salida.read_text(encoding="utf-8")
            self.assertIn("MagataGraph", html)
            self.assertIn("Crawler bajo control", html)
            self.assertIn("Hacer fetch HTTP", html)
            self.assertNotIn("%%DATOS%%", html)


if __name__ == "__main__":
    unittest.main()
