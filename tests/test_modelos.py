"""B0 y Elo contra casos calculados a mano."""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from futbol import datos, modelos
from futbol.modelos import INICIAL, ConfigElo


def jugar(filas, liga="premier-league"):
    """(temporada, fecha, local, visitante, goles_l, goles_v) -> tabla con el resto en 1."""
    t = pd.DataFrame(filas, columns=["temporada", "fecha", "local", "visitante", "goles_l", "goles_v"])
    t["fecha"], t["liga"] = pd.to_datetime(t.fecha), liga
    t["partido"] = [f"{a}/{b}/{c}/{i}" for i, (a, b, c) in enumerate(zip(t.temporada, t.local, t.visitante))]
    for c in datos.RESULTADO:
        if c not in t:
            t[c] = 1
    return t


def test_b0_solo_cuenta_dias_anteriores():
    t = jugar([("0607", "2006-08-01", "a", "b", 1, 0), ("0607", "2006-08-01", "c", "d", 0, 0),
               ("0607", "2006-08-02", "a", "c", 0, 2), ("0607", "2006-08-03", "b", "d", 3, 1)])
    p = modelos.b0_1x2(t).to_numpy()
    assert np.isnan(p[:2]).all()
    assert p[2].tolist() == [0.5, 0.5, 0.0]
    assert p[3] == pytest.approx([1 / 3, 1 / 3, 1 / 3])
    assert modelos.b0_binario(t, "goles")["si"].tolist()[2:] == [0.0, 0.0]  # 4 goles, pero ese mismo día


def test_b0_ignora_el_dato_que_falta():
    t = jugar([("0607", f"2006-08-0{i}", "a", "b", 1, 0) for i in range(1, 5)])
    t["amarillas_l"] = pd.array([9, pd.NA, 0, 0], dtype="Int16")
    assert modelos.b0_binario(t, "tarjetas")["si"].tolist()[1:] == [1.0, 1.0, 0.5]


def test_elo_a_mano():
    c = ConfigElo(20, 100, True, 0.5)
    t = jugar([("0607", "2006-08-01", "a", "b", 3, 0), ("0607", "2006-08-08", "b", "a", 1, 1)])
    d = modelos.diferencias_elo(t, c).tolist()
    esperado = 1 / (1 + 10 ** (-100 / 400))
    paso = 20 * (11 + 3) / 8 * (1 - esperado)
    assert d == pytest.approx([0, -2 * paso])


def test_elo_actualiza_al_cierre_del_dia():
    c = ConfigElo(20, 0, False, 0)
    t = jugar([("0607", "2006-08-01", "a", "b", 1, 0), ("0607", "2006-08-01", "c", "d", 1, 0),
               ("0607", "2006-08-02", "a", "c", 0, 0), ("0607", "2006-08-02", "b", "d", 0, 0)])
    assert modelos.diferencias_elo(t, c).tolist() == [0, 0, 0, 0]


def test_elo_cambio_de_temporada_y_ascensos():
    c = ConfigElo(40, 0, False, 0.5)
    t = jugar([
        ("0607", "2006-08-01", "a", "b", 1, 0),   # a 1520, b 1480
        ("0708", "2007-08-01", "a", "n", 0, 0),   # a vuelve a medias: 1510; n entra con la media, 1500
        ("0809", "2008-08-01", "a", "m", 0, 0),
        ("0809", "2008-08-02", "b", "a", 0, 0),
    ])
    d = modelos.diferencias_elo(t, c).tolist()
    assert d[:2] == pytest.approx([0, 10])
    baja = 40 * (0.5 - 1 / (1 + 10 ** (-10 / 400)))      # el empate le quita puntos al favorito
    a, n = 1510 + baja, 1500 - baja
    media = (a + n) / 2
    a2 = a + 0.5 * (media - a)
    assert d[2] == pytest.approx(a2 - n)                 # m entra como terminó n, único ascendido previo
    paso = 40 * (0.5 - 1 / (1 + 10 ** (-(a2 - n) / 400)))
    b2 = 1480 + 0.5 * (n - 1480)                         # b vuelve: su historia, acercada a un ascendido
    assert d[3] == pytest.approx(b2 - (a2 + paso))


def test_la_logistica_ordenada_recupera_sus_parametros():
    g = np.random.default_rng(5)
    x = g.normal(0, 1.2, 40_000)
    real = np.array([-0.95, 0.15, 0.7])
    p = modelos.prob_ordenada(x, real)
    y = (g.random(len(x))[:, None] > p.cumsum(axis=1)).sum(axis=1)
    b = modelos.ajustar_ordenada(x, y)
    assert b == pytest.approx(real, abs=0.03)
    assert modelos.ajustar_ordenada(x, y, inicio=np.array([-3.0, 2.0, 0.0])) == pytest.approx(b, abs=1e-6)
    assert np.allclose(p.sum(axis=1), 1) and (p > 0).all()


def test_mas_valoracion_da_mas_probabilidad_de_ganar():
    p = modelos.prob_ordenada(np.array([-2.0, 0.0, 2.0]), np.array([-1.0, 0.2, 0.6]))
    assert (np.diff(p[:, 0]) > 0).all() and (np.diff(p[:, 2]) < 0).all()


def test_elo_pronostica_desde_la_tercera_temporada():
    t = datos.cargar_desarrollo(("bundesliga",))
    t = t[t.temporada <= "0910"].reset_index(drop=True)
    p = modelos.elo_1x2(t, ConfigElo(20, 65, True, 0.2))
    listos = p.notna().all(axis=1).to_numpy()
    assert set(t.temporada[listos]) == {"0809", "0910"} and listos.sum() == 612
    assert np.allclose(p[listos].sum(axis=1), 1)
    assert INICIAL == 1500
