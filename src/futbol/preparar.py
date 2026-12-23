"""Crea una sola vez los archivos de config/ que fijan la partición y las líneas.

Uso: python -m futbol.preparar
Si un archivo ya existe, no lo cambia: lo recalcula y avisa si no coincide.
"""
from __future__ import annotations

import json
import re
import unicodedata

import pandas as pd

from . import datos

LIGAS = {"premier-league": "Inglaterra", "la-liga": "España", "serie-a": "Italia",
         "bundesliga": "Alemania", "ligue-1": "Francia"}
DESARROLLO = [f"{a:02d}{a + 1:02d}" for a in range(6, 24)]
PRUEBA = ["2425", "2526"]
EXCLUIDOS = [
    {"fecha": "2012-09-23", "local": "cagliari", "visitante": "roma",
     "motivo": "no se jugó; 0-3 asignado"},
    {"fecha": "2017-04-16", "local": "bastia", "visitante": "lyon",
     "motivo": "suspendido; 0-3 asignado"},
]


def slug(nombre: str) -> str:
    plano = unicodedata.normalize("NFKD", nombre).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", plano.lower().replace("'", "")).strip("-")


def tabla_equipos() -> pd.DataFrame:
    """Los nombres salen de todas las temporadas; un calendario no es un resultado."""
    vistos: dict[tuple[str, str], list[str]] = {}
    for liga in LIGAS:
        for t in DESARROLLO + PRUEBA:
            for f in datos._filas(datos.ruta(liga, t)):
                for c in ("HomeTeam", "AwayTeam"):
                    vistos.setdefault((liga, f[c]), []).append(t)
    return pd.DataFrame([
        {"liga": liga, "id": slug(n), "nombre_fuente": n, "primera": min(ts), "ultima": max(ts),
         "temporadas": str(len(set(ts)))}
        for (liga, n), ts in sorted(vistos.items())])


def particion() -> dict:
    sha = json.loads((datos.RAIZ / "data/raw/manifiesto.json").read_text(encoding="utf-8"))
    rutas = [datos.ruta(liga, t).relative_to(datos.RAIZ).as_posix()
             for liga in LIGAS for t in DESARROLLO + PRUEBA]
    return {
        "ligas": LIGAS, "desarrollo": DESARROLLO, "solo_entrenan": DESARROLLO[:3], "prueba": PRUEBA,
        "desarrollo_hasta": "2024-06-30", "episodios": ["1920", "2021"], "semilla": 20261223,
        "excluidos": EXCLUIDOS, "sha256": {r: sha[r]["sha256"] for r in rutas},
    }


def linea_central(conteo: pd.Series) -> float:
    """La terminada en ,5 más cercana a la mediana.

    Con mediana entera hay dos a la misma distancia: se toma la que parte los partidos más cerca
    de la mitad.
    """
    m = float(conteo.median())
    if m % 1:
        return m
    return min((m - 0.5, m + 0.5), key=lambda x: abs(float((conteo > x).mean()) - 0.5))


def calcular_lineas() -> dict:
    e = datos.eventos(datos.cargar_desarrollo())
    r = {"goles": {"central": 2.5, "secundarias": [1.5, 3.5]}}
    for mercado in ("corners", "tarjetas"):
        r[mercado] = {}
        for liga in LIGAS:
            c = linea_central(e.loc[e.liga == liga, mercado].dropna().astype(int))
            r[mercado][liga] = {"central": c, "secundarias": [c - 1, c + 1]}
    return r


def _fijar(nombre: str, contenido: str) -> None:
    ruta = datos.CONFIG / nombre
    if not ruta.exists():
        ruta.write_text(contenido, encoding="utf-8", newline="\n")
        print("creado", nombre)
    elif ruta.read_text(encoding="utf-8") != contenido:
        raise SystemExit(f"config/{nombre} no coincide con el recálculo; no se modificó")
    else:
        print("coincide", nombre)


def _json(x: dict) -> str:
    return json.dumps(x, ensure_ascii=False, indent=1) + "\n"


def main() -> None:
    datos.CONFIG.mkdir(exist_ok=True)
    _fijar("equipos.csv", tabla_equipos().to_csv(index=False, lineterminator="\n"))
    _fijar("particion.json", _json(particion()))
    _fijar("lineas.json", _json(calcular_lineas()))


if __name__ == "__main__":
    main()
