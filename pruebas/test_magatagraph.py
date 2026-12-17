"""Pruebas sin dependencias externas: ejecutar `python -m unittest discover -s pruebas -v`."""

from __future__ import annotations

import asyncio
from collections import Counter
import http.client
import json
from pathlib import Path
import sys
import tempfile
import threading
import unittest

RAIZ = Path(__file__).resolve().parents[1]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from magatagraph.constructor import construir, crear_proyecto, leer_grabacion
from magatagraph.modelo import (
    ALTO_NODO, ANCHO_NODO, ErrorMapa, cargar_manifiesto, dimensiones, parsear,
)
from magatagraph.runtime import MagataGraph
from magatagraph.servidor import crear_servidor


def _eventos(ruta: Path) -> list[dict]:
    return [json.loads(linea) for linea in ruta.read_text(encoding="utf-8").splitlines() if linea.strip()]


class ManifiestoYGrabacion(unittest.TestCase):
    def test_demo_es_coherente(self):
        grafo = cargar_manifiesto(RAIZ / "sistema.md")
        self.assertEqual((len(grafo.bloques), len(grafo.flujos)), (7, 8))
        spans = leer_grabacion(RAIZ / "grabaciones" / "demo.jsonl")
        self.assertEqual(len(spans), 21)
        ids = {b.id for b in grafo.bloques}
        por_span = {s["id"]: s for s in spans}
        for span in spans:
            self.assertIn(span["bloque"], ids)
            self.assertGreater(span["duracion"], 0)
            if span["padre"] is not None:
                self.assertIn(span["padre"], por_span)
                padre = por_span[span["padre"]]
                self.assertLessEqual(padre["inicio"], span["inicio"])
                self.assertGreaterEqual(padre["fin"], span["fin"])
        # Un rechazo de negocio es un camino válido (ok=True), no una excepción.
        self.assertTrue(all(s["ok"] for s in spans))
        self.assertGreater(max(s["fin"] for s in spans) - min(s["inicio"] for s in spans), 3500)

    def test_referencia_rota(self):
        with tempfile.TemporaryDirectory() as tmp:
            ruta = Path(tmp) / "roto.md"
            ruta.write_text(
                "# Demo\n\n# Bloques\n\n## a · A\n- rol: ENTRADA\n- explica: A.\n\n"
                "# Flujos\n\n## a -> fantasma · x\n- explica: roto.\n",
                encoding="utf-8",
            )
            with self.assertRaises(ErrorMapa):
                cargar_manifiesto(ruta)


