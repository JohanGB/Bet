"""Fase 7: lo publicado es lo que salió de la corrida única."""
from __future__ import annotations

import hashlib
import json

import numpy as np
import pandas as pd
import pytest

from futbol import datos, metricas, prueba_final

BASE = datos.RAIZ / "runs/prueba_final"


@pytest.fixture(scope="module")
def resultado():
    return json.loads((BASE / "resultado.json").read_text("utf-8"))


def test_nada_cambio_desde_la_corrida():
    for archivo, h in json.loads((BASE / "HECHO.json").read_text("utf-8"))["sha256"].items():
        assert hashlib.sha256((datos.RAIZ / archivo).read_bytes()).hexdigest() == h, archivo


def test_el_reporte_y_las_cifras_salen_de_los_pronosticos(resultado):
    assert prueba_final.REPORTE.read_text("utf-8") == prueba_final.reporte(resultado)
    q = pd.read_csv(BASE / "pronosticos.csv.gz")
    q = q[q.ocurrio == 1].groupby("mercado")
    for m, x in resultado["mercados"].items():
        g = q.get_group(m)
        assert len(g) == x["partidos"]
        assert -np.log(g.modelo).mean() == pytest.approx(x["campeon"]["log_loss"], abs=1e-6)
        assert -np.log(g.b0).mean() == pytest.approx(x["b0"]["log_loss"], abs=1e-6)


def test_los_veredictos_siguen_la_regla(resultado):
    p = metricas.holm({m: x["p"] for m, x in resultado["mercados"].items()})
    for m, x in resultado["mercados"].items():
        gana = x["campeon"]["log_loss"] < x["b0"]["log_loss"] and p[m] < 0.05
        assert x["veredicto"] == ("supera las frecuencias" if gana else "no confirmado")


def test_no_se_puede_volver_a_correr():
    with pytest.raises(SystemExit, match="no se repite"):
        prueba_final.main()
