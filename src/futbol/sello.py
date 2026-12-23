"""Candado del prerregistro (sección 6 del protocolo).

    python -m futbol.sello preparar     escribe config/sello.json con los hashes de hoy
    python -m futbol.sello verificar    comprueba que nada cambió y que existe la etiqueta

`preparar` no abre las temporadas de prueba: solo calcula huellas de archivos. Mientras no exista la
etiqueta de git `prerregistro-final` sobre un commit que contenga este mismo sello, `abrir` falla.
"""
from __future__ import annotations

import hashlib
import importlib.metadata
import json
import platform
import subprocess
import sys

import pandas as pd

from . import datos
from .datos import CandadoError

ETIQUETA = "prerregistro-final"
BIBLIOTECAS = ("numpy", "pandas", "scipy", "lightgbm")


def ruta():
    return datos.CONFIG / "sello.json"


def _sha(p) -> str:
    # Los textos se comparan sin importar si Windows cambió los saltos de línea
    crudo = p.read_bytes()
    return hashlib.sha256(crudo if "raw" in p.parts else crudo.replace(b"\r\n", b"\n")).hexdigest()


def calcular() -> dict:
    r = datos.RAIZ
    codigo = sorted((r / "src" / "futbol").glob("*.py"))
    fijos = [datos.CONFIG / f for f in ("particion.json", "lineas.json", "equipos.csv", "campeones.json")]
    p = datos.particion()
    crudos = [datos.ruta(liga, t) for liga in p["ligas"] for t in p["desarrollo"] + p["prueba"]]
    archivos = [*codigo, *fijos, r / "docs" / "prerregistro.md", *crudos]
    return {"etiqueta": ETIQUETA,
            "python": ".".join(platform.python_version_tuple()[:2]),
            "bibliotecas": {b: importlib.metadata.version(b) for b in BIBLIOTECAS},
            "sha256": {a.relative_to(r).as_posix(): _sha(a) for a in archivos}}


def preparar() -> None:
    if _etiqueta_existe():
        raise CandadoError(f"ya existe la etiqueta {ETIQUETA}: el sello no se rehace")
    ruta().write_text(json.dumps(calcular(), ensure_ascii=False, indent=1) + "\n", encoding="utf-8",
                      newline="\n")


def _git(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(datos.RAIZ), *args], capture_output=True, text=True,
                          encoding="utf-8")


def _etiqueta_existe() -> bool:
    return _git("rev-parse", "-q", "--verify", f"refs/tags/{ETIQUETA}").returncode == 0


def verificar() -> None:
    """Lanza CandadoError con la primera diferencia."""
    if not _etiqueta_existe():
        raise CandadoError(f"falta la etiqueta {ETIQUETA}: el prerregistro no está aprobado")
    en_etiqueta = _git("show", f"{ETIQUETA}:config/sello.json")
    if en_etiqueta.returncode or not ruta().exists():
        raise CandadoError("la etiqueta no contiene config/sello.json")
    sellado = json.loads(en_etiqueta.stdout)
    if json.loads(ruta().read_text(encoding="utf-8")) != sellado:
        raise CandadoError("config/sello.json no es el que quedó en la etiqueta")
    hoy = calcular()
    for k in ("python", "bibliotecas"):
        if hoy[k] != sellado[k]:
            raise CandadoError(f"cambió el entorno ({k}): {sellado[k]} -> {hoy[k]}")
    for a in sorted(set(hoy["sha256"]) | set(sellado["sha256"])):
        if hoy["sha256"].get(a) != sellado["sha256"].get(a):
            raise CandadoError(f"cambió {a}")


def abrir() -> pd.DataFrame:
    """Desarrollo y prueba juntos. Es la única función que lee los resultados reservados."""
    verificar()
    p = datos.particion()
    partes = [datos.cargar_desarrollo()]
    for liga in p["ligas"]:
        for t in p["prueba"]:
            datos._verificar(datos.ruta(liga, t))
            partes.append(datos._tabla(liga, t, datos._filas(datos.ruta(liga, t))))
    return pd.concat(partes, ignore_index=True).sort_values(["fecha", "liga", "partido"], ignore_index=True)


if __name__ == "__main__":
    orden = sys.argv[1:] or [""]
    if orden == ["preparar"]:
        preparar()
    elif orden == ["verificar"]:
        verificar()
        print("todo coincide")
    else:
        raise SystemExit(__doc__)
