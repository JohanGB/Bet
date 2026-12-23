"""Fase 4: los modelos de conteo recuperan parámetros conocidos y no tienen fugas."""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
from scipy.optimize import minimize
from scipy.stats import nbinom, poisson

from futbol import conteos as c
from futbol import datos, fugas
from futbol.conteos import ConfigConteo


@pytest.fixture(scope="module")
def simulado():
    """20 equipos con ataque y defensa conocidos, 40 temporadas todos contra todos."""
    g = np.random.default_rng(11)
    n = 20
    ataque, defensa = g.normal(0, 0.25, n), g.normal(0, 0.2, n)
    ataque -= ataque.mean(); defensa -= defensa.mean()
    l, v = (x.ravel() for x in np.meshgrid(np.arange(n), np.arange(n), indexing="ij"))
    q = l != v
    l, v = np.tile(l[q], 40), np.tile(v[q], 40)
    ml = np.exp(0.1 + 0.25 + ataque[l] - defensa[v])
    mv = np.exp(0.1 + ataque[v] - defensa[l])
    return g, n, ataque, defensa, l, v, ml, mv


def test_recupera_ataque_defensa_y_localia(simulado):
    g, n, ataque, defensa, l, v, ml, mv = simulado
    b = c.ajustar_esperanzas(l, v, g.poisson(ml), g.poisson(mv), np.ones(len(l)), n, sigma=5.0)
    assert b[1] == pytest.approx(0.25, abs=0.03)
    a, d = b[2:2 + n], b[2 + n:]
    assert np.abs(a - a.mean() - ataque).max() < 0.08
    assert np.abs(d - d.mean() - defensa).max() < 0.08
    assert b[0] + a.mean() - d.mean() == pytest.approx(0.1, abs=0.03)


def test_coincide_con_un_optimizador_general(simulado):
    g, *_ = simulado
    l, v = g.integers(0, 5, 60), g.integers(0, 5, 60)
    v = np.where(l == v, (v + 1) % 5, v)
    gl, gv, w = g.poisson(1.5, 60), g.poisson(1.1, 60), g.uniform(0.2, 1, 60)
    centro = g.normal(0, 0.1, 10)

    def f(b):
        el, ev = b[0] + b[1] + b[2 + l] - b[7 + v], b[0] + b[2 + v] - b[7 + l]
        return -(w * (gl * el - np.exp(el) + gv * ev - np.exp(ev))).sum() + ((b[2:] - centro) ** 2).sum() / 0.18

    r = minimize(f, np.zeros(12), method="BFGS", options={"gtol": 1e-8})
    b = c.ajustar_esperanzas(l, v, gl, gv, w, 5, sigma=0.3, centro=centro)
    assert b == pytest.approx(r.x, abs=1e-4)


def muestrear(m, g):
    plano = m.reshape(len(m), -1).cumsum(axis=1)
    k = (g.random(len(m))[:, None] > plano).sum(axis=1)
    return np.divmod(k, m.shape[2])


@pytest.mark.parametrize("rho", [-0.12, 0.0, 0.08])
def test_recupera_la_correccion_de_dixon_coles(simulado, rho):
    g, *_, ml, mv = simulado
    ml, mv = np.tile(ml, 4), np.tile(mv, 4)
    gl, gv = muestrear(c.matriz_marcadores(ml, mv, rho), g)
    assert c.ajustar_rho(ml, mv, gl, gv, np.ones(len(ml))) == pytest.approx(rho, abs=0.02)


@pytest.mark.parametrize("alfa", [0.02, 0.1])
def test_recupera_la_sobredispersion(simulado, alfa):
    g, *_ = simulado
    m = g.uniform(3, 12, 60_000)
    y = g.negative_binomial(1 / alfa, 1 / (1 + alfa * m))
    assert c.ajustar_dispersion(y, m, np.ones(len(m))) == pytest.approx(alfa, rel=0.12)


def test_sin_sobredispersion_queda_poisson(simulado):
    g, *_ = simulado
    m = g.uniform(3, 12, 20_000)
    menos_variable = g.binomial(40, m / 40)
    assert c.ajustar_dispersion(menos_variable, m, np.ones(len(m))) == 0.0
    assert c.ajustar_dispersion(g.poisson(m), m, np.ones(len(m))) < 0.004