class Runtime(unittest.TestCase):
    def test_anidamiento_y_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            ruta = Path(tmp) / "vivo.jsonl"
            rt = MagataGraph(ruta)

            @rt.bloque("b.interior")
            def interior():
                raise ValueError("fallo de prueba")

            @rt.bloque("a.exterior")
            def exterior():
                return interior()

            with self.assertRaisesRegex(ValueError, "fallo de prueba"):
                exterior()
            eventos = _eventos(ruta)
            inicios = [e for e in eventos if e["tipo"] == "inicio"]
            fines = {e["id"]: e for e in eventos if e["tipo"] == "fin"}
            self.assertEqual(len(inicios), 2)
            self.assertIsNone(inicios[0]["padre"])
            self.assertEqual(inicios[1]["padre"], inicios[0]["id"])
            self.assertEqual(inicios[1]["nombre"], "interior")
            self.assertFalse(fines[inicios[1]["id"]]["ok"])
            self.assertIn("ValueError: fallo de prueba", fines[inicios[1]["id"]]["error"])
            # La excepción atraviesa también al padre: ambos cierran con ok=False.
            self.assertFalse(fines[inicios[0]["id"]]["ok"])
            spans = leer_grabacion(ruta)
            self.assertEqual(len(spans), 2)
            self.assertEqual({s["bloque"] for s in spans}, {"a.exterior", "b.interior"})

    def test_async_anidado_y_contexto_limpio(self):
        with tempfile.TemporaryDirectory() as tmp:
            ruta = Path(tmp) / "async.jsonl"
            rt = MagataGraph(ruta)

            @rt.bloque("hijo.async")
            async def hijo():
                await asyncio.sleep(0.01)
                return 7

            @rt.bloque("padre.async")
            async def padre():
                return await hijo()

            self.assertEqual(asyncio.run(padre()), 7)
            eventos = _eventos(ruta)
            inicios = {e["bloque"]: e for e in eventos if e["tipo"] == "inicio"}
            self.assertIsNone(inicios["padre.async"]["padre"])
            self.assertEqual(inicios["hijo.async"]["padre"], inicios["padre.async"]["id"])
            self.assertEqual(len([e for e in eventos if e["tipo"] == "fin"]), 2)
            self.assertEqual(len(leer_grabacion(ruta)), 2)
            # Tras un error, el siguiente span vuelve a ser raíz (no quedó un padre colgando).
            @rt.bloque("falla.async")
            async def falla():
                raise RuntimeError("x")

            with self.assertRaises(RuntimeError):
                asyncio.run(falla())
            self.assertEqual(len(_eventos(ruta)), 6)

    def test_hilos_heredan_padre_y_conservan_resultados(self):
        with tempfile.TemporaryDirectory() as tmp:
            ruta = Path(tmp) / "hilos.jsonl"
            rt = MagataGraph(ruta)

            @rt.bloque("tarea.obrero")
            def obrero(i):
                return i * i

            @rt.bloque("tarea.lanzar")
            def lanzar():
                hilos = [rt.en_hilo(obrero, i) for i in range(3)]
                for hilo in hilos:
                    hilo.join(timeout=2)
                    self.assertFalse(hilo.is_alive())
                return [hilo.name for hilo in hilos]

            nombres = lanzar()
            spans = leer_grabacion(ruta)
            riesgos = [s for s in spans if s["bloque"] == "tarea.obrero"]
            lanzador = next(s for s in spans if s["bloque"] == "tarea.lanzar")
            self.assertEqual(len(spans), 4)
            self.assertEqual(len(riesgos), 3)
            self.assertEqual(len({s["id"] for s in riesgos}), 3)
            self.assertEqual(len({s["hilo"] for s in riesgos}), 3)
            self.assertTrue(all(s["padre"] == lanzador["id"] for s in riesgos))
            self.assertTrue(all(n in nombres for n in {s["hilo"] for s in riesgos}))

    def test_generadores_devuelven_cierre_y_contexto_limpio(self):
        with tempfile.TemporaryDirectory() as tmp:
            ruta = Path(tmp) / "generadores.jsonl"
            rt = MagataGraph(ruta)

            @rt.bloque("g.productor")
            def productor():
                yield 1
                yield 2
                return "fin-sync"

            @rt.bloque("g.independiente")
            def independiente():
                return "ok"

            @rt.bloque("g.async")
            async def productor_async():
                yield "a"
                return

            gen = productor()
            self.assertEqual(next(gen), 1)
            # Mientras el generador está suspendido, otro bloque es raíz.
            self.assertEqual(independiente(), "ok")
            self.assertEqual(next(gen), 2)
            with self.assertRaises(StopIteration) as fin:
                next(gen)
            self.assertEqual(fin.exception.value, "fin-sync")

            async def consumir():
                ag = productor_async()
                self.assertEqual(await ag.__anext__(), "a")
                with self.assertRaises(StopAsyncIteration):
                    await ag.__anext__()

            asyncio.run(consumir())
            eventos = _eventos(ruta)
            self.assertEqual([e["tipo"] for e in eventos].count("inicio"), 3)
            self.assertEqual([e["tipo"] for e in eventos].count("fin"), 3)
            self.assertTrue(all(e.get("ok", True) for e in eventos if e["tipo"] == "fin"))
            raices = [e for e in eventos if e["tipo"] == "inicio" and e["padre"] is None]
            self.assertEqual([e["bloque"] for e in raices], ["g.productor", "g.independiente", "g.async"])


