"""Lectura y validación de un mapa semántico escrito en Markdown."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from pathlib import Path
import re


class ErrorMapa(ValueError):
    """Error de formato o de coherencia del manifiesto."""


@dataclass
class Bloque:
    id: str
    etiqueta: str
    rol: str = "bloque"
    explica: str = ""
    hace: str = ""
    recibe: str = ""
    devuelve: str = ""
    fuente: str = ""
    color: str = "#0f766e"
    x: float | None = None
    y: float | None = None
    extra: dict[str, str] = field(default_factory=dict)

    def como_dict(self) -> dict:
        return asdict(self)


@dataclass
class Flujo:
    id: str
    desde: str
    hasta: str
    tipo: str = "flujo"
    etiqueta: str = "flujo"
    explica: str = ""
    dato: str = ""
    ms: int | None = None
    extra: dict[str, str] = field(default_factory=dict)

    def como_dict(self) -> dict:
        return asdict(self)


@dataclass
class Grafo:
    titulo: str
    resumen: str
    bloques: list[Bloque]
    flujos: list[Flujo]

    def bloque(self, id_: str) -> Bloque | None:
        return next((b for b in self.bloques if b.id == id_), None)

    def flujo_entre(self, desde: str, hasta: str, tipo: str | None = None) -> Flujo | None:
        return next((f for f in self.flujos if f.desde == desde and f.hasta == hasta and (tipo is None or f.tipo == tipo)), None)

    def como_dict(self) -> dict:
        return {
            "titulo": self.titulo,
            "resumen": self.resumen,
            "bloques": [b.como_dict() for b in self.bloques],
            "flujos": [f.como_dict() for f in self.flujos],
        }


_ID = r"[A-Za-z0-9_.-]+"
_RE_FLUJO = re.compile(rf"^\s*({_ID})\s*(?:->|→)\s*({_ID})\s*(?:[·|]\s*(.+?))?\s*$")
_RE_COLOR = re.compile(r"^#[0-9a-fA-F]{6}$")

_CAMPOS_BLOQUE = {
    "rol",
    "etiqueta",
    "explica",
    "hace",
    "recibe",
    "devuelve",
    "fuente",
    "color",
    "pos",
    "x",
    "y",
}


def _error(linea: int, mensaje: str) -> ErrorMapa:
    return ErrorMapa(f"línea {linea}: {mensaje}")


def parsear(texto: str) -> Grafo:
    """Convierte el manifiesto en un grafo. La sintaxis es deliberadamente mínima."""
    titulo: str | None = None
    resumen: list[str] = []
    bloques: list[Bloque] = []
    flujos: list[Flujo] = []
    seccion: str | None = None
    actual: Bloque | Flujo | None = None

    for numero, original in enumerate(texto.replace("\r\n", "\n").splitlines(), 1):
        linea = original.strip()
        if not linea or linea.startswith("<!--"):
            continue

        if linea.startswith("# "):
            valor = linea[2:].strip()
            if titulo is None and seccion is None:
                titulo = valor
            elif valor.casefold() in {"bloques", "flujos"}:
                seccion = valor.casefold()
                actual = None
            else:
                raise _error(numero, f"sección desconocida «{valor}» (usa «# Bloques» y «# Flujos»)")
            continue

        if linea.startswith("## "):
            if seccion == "bloques":
                cabecera = linea[3:].strip()
                partes = re.split(r"\s+[·|]\s+", cabecera, maxsplit=1)
                id_ = partes[0].strip()
                if not re.fullmatch(_ID, id_):
                    raise _error(numero, f"id de bloque no válido «{id_}»")
                etiqueta = partes[1].strip() if len(partes) > 1 else id_
                if not etiqueta:
                    raise _error(numero, "el bloque necesita una etiqueta después de «·»")
                actual = Bloque(id=id_, etiqueta=etiqueta)
                bloques.append(actual)
            elif seccion == "flujos":
                m = _RE_FLUJO.match(linea[3:])
                if not m:
                    raise _error(numero, "flujo mal escrito; usa «## origen -> destino · etiqueta»")
                actual = Flujo(
                    id=f"flujo-{len(flujos) + 1}",
                    desde=m.group(1),
                    hasta=m.group(2),
                    etiqueta=(m.group(3) or "flujo").strip(),
                )
                flujos.append(actual)
            else:
                raise _error(numero, "aparece un bloque «##» antes de «# Bloques» o «# Flujos»")
            continue

        if linea.startswith(">"):
            if seccion is None:
                valor = linea[1:].strip()
                if valor:
                    resumen.append(valor)
            continue

        if linea.startswith("- "):
            if actual is None:
                raise _error(numero, "propiedad fuera de un bloque o flujo")
            cuerpo = linea[2:].strip()
            if ":" not in cuerpo:
                raise _error(numero, "cada propiedad usa «- clave: valor»")
            clave, valor = (x.strip() for x in cuerpo.split(":", 1))
            clave = clave.casefold()
            if isinstance(actual, Bloque):
                if clave == "pos":
                    try:
                        px, py = (float(v.strip()) for v in valor.split(",", 1))
                    except (ValueError, TypeError):
                        raise _error(numero, "«pos» usa dos números: «- pos: 120,240»") from None
                    actual.x, actual.y = px, py
                elif clave in {"x", "y"}:
                    try:
                        setattr(actual, clave, float(valor))
                    except ValueError:
                        raise _error(numero, f"«{clave}» debe ser numérico") from None
                elif clave in _CAMPOS_BLOQUE:
                    setattr(actual, clave, valor)
                else:
                    actual.extra[clave] = valor
            else:
                if clave == "ms":
                    try:
                        actual.ms = int(valor)
                    except ValueError:
                        raise _error(numero, "«ms» debe ser un entero positivo") from None
                elif clave in {"etiqueta", "explica", "dato"}:
                    setattr(actual, clave, valor)
                elif clave == "tipo":
                    actual.tipo = valor.casefold()
                else:
                    actual.extra[clave] = valor
            continue

        raise _error(numero, f"no reconozco la línea «{linea[:60]}»")

    if titulo is None:
        raise ErrorMapa("falta el título: empieza con «# Nombre del sistema»")
    grafo = Grafo(titulo=titulo, resumen=" ".join(resumen), bloques=bloques, flujos=flujos)
    validar(grafo)
    asignar_layout(grafo)
    return grafo


def validar(grafo: Grafo) -> None:
    if not grafo.bloques:
        raise ErrorMapa("el mapa necesita al menos un bloque en «# Bloques»")
    vistos: set[str] = set()
    for bloque in grafo.bloques:
        if bloque.id in vistos:
            raise ErrorMapa(f"bloque duplicado: «{bloque.id}»")
        vistos.add(bloque.id)
        if not _RE_COLOR.fullmatch(bloque.color):
            raise ErrorMapa(f"color no válido en «{bloque.id}»: usa #RRGGBB")
        if (bloque.x is None) != (bloque.y is None):
            raise ErrorMapa(f"«{bloque.id}» necesita x e y, o simplemente «- pos: x,y»")

    conexiones: set[tuple[str, str, str, str]] = set()
    for flujo in grafo.flujos:
        if flujo.desde not in vistos:
            raise ErrorMapa(f"el flujo «{flujo.id}» sale de un bloque inexistente: «{flujo.desde}»")
        if flujo.hasta not in vistos:
            raise ErrorMapa(f"el flujo «{flujo.id}» llega a un bloque inexistente: «{flujo.hasta}»")
        par = (flujo.desde, flujo.hasta, flujo.tipo, flujo.etiqueta.casefold())
        if par in conexiones:
            raise ErrorMapa(f"flujo duplicado: {flujo.desde} -> {flujo.hasta} ({flujo.tipo} · {flujo.etiqueta})")
        conexiones.add(par)
        if flujo.ms is not None and flujo.ms <= 0:
            raise ErrorMapa(f"«ms» debe ser positivo en el flujo «{flujo.id}»")


def asignar_layout(grafo: Grafo) -> None:
    """Coloca automáticamente los bloques sin «pos» en capas izquierda→derecha.

    Si el grafo tiene ciclos, los nodos que no se pueden ordenar se colocan en
    una columna final. Para mapas grandes conviene fijar «- pos: x,y» a mano.
    """
    if all(b.x is not None and b.y is not None for b in grafo.bloques):
        return

    ids = [b.id for b in grafo.bloques]
    salientes = {i: [] for i in ids}
    entrantes = {i: 0 for i in ids}
    for f in grafo.flujos:
        if f.hasta not in salientes[f.desde]:
            salientes[f.desde].append(f.hasta)
            entrantes[f.hasta] += 1

    capa = {i: 0 for i in ids}
    cola = [i for i in ids if entrantes[i] == 0]
    ordenados: list[str] = []
    while cola:
        actual = cola.pop(0)
        ordenados.append(actual)
        for destino in salientes[actual]:
            capa[destino] = max(capa[destino], capa[actual] + 1)
            entrantes[destino] -= 1
            if entrantes[destino] == 0:
                cola.append(destino)

    if len(ordenados) != len(ids):
        max_capa = max(capa.values(), default=0)
        for i in ids:
            if i not in ordenados:
                capa[i] = max_capa + 1

    por_capa: dict[int, list[str]] = {}
    for i in ids:
        por_capa.setdefault(capa[i], []).append(i)

    for c, miembros in sorted(por_capa.items()):
        for fila, id_ in enumerate(miembros):
            bloque = grafo.bloque(id_)
            assert bloque is not None
            if bloque.x is None or bloque.y is None:
                bloque.x = 28 + c * 262
                bloque.y = 56 + fila * 146


def cargar_manifiesto(ruta: str | Path) -> Grafo:
    ruta = Path(ruta)
    if not ruta.exists():
        raise ErrorMapa(f"no existe el manifiesto: {ruta}")
    return parsear(ruta.read_text(encoding="utf-8"))


def dimensiones(grafo: Grafo) -> tuple[int, int]:
    derecha = max((b.x or 0) for b in grafo.bloques) + 170 + 28
    abajo = max((b.y or 0) for b in grafo.bloques) + 96 + 48
    # Los autoenlaces y las aristas paralelas se dibujan fuera del rectángulo.
    if any(f.desde == f.hasta for f in grafo.flujos):
        derecha += 105
        abajo += 70
    return int(max(1100, derecha)), int(max(540, abajo))
