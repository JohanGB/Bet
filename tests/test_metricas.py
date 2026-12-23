"""Las métricas coinciden con casos calculados a mano (fase 2)."""
from __future__ import annotations

import math

import numpy as np
import pandas as pd
import pytest
from scipy import stats

from futbol import metricas as m

P = np.array([[0.5, 0.3, 0.2], [0.2, 0.3, 0.5]])


def test_log_loss_brier_y_rps_a_mano():
    y = [0, 1]
    assert m.log_loss(P, y) == pytest.approx([-math.log(0.5), -math.log(0.3)])
    assert m.brier(P, y) == pytest.approx([0.25 + 0.09 + 0.04, 0.04 + 0.49 + 0.25])
    # Acumuladas menos lo ocurrido: (-0,5; -0,2) y (0,2; -0,5)
    assert m.rps(P, y) == pytest.approx([(0.25 + 0.04) / 2, (0.04 + 0.25) / 2])


def test_rps_castiga_mas_el_error_lejano():
    y = [0, 0]  # ganó el local
    cerca, lejos = m.rps([[0.0, 1.0, 0.0], [0.0, 0.0, 1.0]], y)
    assert (cerca, lejos) == (0.5, 1.0)
    assert m.brier([[0.0, 1.0, 0.0], [0.0, 0.0, 1.0]], y).tolist() == [2, 2]


def test_probabilidad_cero_no_se_disimula():
    assert m.log_loss([[1.0, 0.0]], [1])[0] == math.inf


@pytest.mark.parametrize("p", [[[0.5, 0.4]], [[1.2, -0.2]], [[np.nan, 1.0]]])
def test_rechaza_lo_que_no_es_una_probabilidad(p):
    with pytest.raises(ValueError):
        m.log_loss(p, [0])


def series(d, fechas):
    i = pd.Index([f"p{k}" for k in range(len(d))])
    return pd.Series(d, i, dtype=float), pd.Series(0.0, i), pd.Series(fechas, i)


def test_diebold_mariano_a_mano():
    # Dos partidos el día 1 cuentan como un solo dato: -0,2
    d, cero, f = series([-0.1, -0.3, 0.1, -0.4, -0.1], [1, 1, 2, 3, 4])
    r = m.diebold_mariano(d, cero, f)
    x = np.array([-0.2, 0.1, -0.4, -0.1])
    e = x - x.mean()
    rezagos = int(4 * (4 / 100) ** (2 / 9))
    assert rezagos == 1
    v = e @ e / 4 + 2 * 0.5 * (e[1:] @ e[:-1]) / 4
    t = x.mean() / math.sqrt(v / 4) * math.sqrt(3 / 4)
    assert (r.fechas, r.diferencia) == (4, pytest.approx(-0.16))
    assert r.estadistico == pytest.approx(t)
    assert r.p == pytest.approx(stats.t.cdf(t, 3))


def test_diebold_mariano_es_unilateral_y_no_inventa_diferencias():
    g = np.random.default_rng(1)
    d, cero, f = series(g.normal(-0.05, 0.3, 2000), np.repeat(np.arange(500), 4))
    assert m.diebold_mariano(d, cero, f).p < 0.001
    assert m.diebold_mariano(-d, cero, f).p > 0.999
    assert m.diebold_mariano(cero, cero, f).p == 1.0


def test_diebold_mariano_rechaza_en_la_proporcion_nominal():
    """Sin diferencia real y con días correlacionados, el 5 % debe rechazar cerca del 5 %."""
    g = np.random.default_rng(7)
    rechazos = 0
    for _ in range(1000):
        dia = np.convolve(g.normal(size=404), [1, 0.4], "valid")[:400]
        d, cero, f = series(np.repeat(dia, 3) + g.normal(size=1200), np.repeat(np.arange(400), 3))
        rechazos += m.diebold_mariano(d, cero, f).p < 0.05
    assert 0.03 < rechazos / 1000 < 0.08


def test_solo_se_compara_sobre_los_mismos_partidos():
    d, cero, f = series([1, 2, 3], [1, 2, 3])
    with pytest.raises(ValueError):
        m.diebold_mariano(d, cero.iloc[:2], f)


def test_holm_a_mano():
    assert m.holm({"a": 0.01, "b": 0.04, "c": 0.03}) == pytest.approx({"a": 0.03, "b": 0.06, "c": 0.06})
    assert m.holm({"a": 0.9, "b": 0.8}) == {"a": 1.0, "b": 1.0}


def test_la_pendiente_recupera_la_deformacion():
    g = np.random.default_rng(3)
    real = g.uniform(0.1, 0.9, 60_000)
    y = g.random(60_000) < real
    logit = np.log(real / (1 - real))
    a, b = m.pendiente_calibracion(real, y)
    assert abs(a) < 0.05 and abs(b - 1) < 0.05
    exagerado = 1 / (1 + np.exp(-2 * logit))
    assert m.pendiente_calibracion(exagerado, y)[1] == pytest.approx(0.5, abs=0.03)


def test_fiabilidad_cuenta_y_marca_los_tramos_cortos():
    p = np.r_[np.full(100, 0.25), np.full(40, 0.95), [1.0]]
    y = np.r_[np.ones(30), np.zeros(70), np.ones(41)]
    t = m.fiabilidad(p, y, np.arange(141) // 3, semilla=1)
    assert t.casos.tolist() == [100, 41]
    assert t.observado.tolist() == [0.3, 1.0]
    assert t.con_veredicto.tolist() == [True, False]
    assert t.bajo[0] < 0.3 < t.alto[0]
