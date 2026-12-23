"""Fase 5: insumos rezagados, calibración y ausencia de fugas."""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from futbol import datos, fugas, gbm, modelos
from test_modelos import jugar


def previo_simple(t):
    """Un peldaño anterior barato para las pruebas: B0 desde la tercera temporada."""
    p = modelos.b0_binario(t, "goles")
    p[(t.temporada < sorted(set(t.temporada))[2]).to_numpy()] = np.nan
    return p


def modelo(t, desde_anterior=False, dañar=None):
    y = modelos.ocurrio(t, "goles")
    p = previo_simple(t)
    x = gbm.insumos(t, y.to_frame("goles"), p[["si"]].add_prefix("previo_"))
    if dañar:
        x = dañar(t, x)
    return gbm.pronosticar(t, x, y, p, 4, desde_anterior, semilla=3, arboles=(15,))[15]


@pytest.fixture(scope="module")
def tabla():
    t = datos.cargar_desarrollo(("bundesliga", "ligue-1"))
    return t[t.temporada <= "1011"].reset_index(drop=True)


@pytest.mark.parametrize("desde_anterior", [False, True])
def test_no_hay_fugas(tabla, desde_anterior):
    f = tabla[tabla.temporada == "1011"].fecha
    n = fugas.revisar(lambda t: modelo(t, desde_anterior), tabla, [f.iloc[150], tabla.fecha.max()], semilla=5)
    assert n > 10


def test_atrapa_un_promedio_movil_sin_rezagar(tabla):
    def dañar(t, x):
        return x.assign(goles_f_5_l=t.goles_l.astype(float).to_numpy())
    with pytest.raises(fugas.FugaError):
        fugas.revisar(lambda t: modelo(t, dañar=dañar), tabla, [tabla.fecha.max()], semilla=5)


def test_insumos_a_mano():
    t = jugar([("0607", "2006-08-01", "a", "b", 3, 0), ("0607", "2006-08-05", "c", "a", 1, 1),
               ("0607", "2006-08-20", "a", "c", 0, 2), ("0708", "2007-08-01", "a", "d", 0, 0)])
    x = gbm.insumos(t, pd.DataFrame({"m": [1.0, 0.0, 1.0, 0.0]}), pd.DataFrame(index=t.partido))
    assert np.isnan(x.goles_f_5_l.iloc[0])
    assert x.goles_f_5_v.iloc[1] == 3 and x.goles_c_5_v.iloc[1] == 0          # a, tras ganar 3-0
    assert x.goles_f_5_l.iloc[2] == 2 and x.puntos_5_l.iloc[2] == 2           # (3+1)/2 en ambos
    assert x.descanso_l.iloc[2] == 15 and x.descanso_l.iloc[3] == 30          # con tope de 30 días
    assert x.jugados_l.iloc[2] == 2 and x.jugados_l.iloc[3] == 0
    assert x.ascendido_v.iloc[3] == 1 and x.ascendido_l.iloc[3] == 0
    assert x.reciente_m.tolist()[1:3] == [1.0, 0.5]
    assert x.reciente_m.iloc[3] == pytest.approx(2 / 3)                       # 365 días justos entran


def test_la_calibracion_corrige_una_deformacion_conocida():
    g = np.random.default_rng(2)
    real = g.dirichlet([4, 3, 3], 40_000)
    y = (g.random(len(real))[:, None] > real.cumsum(axis=1)).sum(axis=1)
    torcido = real**2 * np.array([1.0, 1.5, 0.8])
    torcido /= torcido.sum(axis=1, keepdims=True)
    b = gbm.ajustar_calibracion(torcido, y)
    assert b[0] == pytest.approx(0.5, abs=0.03)
    assert np.abs(gbm.calibrar(torcido, b) - real).mean() < 0.005


def test_calibrar_lo_que_ya_esta_bien_no_lo_mueve():
    g = np.random.default_rng(4)
    si = g.uniform(0.2, 0.8, 60_000)
    p = np.column_stack([1 - si, si])
    b = gbm.ajustar_calibracion(p, (g.random(len(si)) < si).astype(int))
    assert b == pytest.approx([1, 0], abs=0.05)


def test_mismo_resultado_con_la_misma_semilla(tabla):
    a, b = modelo(tabla), modelo(tabla)
    pd.testing.assert_frame_equal(a, b)
    q = a.notna().all(axis=1).to_numpy()
    assert set(tabla.temporada[q]) == {"0910", "1011"}
    assert np.allclose(a[q].sum(axis=1), 1)


def test_el_modelo_real_de_tarjetas_no_tiene_fugas():
    """Fue el que más mejoró: se revisa con todos sus insumos, no con los de juguete."""
    from futbol import escalera
    t = datos.cargar_desarrollo(("la-liga",))
    t = t[t.temporada <= "1011"].reset_index(drop=True)
    f = t[t.temporada == "1011"].fecha
    n = fugas.revisar(lambda x: escalera.pronosticar_gbm(x, "tarjetas", 4, True, (150,))[150], t,
                      [f.iloc[200]], semilla=9)
    assert n > 0
