"""¿Cuánto se pierde al pronosticar enero con resultados de septiembre?

    PYTHONPATH=src python -m analisis.retraso          # más de una hora

En cada temporada de 2016-17 a 2025-26 se borra lo ocurrido entre el 21 de septiembre y el 24 de diciembre,
se dejan solo los goles de la temporada en curso (así llega la fuente actual) y se pronostica el siguiente
partido de cada equipo. Se compara con el pronóstico normal de esos mismos partidos y con B0.
Descriptivo: no elige ni cambia ningún modelo.
"""
from __future__ import annotations

import json
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from futbol import datos, escalera, metricas, modelos as base, sello
from pronosticos import modelos

TEMPORADAS = [f"{a:02d}{a + 1:02d}" for a in range(16, 26)]
MERCADOS = ("1x2", "goles")
SALIDA = datos.RAIZ / "runs" / "pronosticos" / "retraso.json"


def con_retraso(t: pd.DataFrame, temporada: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    """(tabla recortada, partidos por pronosticar)"""
    a = 2000 + int(temporada[:2])
    actual = t[t.temporada == temporada].copy()
    otras = [c for c in datos.RESULTADO if not c.startswith("goles")]
    actual[otras] = pd.NA
    vacio = actual.assign(goles_l=pd.NA, goles_v=pd.NA).astype({"goles_l": "Int16", "goles_v": "Int16"})
    futuros = modelos.proximos(vacio, pd.Timestamp(a, 12, 24), 25)
    vistos = actual[actual.fecha <= pd.Timestamp(a, 9, 20)]
    return (pd.concat([t[t.temporada < temporada], vistos, futuros], ignore_index=True)
            .sort_values(["fecha", "liga", "partido"], ignore_index=True), futuros)


def _correr(temporada: str | None) -> dict[str, pd.DataFrame]:
    t = sello.abrir()
    if temporada is None:
        return modelos.pronosticar(t, mercados=MERCADOS)
    tabla, futuros = con_retraso(t, temporada)
    return {m: p.loc[futuros.partido] for m, p in modelos.pronosticar(tabla, mercados=MERCADOS).items()}


def main() -> None:
    t = sello.abrir()
    with ProcessPoolExecutor(2) as ex:
        normal, *viejos = ex.map(_correr, [None, *reversed(TEMPORADAS)])
    r = {}
    for m in MERCADOS:
        viejo = pd.concat([v[m] for v in viejos])
        usar = t.set_index("partido").loc[viejo.index].reset_index()
        y = escalera.observado(usar, m).to_numpy(int)
        b0 = (base.b0_1x2(t) if m == "1x2" else base.b0_binario(t, m)).loc[viejo.index]
        fila = {"partidos": len(y)}
        for nombre, p in (("b0", b0), ("al_dia", normal[m].loc[viejo.index]), ("con_retraso", viejo)):
            fila[nombre] = {"log_loss": float(metricas.log_loss(p, y).mean()),
                            "acierta_el_favorito": float((p.to_numpy().argmax(1) == y).mean())}
        x = pd.Series(metricas.log_loss(viejo, y), viejo.index)
        for rival, p in (("b0", b0), ("al_dia", normal[m].loc[viejo.index])):
            fila[f"p_contra_{rival}"] = metricas.diebold_mariano(
                x, pd.Series(metricas.log_loss(p, y), viejo.index), usar.set_index("partido").fecha).p
        r[m] = fila
    SALIDA.parent.mkdir(parents=True, exist_ok=True)
    SALIDA.write_text(json.dumps(r, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(r, indent=1))


if __name__ == "__main__":
    main()
