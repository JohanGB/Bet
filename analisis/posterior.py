"""Análisis posterior (no confirmatorio) a la prueba final. No cambia ningún veredicto.

Uso: PYTHONPATH=src python analisis/posterior.py
Necesita la etiqueta prerregistro-final: lee los datos con el mismo candado de la prueba.
"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd

from futbol import datos, escalera, metricas, sello

ASIGNADO = "bundesliga/2425/union-berlin/bochum"


def main() -> None:
    t = sello.abrir()
    usar = t[t.temporada.isin(datos.particion()["prueba"])]
    q = pd.read_csv(datos.RAIZ / "runs/prueba_final/pronosticos.csv.gz")
    r = {}
    for m in escalera.MERCADOS:
        y = escalera.observado(usar, m)
        hay = y.notna().to_numpy()
        fecha, yy = usar[hay].set_index("partido").fecha, y[hay].to_numpy(int)
        x = q[(q.mercado == m) & (q.ocurrio == 1)].set_index("partido").loc[fecha.index]
        modelo, b0 = -np.log(x.modelo), -np.log(x.b0)
        reciente = pd.Series(metricas.log_loss(escalera.reciente(t, m).loc[fecha.index], yy), fecha.index)
        sin = modelo.index != ASIGNADO
        r[m] = {"b0": b0.mean(), "reciente": reciente.mean(), "modelo": modelo.mean(),
                "mejora_vs_reciente_pct": 100 * (1 - modelo.mean() / reciente.mean()),
                "p_vs_reciente": metricas.diebold_mariano(modelo, reciente, fecha).p,
                "p_sin_el_partido_asignado": metricas.diebold_mariano(modelo[sin], b0[sin], fecha[sin]).p}
    (datos.RAIZ / "runs/analisis_posterior.json").write_text(
        json.dumps(r, ensure_ascii=False, indent=1, default=float) + "\n", encoding="utf-8", newline="\n")
    print(pd.DataFrame(r).T.round(5).to_string())
    for liga in ("serie-a", "la-liga", "premier-league"):
        e = datos.eventos(t[t.liga == liga]).join(t[t.liga == liga][["temporada"]])
        g = e.groupby("temporada")[["corners", "tarjetas"]].mean().astype(float).round(1)
        print(liga, "córners", g.corners.iloc[[0, 6, 12, 17, 18, 19]].tolist(), "tarjetas", g.tarjetas.iloc[[0, 6, 12, 17, 18, 19]].tolist())


if __name__ == "__main__":
    main()
