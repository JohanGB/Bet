"""Detector de fugas: ¿el pronóstico cambia si se borra o se altera lo que no se sabía en T?

Un pronosticador es una función que recibe la tabla y devuelve probabilidades por partido. Para
una fecha D se le entrega solo lo ocurrido hasta D, con los resultados de D cambiados por otros. Lo
que diga de los partidos de D debe ser idéntico a lo que dijo con la tabla completa: si cambia, usó
el futuro, el mismo día o el propio partido.
"""
from __future__ import annotations

from typing import Callable

import numpy as np
import pandas as pd

from .datos import RESULTADO

Pronosticador = Callable[[pd.DataFrame], pd.DataFrame]


class FugaError(AssertionError):
    """Un pronóstico usó información que no existía en su corte T."""


def solo_hasta(tabla: pd.DataFrame, dia: pd.Timestamp, g: np.random.Generator) -> pd.DataFrame:
    """La tabla cortada en `dia`, con los resultados de ese día reemplazados al azar."""
    t = tabla[tabla.fecha <= dia].copy()
    hoy = t.fecha == dia
    for c in RESULTADO:
        t.loc[hoy, c] = g.integers(0, 9, hoy.sum())
    return t


def revisar(pronosticar: Pronosticador, tabla: pd.DataFrame, fechas, semilla: int) -> int:
    """Lanza `FugaError` en la primera fecha en que el pronóstico cambie. Devuelve los comparados."""
    g = np.random.default_rng(semilla)
    completo = pronosticar(tabla)
    comparados = 0
    for dia in fechas:
        dia = pd.Timestamp(dia)
        ids = tabla.loc[tabla.fecha == dia, "partido"]
        a = completo.reindex(ids)
        b = pronosticar(solo_hasta(tabla, dia, g)).reindex(ids)
        if not a.isna().equals(b.isna()) or not np.allclose(a.fillna(0), b.fillna(0), atol=1e-12, rtol=0):
            raise FugaError(f"el pronóstico del {dia.date()} depende de algo posterior a su corte T")
        comparados += int(a.notna().all(axis=1).sum())
    return comparados
