"""Pruebas del laboratorio interactivo de señal y control."""

from __future__ import annotations

import json
from pathlib import Path
import re
import sys
import tempfile
import unittest

RAIZ = Path(__file__).resolve().parents[1]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from laboratorio.senal.construir import construir
from laboratorio.senal.datos import VERSION, construir_datos


class LaboratorioDeSenal(unittest.TestCase):
    def test_tres_mapas_coherentes(self):
        datos = construir_datos()
        self.assertEqual(datos["orden"], ["lazo", "pid", "arranque"])
        esperado = {
            "lazo": (11, 11, 11, 12),
            "pid": (12, 14, 14, 13),
            "arranque": (8, 7, 5, 7),
        }
        for gid, (n_nodos, n_aristas, n_electrones, n_vars) in esperado.items():
            with self.subTest(grafo=gid):
                g = datos["grafos"][gid]
                self.assertEqual(
                    (len(g["nodes"]), len(g["edges"]), g["electrones"], len(g["variables"])),
                    (n_nodos, n_aristas, n_electrones, n_vars),
                )
                nodos = {n["id"]: n for n in g["nodes"]}
                self.assertEqual(len(nodos), len(g["nodes"]))
                self.assertTrue(all(re.fullmatch(r"#[0-9a-f]{6}", n["color"]) for n in g["nodes"]))
                self.assertTrue(all(n["simple"] and n["equation"] and n["technical"] for n in g["nodes"]))
                for n in g["nodes"]:
                    self.assertTrue(n["x"] + n["w"] <= g["width"] and n["y"] + n["h"] <= g["height"])
                    self.assertTrue(set(n["assigns"]) <= {v["id"] for v in g["variables"]})
                    if n.get("open"):
                        self.assertIn(n["open"], datos["grafos"])

                ejecutadas = [e for e in g["edges"] if e["executed"]]
                ids = [e["id"] for e in ejecutadas]
                self.assertEqual(len(ids), len(set(ids)))
                self.assertEqual(len(ids), g["electrones"])
                for e in g["edges"]:
                    self.assertIn(e["from"], nodos)
                    self.assertIn(e["to"], nodos)
                    self.assertGreater(e["duration"], 0)
                    for campo in ("symbol", "value", "kind", "meaning", "equation", "short", "raw"):
                        self.assertIn(campo, e["payload"])
                    self.assertTrue(e["payload"]["symbol"] and e["payload"]["meaning"])

                vars_por_id = {v["id"]: v for v in g["variables"]}
                self.assertEqual(len(vars_por_id), len(g["variables"]))
                for v in g["variables"]:
                    self.assertTrue(v["simple"] and v["equation"] and v["technical"])
                    self.assertTrue(set(v["consumers"]) <= set(nodos))
                seleccion = g["default_select"]
                if seleccion["type"] == "electron":
                    self.assertIn(seleccion["id"], ids)
                else:
                    self.assertIn(seleccion["id"], nodos)

    def test_pid_explica_proporcional_integral_y_derivativo(self):
        g = construir_datos()["grafos"]["pid"]
        nodos = {n["id"]: n for n in g["nodes"]}
        self.assertTrue({"Pk", "Ik", "Dk", "sum", "Kp", "Ki", "Kd", "dt"} <= set(nodos))
        self.assertIn("Kᵢ", nodos["Ik"]["formula"])
        self.assertIn("sat(", nodos["Ik"]["formula"])
        self.assertIn("±35", nodos["Ik"]["formula"])
        self.assertIn("Δt", nodos["Dk"]["formula"])
        self.assertEqual(nodos["sum"]["open"], "lazo")

    def test_arranque_respeta_guardas_y_conserva_ambos_fallos(self):
        g = construir_datos()["grafos"]["arranque"]
        self.assertEqual({v["id"] for v in g["variables"][:4]}, {"v_bat", "theta_init", "beta", "habilitado"})
        self.assertEqual([v["event"] for v in g["variables"][:4]], ["creada"] * 4)
        self.assertEqual(g["variables"][2]["value"], "-0.012 rad/s")
        self.assertEqual({n["id"] for n in g["nodes"] if n["kind"] == "terminal"}, {"inicio", "falla_bat", "falla_tilt"})
        alternativas = [e for e in g["edges"] if not e["executed"]]
        self.assertTrue(alternativas)
        self.assertTrue(all(e.get("alternative") for e in alternativas))
        self.assertTrue(all("id" not in e for e in alternativas))
        self.assertEqual({e["to"] for e in alternativas}, {"falla_bat", "falla_tilt"})

    def test_html_autocontenido_sin_marcadores(self):
        with tempfile.TemporaryDirectory() as tmp:
            salida = construir(Path(tmp) / "lab.html")
            html = salida.read_text(encoding="utf-8")
        self.assertIn("MagataGraph Lab", html)
        self.assertIn(VERSION, html)
        for marcador in ("/*__CSS__*/", "/*__DATA__*/", "/*__JS__*/"):
            self.assertNotIn(marcador, html)
        self.assertNotRegex(html, r'<script[^>]+src=|<link[^>]+stylesheet')
        datos = json.loads(re.search(r'<script id="lab-data" type="application/json">(.*?)</script>', html, re.S).group(1).replace("<\\/", "</"))
        self.assertEqual(datos["orden"], ["lazo", "pid", "arranque"])


if __name__ == "__main__":
    unittest.main()