class FlujosDeControl(unittest.TestCase):
    def test_aristas_multiples_tipadas_y_autoenlace(self):
        with tempfile.TemporaryDirectory() as tmp:
            ruta = Path(tmp) / "controles.md"
            ruta.write_text(
                "# Demo\n\n# Bloques\n\n## a · A\n- explica: A.\n\n## b · B\n- explica: B.\n\n"
                "# Flujos\n\n## a -> b · sí\n- tipo: rama\n- explica: S.\n\n"
                "## a -> b · no\n- tipo: rama\n- explica: N.\n\n"
                "## b -> a · vuelve\n- tipo: retorno\n- explica: R.\n\n"
                "## a -> a · otra vez\n- tipo: recursion\n- explica: C.\n",
                encoding="utf-8",
            )
            grafo = cargar_manifiesto(ruta)
            self.assertEqual(len(grafo.flujos), 4)
            self.assertEqual(Counter(f.tipo for f in grafo.flujos), {"rama": 2, "retorno": 1, "recursion": 1})
            self.assertIsNotNone(grafo.flujo_entre("b", "a", "retorno"))
            self.assertIsNone(grafo.flujo_entre("a", "b", "retorno"))
            ancho = max((b.x or 0) for b in grafo.bloques) + 170 + 28 + 105
            alto = max((b.y or 0) for b in grafo.bloques) + 96 + 48 + 70
            self.assertEqual(dimensiones(grafo), (max(1100, int(ancho)), max(540, int(alto))))
            # La misma pareja y tipo puede repetirse si la etiqueta es distinta,
            # pero un duplicado exacto sigue siendo un error de modelo.
            with self.assertRaises(ErrorMapa):
                ruta.write_text(ruta.read_text(encoding="utf-8") + "\n## b -> a · VUELVE\n- tipo: retorno\n- explica: Duplicado.\n", encoding="utf-8")
                cargar_manifiesto(ruta)

    def test_demo_control_refleja_errores_concurrencia_y_retornos(self):
        base = RAIZ / "ejemplos" / "control"
        grafo = cargar_manifiesto(base / "sistema.md")
        self.assertEqual((len(grafo.bloques), len(grafo.flujos)), (14, 18))
        self.assertEqual(
            Counter(f.tipo for f in grafo.flujos),
            {"retorno": 8, "paralelo": 3, "rama": 2, "llamada": 2, "bucle": 1, "recursion": 1, "error": 1},
        )
        spans = leer_grabacion(base / "grabaciones" / "vivo.jsonl")
        self.assertEqual(len(spans), 22)
        por_bloque = Counter(s["bloque"] for s in spans)
        self.assertEqual(por_bloque["rama.decidir"], 2)
        self.assertEqual(por_bloque["ciclo.cuerpo"], 3)
        self.assertEqual(por_bloque["rec.factorial"], 4)
        self.assertEqual(por_bloque["hilo.trabajar"], 3)
        self.assertEqual([s["ok"] for s in spans if s["bloque"] == "error.riesgo"], [False])
        por_id = {s["id"]: s for s in spans}
        padres = lambda bloque: Counter(por_id[s["padre"]]["bloque"] if s["padre"] else None for s in spans if s["bloque"] == bloque)
        self.assertEqual(padres("rama.aprobar"), {"rama.decidir": 1})
        self.assertEqual(padres("rama.rechazar"), {"rama.decidir": 1})
        self.assertEqual(padres("ciclo.cuerpo"), {"ciclo.iterar": 3})
        self.assertEqual(padres("rec.factorial"), {"rec.factorial": 3, None: 1})
        self.assertEqual(padres("error.riesgo"), {"error.llamar": 1})
        self.assertEqual(padres("error.respaldo"), {"error.llamar": 1})
        self.assertEqual(padres("async.tarea_a"), {"async.lanzar": 1})
        self.assertEqual(padres("async.tarea_b"), {"async.lanzar": 1})
        self.assertEqual(padres("hilo.trabajar"), {"hilo.lanzar": 3})
        a = next(s for s in spans if s["bloque"] == "async.tarea_a")
        b = next(s for s in spans if s["bloque"] == "async.tarea_b")
        self.assertLess(max(a["inicio"], b["inicio"]), min(a["fin"], b["fin"]))
        self.assertLess(a["inicio"], b["inicio"])
        self.assertGreater(a["fin"], b["fin"])


