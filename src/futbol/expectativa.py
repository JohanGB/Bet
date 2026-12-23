"""Qué esperar de una prueba de dos temporadas, mirando solo desarrollo.

Uso: python -m futbol.expectativa
Repite el veredicto de la prueba final en cada par de temporadas seguidas de desarrollo. Es optimista: los
campeones se eligieron con esas mismas temporadas, y los pares comparten una temporada entre sí.
"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd

from . import datos, desarrollo, escalera, metricas, modelos


def calcular() -> dict:
    t = datos.cargar_desarrollo()
    u = t[desarrollo.evaluables(t)]
    cand = escalera.candidatos()
    r = json.loads((datos.RAIZ / "runs/desarrollo/escalera.json").read_text(encoding="utf-8"))
    temporadas = sorted(set(u.temporada))
    pares = list(zip(temporadas, temporadas[1:]))
    p, mejora = {}, {}
    for m, x in r.items():
        if x["campeon"] == "b0":
            continue
        y = escalera.observado(u, m)
        q = y.notna().to_numpy()
        fecha, yy = u[q].set_index("partido").fecha, y[q].to_numpy(int)
        base = modelos.b0_1x2(t) if m == "1x2" else modelos.b0_binario(t, m)
        campeon = dict(cand[m][x["campeon"]])[x["peldanos"][x["campeon"]]["config"]]
        lb, lm = (pd.Series(metricas.log_loss(z.loc[fecha.index], yy), fecha.index) for z in (base, campeon))
        p[m], mejora[m] = [], []
        for par in pares:
            w = u[q].temporada.isin(par).to_numpy()
            dm = metricas.diebold_mariano(lm[w], lb[w], fecha[w])
            p[m].append(dm.p if dm.diferencia < 0 else 1.0)
            mejora[m].append(100 * (1 - lm[w].mean() / lb[w].mean()))
    ajustados = [metricas.holm({m: p[m][i] for m in p}) for i in range(len(pares))]
    return {m: {"pares": len(pares), "confirmados": sum(a[m] < 0.05 for a in ajustados),
                "mejora_min": min(mejora[m]), "mejora_mediana": float(np.median(mejora[m])),
                "mejora_max": max(mejora[m])} for m in p}


if __name__ == "__main__":
    (datos.RAIZ / "runs/desarrollo/expectativa.json").write_text(
        json.dumps(calcular(), ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