def test_mercados_de_goles_a_mano():
    m = c.matriz_marcadores(np.array([1.4]), np.array([1.1]))
    r = c.mercados_de_goles(m)
    assert m.sum() == pytest.approx(1)
    assert r["goles"][0, 1] == pytest.approx(poisson.sf(2, 2.5), abs=1e-9)
    assert r["ambos_marcan"][0, 1] == pytest.approx((1 - np.exp(-1.4)) * (1 - np.exp(-1.1)), abs=1e-9)
    empate = sum(poisson.pmf(k, 1.4) * poisson.pmf(k, 1.1) for k in range(30))
    assert r["1x2"][0, 1] == pytest.approx(empate, abs=1e-9)
    for p in r.values():
        assert np.allclose(p.sum(axis=1), 1)


def test_dixon_coles_solo_mueve_los_marcadores_bajos():
    a, b = (c.matriz_marcadores(np.array([1.4]), np.array([1.1]), x)[0] for x in (None, -0.1))
    assert b.sum() == pytest.approx(1)
    assert b[0, 0] > a[0, 0] and b[1, 1] > a[1, 1] and b[1, 0] < a[1, 0] and b[0, 1] < a[0, 1]
    assert np.allclose(a[2:, 2:], b[2:, 2:]) and np.allclose(a[2:, :2], b[2:, :2])


def test_prob_encima():
    p = c.prob_encima([10.0, 10.0], [0.0, 0.05], [9.5, 10.5])
    assert p[0, 1] == pytest.approx(poisson.sf(9, 10))
    assert p[1, 1] == pytest.approx(nbinom.sf(10, 20, 20 / 30))
    assert np.allclose(p.sum(axis=1), 1)


# ----------------------------------------------------------------- con datos reales
@pytest.fixture(scope="module")
def tabla():
    t = datos.cargar_desarrollo(("bundesliga",))
    return t[t.temporada <= "1011"].reset_index(drop=True)


@pytest.mark.parametrize("columnas,extra", [("goles", "rho"), ("corners", "alfa"), ("amarillas", "alfa")])
def test_no_hay_fugas(tabla, columnas, extra):
    f = tabla[tabla.temporada >= "0809"].fecha
    fechas = [f.iloc[250], tabla[tabla.temporada == "0910"].fecha.min(), f.iloc[20], tabla.fecha.max(),
              tabla[tabla.temporada == "1011"].fecha.unique()[3]]
    config = ConfigConteo(365, 0.2)
    n = fugas.revisar(lambda t: c.esperanzas(t, f"{columnas}_l", f"{columnas}_v", config, extra),
                      tabla, fechas, semilla=2)
    assert n > 15


def test_un_dato_vacio_no_entrena_ni_detiene(tabla):
    t = tabla.copy()
    t.loc[t.index[100:200], "corners_l"] = pd.NA
    r = c.esperanzas(t, "corners_l", "corners_v", ConfigConteo(None, 0.1), "alfa")
    assert r[(t.temporada >= "0809").to_numpy()].notna().all().all()
    assert r[(t.temporada < "0809").to_numpy()].isna().all().all()


def test_un_ascendido_entra_como_el_ascendido_tipico(tabla):
    """En su primer partido, dos debutantes contra el mismo rival tendrían la misma esperanza."""
    r = c.esperanzas(tabla, "goles_l", "goles_v", ConfigConteo(None, 0.2), "rho")
    t = tabla.set_index("partido").join(r)
    debut = t[(t.temporada == "0910")].sort_values("fecha")
    primera = debut[debut.fecha < debut.fecha.min() + pd.Timedelta(days=3)]
    nuevos = set(debut.local) - set(tabla[tabla.temporada == "0809"].local)
    assert {"freiburg", "mainz", "nurnberg"} == nuevos
    juega = primera[primera.local.isin(nuevos) | primera.visitante.isin(nuevos)]
    assert len(juega) == 3 and juega[["l", "v"]].notna().all().all()
