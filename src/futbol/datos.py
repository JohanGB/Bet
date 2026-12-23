"""Tabla única de partidos y candado de partición (fase 1).

`cargar_desarrollo` es la única puerta a los datos hasta la prueba final. No abre los archivos de
las temporadas de prueba y, además, corta por fecha. De esas temporadas solo se puede pedir
`contar_prueba`, que devuelve filas y vacíos.
"""
from __future__ import annotations

import csv
import hashlib
import json
from datetime import date, datetime, timedelta
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parents[2]
CRUDO = RAIZ / "data" / "raw" / "football-datasets"
CONFIG = RAIZ / "config"

COLUMNAS = {  # nombre en la fuente -> nombre en la tabla
    "FTHG": "goles_l", "FTAG": "goles_v", "HS": "tiros_l", "AS": "tiros_v",
    "HST": "tiros_arco_l", "AST": "tiros_arco_v", "HC": "corners_l", "AC": "corners_v",
    "HY": "amarillas_l", "AY": "amarillas_v", "HR": "rojas_l", "AR": "rojas_v",
}
RESULTADO = tuple(COLUMNAS.values())  # todo esto se conoce solo después del partido
MERCADOS = ("1x2", "goles", "ambos_marcan", "corners", "tarjetas")


class CandadoError(RuntimeError):
    """Los datos no son los que se fijaron, o se pidió algo reservado."""


@lru_cache(maxsize=None)
def particion() -> dict:
    return json.loads((CONFIG / "particion.json").read_text(encoding="utf-8"))


def ruta(liga: str, temporada: str) -> Path:
    return CRUDO / liga / f"season-{temporada}.csv"


def _verificar(archivo: Path) -> None:
    clave = archivo.relative_to(RAIZ).as_posix()
    esperado = particion()["sha256"].get(clave)
    if esperado is None or hashlib.sha256(archivo.read_bytes()).hexdigest() != esperado:
        raise CandadoError(f"{clave} no coincide con el SHA-256 fijado en config/particion.json")


def _filas(archivo: Path) -> list[dict]:
    with archivo.open(encoding="utf-8-sig", newline="") as f:
        return [x for x in csv.DictReader(f) if (x.get("Date") or "").strip()]


def _fecha(texto: str) -> date:
    return datetime.strptime(texto.strip(), "%Y-%m-%d").date()


@lru_cache(maxsize=None)
def equipos() -> pd.DataFrame:
    """Un renglón por equipo y liga. El id no cambia aunque cambie el nombre en la fuente."""
    return pd.read_csv(CONFIG / "equipos.csv", dtype=str)


def corte_t(fecha: date) -> datetime:
    """23:59, hora local, del día anterior al partido."""
    return datetime(fecha.year, fecha.month, fecha.day) - timedelta(minutes=1)


def _tabla(liga: str, temporada: str, filas: list[dict]) -> pd.DataFrame:
    p = particion()
    eq = equipos()
    ids = dict(eq[eq.liga == liga][["nombre_fuente", "id"]].itertuples(index=False))
    excluidos = {(x["fecha"], x["local"], x["visitante"]) for x in p["excluidos"]}
    registros = []
    for f in filas:
        dia = _fecha(f["Date"])
        try:
            local, visitante = ids[f["HomeTeam"]], ids[f["AwayTeam"]]
        except KeyError as e:
            raise CandadoError(f"equipo sin identidad en {liga} {temporada}: {e}") from None
        if (dia.isoformat(), local, visitante) in excluidos:
            continue
        registros.append({
            "partido": f"{liga}/{temporada}/{local}/{visitante}", "liga": liga,
            "temporada": temporada, "fecha": pd.Timestamp(dia), "corte_t": pd.Timestamp(corte_t(dia)),
            "local": local, "visitante": visitante, "episodio": temporada in p["episodios"],
            **{b: int(v) if (v := (f.get(a) or "").strip()) else pd.NA for a, b in COLUMNAS.items()},
        })
    t = pd.DataFrame(registros)
    return t.astype({c: "Int16" for c in RESULTADO})


def cargar_desarrollo(ligas: tuple[str, ...] | None = None) -> pd.DataFrame:
    """Partidos de desarrollo, en orden de fecha. Nunca devuelve uno de prueba."""
    p = particion()
    partes = []
    for liga in ligas or tuple(p["ligas"]):
        for temporada in p["desarrollo"]:
            archivo = ruta(liga, temporada)
            _verificar(archivo)
            partes.append(_tabla(liga, temporada, _filas(archivo)))
    t = pd.concat(partes, ignore_index=True)
    t = t[t.fecha <= pd.Timestamp(p["desarrollo_hasta"])]  # segundo cierre, por fecha
    return t.sort_values(["fecha", "liga", "partido"], ignore_index=True)


def contar_prueba() -> pd.DataFrame:
    """Filas y vacíos de las temporadas de prueba. No devuelve ni un resultado."""
    p = particion()
    r = []
    for liga in p["ligas"]:
        for temporada in p["prueba"]:
            archivo = ruta(liga, temporada)
            _verificar(archivo)
            filas = _filas(archivo)
            r.append({"liga": liga, "temporada": temporada, "partidos": len(filas),
                      **{b: sum(not (f.get(a) or "").strip() for f in filas)
                         for a, b in COLUMNAS.items()}})
    return pd.DataFrame(r)


def cargar_prueba() -> pd.DataFrame:
    raise CandadoError("las temporadas de prueba siguen cerradas hasta el prerregistro (fase 6)")


def antes_de(tabla: pd.DataFrame, fecha: pd.Timestamp | date) -> pd.DataFrame:
    """Lo que se conocía en el corte T de un partido de esa fecha: los días anteriores."""
    return tabla[tabla.fecha < pd.Timestamp(fecha)]


def eventos(t: pd.DataFrame) -> pd.DataFrame:
    """Lo que hay que pronosticar en cada mercado. NA si falta el dato."""
    goles = t.goles_l + t.goles_v
    r = pd.DataFrame({"partido": t.partido, "liga": t.liga})
    r["1x2"] = np.select([t.goles_l > t.goles_v, t.goles_l == t.goles_v], ["L", "E"], "V")
    r["goles"] = goles
    r["ambos_marcan"] = (t.goles_l > 0) & (t.goles_v > 0)
    r["corners"] = t.corners_l + t.corners_v
    r["tarjetas"] = t.amarillas_l + t.amarillas_v + t.rojas_l + t.rojas_v
    return r


def lineas() -> dict:
    return json.loads((CONFIG / "lineas.json").read_text(encoding="utf-8"))