class ConstruccionYAndamiaje(unittest.TestCase):
    def test_html_unico(self):
        with tempfile.TemporaryDirectory() as tmp:
            salida = Path(tmp) / "mapa.html"
            resumen = construir(RAIZ / "sistema.md", salida, RAIZ / "grabaciones" / "demo.jsonl")
            self.assertEqual((resumen["bloques"], resumen["flujos"], resumen["tramos"]), (7, 8, 21))
            html = salida.read_text(encoding="utf-8")
            self.assertGreater(len(html), 20000)
            self.assertNotIn("%%DATOS%%", html)
            self.assertNotIn("<script src=", html.lower())
            self.assertNotIn("<link rel=\"stylesheet\"", html.lower())
            self.assertIn("Pedido bajo control", html)
            self.assertIn("MagataGraph", html)
            self.assertIn('"version":"0.6.0"', html)

    def test_crear_proyecto_copia_lo_necesario(self):
        with tempfile.TemporaryDirectory() as tmp:
            destino = crear_proyecto(Path(tmp) / "nuevo")
            for nombre in ("magatagraph.py", "sistema.md", "app.py", "LEEME.md", ".gitignore"):
                self.assertTrue((destino / nombre).is_file(), nombre)
            self.assertFalse((destino / "magatagraph" / "plantillas").exists())
            self.assertEqual(cargar_manifiesto(destino / "sistema.md").bloques[0].id, "entrada.recibir")
            with self.assertRaises(FileExistsError):
                crear_proyecto(destino)


