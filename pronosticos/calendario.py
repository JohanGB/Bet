"""Calendario y marcadores de la temporada en curso, desde openfootball (dominio público).

Esa fuente solo trae goles. Tiros, córners y tarjetas quedan vacíos.
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

import pandas as pd

from futbol import datos

CARPETA = Path(__file__).resolve().parent
CRUDO = CARPETA / "datos"         # cambia cada semana: por eso no va en data/raw, que es inmutable
TEMPORADA = "2627"
CLAVES = {"premier-league": "en.1", "la-liga": "es.1", "serie-a": "it.1", "bundesliga": "de.1", "ligue-1": "fr.1"}


def equipos() -> dict[tuple[str, str], tuple[str, str]]:
    """(liga, nombre en openfootball) -> (id de config/equipos.csv, nombre para mostrar)"""
    with (CARPETA / "equipos.csv").open(encoding="utf-8", newline="") as f:
        return {(x["liga"], x["openfootball"]): (x["id"], x["nombre"]) for x in csv.DictReader(f)}


def ruta(liga: str, temporada: str = TEMPORADA) -> Path:
    return CRUDO / f"{CLAVES[liga]}-20{temporada[:2]}-{temporada[2:]}.json"


def leer(liga: str, contenido: dict, temporada: str = TEMPORADA) -> pd.DataFrame:
    """Una fila por partido, jugado o no, con las columnas de la tabla de `futbol.datos`."""
    eq, filas = equipos(), []
    for m in contenido["matches"]:
        try:
            (l, nl), (v, nv) = eq[liga, m["team1"]], eq[liga, m["team2"]]
        except KeyError as e:
            raise datos.CandadoError(f"equipo sin identidad en {liga} {temporada}: {e}") from None
        marcador = m.get("score")            # {"ft": [2, 1], ...}, [2, 1] o nada
        marcador = marcador.get("ft") if isinstance(marcador, dict) else marcador
        gl, gv = marcador or (pd.NA, pd.NA)
        dia = pd.Timestamp(m["date"])
        filas.append({"partido": f"{liga}/{temporada}/{l}/{v}", "liga": liga, "temporada": temporada, "fecha": dia,
                      "corte_t": pd.Timestamp(datos.corte_t(dia.date())), "local": l, "visitante": v,
                      "episodio": False, **dict.fromkeys(datos.RESULTADO, pd.NA), "goles_l": gl, "goles_v": gv,
                      "hora": m.get("time") or "", "nombre_l": nl, "nombre_v": nv})
    t = pd.DataFrame(filas).astype({c: "Int16" for c in datos.RESULTADO})
    if t.partido.duplicated().any():
        raise datos.CandadoError(f"partidos repetidos en {liga} {temporada}")
    return t


def temporada_actual(carpeta: Path | None = None) -> pd.DataFrame:
    partes = []
    for liga, clave in CLAVES.items():
        archivo = (carpeta / f"20{TEMPORADA[:2]}-{TEMPORADA[2:]}" / f"{clave}.json") if carpeta else ruta(liga)
        partes.append(leer(liga, json.loads(archivo.read_text(encoding="utf-8"))))
    return pd.concat(partes, ignore_index=True).sort_values(["fecha", "liga", "partido"], ignore_index=True)
