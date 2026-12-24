"""Registro de pronósticos: se escriben antes del partido y se califican después.

Un pronóstico solo puede cambiar hasta el día anterior al partido, y solo si llegaron resultados nuevos. Desde ese día la fila queda fija y lo único
que se le agrega es el marcador. El historial de git guarda la fecha de cada versión.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from futbol import datos, metricas

ARCHIVO = datos.RAIZ / "pronosticos" / "registro.csv"
P = {"1x2": ["p_local", "p_empate", "p_visitante"], "goles": ["p_mas_25"], "ambos_marcan": ["p_ambos"]}
FIJAS = ["partido", "liga", "fecha", "hora", "local", "visitante", "hecho", "resultados_hasta",
         *sum(P.values(), []), "goles_esp_local", "goles_esp_visitante",
         *("b0_" + c.removeprefix("p_") for c in sum(P.values(), []))]
COLUMNAS = [*FIJAS, "goles_local", "goles_visitante"]


def leer(archivo: Path = ARCHIVO) -> pd.DataFrame:
    if not archivo.exists():
        return pd.DataFrame(columns=COLUMNAS)
    r = pd.read_csv(archivo, dtype={"hora": str}, keep_default_na=False, na_values=[""])
    return r.assign(hora=r.hora.fillna(""))[COLUMNAS]


def unir(registro: pd.DataFrame, nuevos: pd.DataFrame, hoy: pd.Timestamp) -> pd.DataFrame:
    """Agrega los partidos nuevos. Reemplaza uno ya registrado solo si aún no se juega y hay resultados más recientes."""
    if len(nuevos) and (pd.to_datetime(nuevos.fecha) <= hoy).any():
        raise ValueError("solo se pronostican partidos posteriores a hoy")
    antes = registro.set_index("partido")
    conocia = nuevos.partido.map(antes.resultados_hasta)
    abierto = pd.to_datetime(nuevos.partido.map(antes.fecha)) > hoy
    entran = nuevos[conocia.isna() | (abierto & (nuevos.resultados_hasta > conocia.fillna("")))]
    r = pd.concat([x for x in (registro[~registro.partido.isin(entran.partido)], entran) if len(x)], ignore_index=True)
    return r.reindex(columns=COLUMNAS).sort_values(["fecha", "liga", "partido"], ignore_index=True)


def calificar(registro: pd.DataFrame, actual: pd.DataFrame) -> pd.DataFrame:
    """Copia el marcador de los partidos ya jugados. Si se aplazó, el pronóstico sigue siendo el que era."""
    r, m = registro.copy(), actual[actual.goles_l.notna()].set_index("partido")
    for c, o in (("goles_local", "goles_l"), ("goles_visitante", "goles_v")):
        r[c] = r.partido.map(m[o].astype(float)).astype("Int16")
    return r


def tablas(r: pd.DataFrame) -> dict[str, tuple[np.ndarray, np.ndarray, np.ndarray]]:
    """mercado -> (modelo, B0, columna que ocurrió), solo con lo jugado."""
    j = r[r.goles_local.notna()]
    l, v = j.goles_local.to_numpy(int), j.goles_visitante.to_numpy(int)
    y = {"1x2": np.select([l > v, l == v], [0, 1], 2), "goles": (l + v > 2.5).astype(int),
         "ambos_marcan": ((l > 0) & (v > 0)).astype(int)}
    s = {}
    for m, c in P.items():
        p, b = j[c].to_numpy(float), j[["b0_" + x.removeprefix("p_") for x in c]].to_numpy(float)
        if m != "1x2":
            p, b = np.column_stack([1 - p, p]), np.column_stack([1 - b, b])
        s[m] = p / p.sum(1, keepdims=True), b / b.sum(1, keepdims=True), y[m]
    return s


def balance(r: pd.DataFrame) -> dict:
    s = {}
    for m, (p, b, y) in tablas(r).items():
        s[m] = {"partidos": len(y)}
        if len(y):
            s[m] |= {"log_loss": float(metricas.log_loss(p, y).mean()), "log_loss_b0": float(metricas.log_loss(b, y).mean()),
                     "acierta_el_favorito": float((p.argmax(1) == y).mean()),
                     "acertaria_en_promedio": float(p.max(1).mean())}
    return s