class ServidorSSE(unittest.TestCase):
    def test_html_estado_y_eventos_en_vivo(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            entrada = tmp / "sistema.md"
            entrada.write_text((RAIZ / "magatagraph" / "plantillas" / "sistema-inicial.md").read_text(encoding="utf-8"), encoding="utf-8")
            vivo = tmp / "vivo.jsonl"
            servidor = crear_servidor(entrada=entrada, puerto=0, demo=tmp / "demo.jsonl", vivo=vivo, salida=tmp / "index.html")
            puerto = servidor.server_address[1]
            hilo = threading.Thread(target=servidor.serve_forever, kwargs={"poll_interval": 0.03}, daemon=True)
            hilo.start()
            conn = http.client.HTTPConnection("127.0.0.1", puerto, timeout=4)
            try:
                conn.request("GET", "/")
                resp = conn.getresponse()
                self.assertEqual(resp.status, 200)
                self.assertIn("Mi sistema", resp.read().decode("utf-8"))

                conn.request("GET", "/api/estado")
                resp = conn.getresponse()
                self.assertEqual(resp.status, 200)
                self.assertTrue(json.loads(resp.read())["ok"])

                conn.request("GET", "/api/eventos")
                flujo = conn.getresponse()
                self.assertEqual(flujo.status, 200)
                self.assertTrue(flujo.getheader("Content-Type").startswith("text/event-stream"))
                self.assertEqual(flujo.fp.readline(), b": conectado\n")
                self.assertEqual(flujo.fp.readline(), b"\n")

                rt = MagataGraph(vivo)

                @rt.bloque("nucleo.procesar")
                def procesar():
                    return "ok"

                @rt.bloque("entrada.recibir")
                def recibir():
                    with rt.paso("salida.entregar"):
                        pass
                    return procesar()

                recibir()
                recibidos = []
                while len(recibidos) < 6:
                    linea = flujo.fp.readline()
                    self.assertTrue(linea, "el flujo SSE terminó antes de entregar los eventos")
                    if linea.startswith(b"data: "):
                        recibidos.append(json.loads(linea[6:].decode("utf-8")))
                self.assertEqual([e["tipo"] for e in recibidos], ["inicio", "inicio", "fin", "inicio", "fin", "fin"])
                self.assertEqual(recibidos[1]["padre"], recibidos[0]["id"])
                self.assertEqual(recibidos[3]["padre"], recibidos[0]["id"])
                self.assertEqual({e["bloque"] for e in recibidos}, {"entrada.recibir", "nucleo.procesar", "salida.entregar"})
            finally:
                conn.close()
                servidor.magatagraph_parar.set()
                servidor.shutdown()
                servidor.server_close()
                hilo.join(timeout=2)
                self.assertFalse(hilo.is_alive())


class LayoutAutomatico(unittest.TestCase):
    @staticmethod
    def _mapa(bloques: list[str], enlaces: list[str]) -> str:
        return ("# Prueba de acomodo\n\n# Bloques\n\n"
                + "\n\n".join(f"## {b} · {b}" for b in bloques)
                + "\n\n# Flujos\n\n" + "\n\n".join(f"## {e} · dato" for e in enlaces) + "\n")

    def _sin_contacto(self, grafo):
        bloques = grafo.bloques
        for i, a in enumerate(bloques):
            for b in bloques[i + 1:]:
                # Mismos márgenes que usa la repulsión: aire real entre tarjetas de 170×96.
                separados = (abs(a.x - b.x) >= ANCHO_NODO + 56
                             or abs(a.y - b.y) >= ALTO_NODO + 48)
                self.assertTrue(separados, f"{a.id} toca o se superpone a {b.id}: "
                                f"({a.x},{a.y}) vs ({b.x},{b.y})")

    def test_ramas_ciclos_y_fanout_sin_coordenadas(self):
        bloques = [*(f"f{i}" for i in range(32)), "a", "b", "c", "d", "suelto1", "suelto2"]
        enlaces = ["a -> b", "b -> c", "c -> a", "a -> c", "d -> a", "d -> b", "c -> c"]
        enlaces += [f"d -> f{i}" for i in range(32)]
        enlaces += [f"f{i} -> a" for i in range(0, 32, 3)]
        grafo = parsear(self._mapa(bloques, enlaces))
        self.assertTrue(all(b.x is not None and b.y is not None for b in grafo.bloques))
        self.assertTrue(all(b.x >= 44 and b.y >= 56 for b in grafo.bloques))
        self._sin_contacto(grafo)
        # La capa más ancha se reparte en vertical, nunca apilada sobre el mismo punto.
        hijos = sorted((grafo.bloque(f"f{i}") for i in range(32)), key=lambda b: b.y)
        self.assertEqual(len({(b.x, b.y) for b in hijos}), 32)
        self.assertTrue(all(y2.y - y1.y >= ALTO_NODO + 48 for y1, y2 in zip(hijos, hijos[1:])))
        self.assertEqual(grafo.como_dict(), parsear(self._mapa(bloques, enlaces)).como_dict())

    def test_agregar_nodos_no_invade_tarjetas_fijas(self):
        def editar(texto: str) -> str:
            texto = texto.replace("## fija1 · fija1", "## fija1 · fija1\n- pos: 44,56")
            return texto.replace("## fija2 · fija2", "## fija2 · fija2\n- pos: 326,56")

        texto = editar(self._mapa(["a", "b", "fija1", "fija2"], ["a -> b"]))
        grafo = parsear(texto)
        self.assertEqual((grafo.bloque("fija1").x, grafo.bloque("fija1").y), (44, 56))
        self.assertEqual((grafo.bloque("fija2").x, grafo.bloque("fija2").y), (326, 56))
        self.assertNotEqual((grafo.bloque("a").x, grafo.bloque("a").y), (44, 56))
        self._sin_contacto(grafo)
        # Añadir y conectar un bloque recalcula el mapa completo sin exigir pos.
        nuevo = parsear(editar(self._mapa(["a", "b", "fija1", "fija2", "nuevo"], ["a -> b", "b -> nuevo"])))
        self._sin_contacto(nuevo)
        self.assertIsNotNone(nuevo.bloque("nuevo").x)
        ancho, alto = dimensiones(nuevo)
        self.assertTrue(all(b.x + ANCHO_NODO <= ancho and b.y + ALTO_NODO <= alto for b in nuevo.bloques))


if __name__ == "__main__":
    unittest.main(verbosity=2)
