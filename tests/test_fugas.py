"""El detector deja pasar a los modelos y atrapa una fuga sembrada por cada riesgo (fase 2)."""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from futbol import datos, fugas, modelos
from futbol.fugas import FugaError
from futbol.modelos import ConfigElo

ELO = ConfigElo(20, 65, True, 0.2)


@pytest.fixture(scope="module")
def tabla():
    t = datos.cargar_desarrollo(("bundesliga",))
    return t[t.temporada <= "1011"].reset_index(drop=True)


@pytest.fixture(scope="module")
def fechas(tabla):
    """Un sábado cualquiera, el arranque de una temporada, el último día y uno al azar."""
    f = tabla[tabla.temporada >= "0809"].fecha
    arranque = tabla[tabla.temporada == "0910"].fecha.min()
    return [f.iloc[250], arranque, tabla.fecha.max(), f.sample(1, random_state=4).iloc[0]]


# ----------------------------------------------------------------- los modelos
@pytest.mark.parametrize("modelo", [
    modelos.b0_1x2,
    lambda t: modelos.b0_binario(t, "goles"), lambda t: modelos.b0_binario(t, "ambos_marcan"),
    lambda t: modelos.b0_binario(t, "corners"), lambda t: modelos.b0_binario(t, "tarjetas"),
    lambda t: modelos.elo_1x2(t, ELO),
], ids=["b0-1x2", "b0-goles", "b0-ambos", "b0-corners", "b0-tarjetas", "elo"])
def test_los_modelos_no_tienen_fugas(tabla, fechas, modelo):
    assert fugas.revisar(modelo, tabla, fechas, semilla=1) == 14


# ----------------------------------------------------------- fugas sembradas
def _p(t, x):
    """Convierte cualquier número en un pronóstico."""
    p = 1 / (1 + np.exp(-np.asarray(x, float)))
    return pd.DataFrame({"no": 1 - p, "si": p}, index=pd.Index(t.partido, name="partido"))


def propio_partido(t):
    return _p(t, t.tiros_l - t.tiros_v)


def mismo_dia(t):
    """Promedio expansivo que olvida quitar los demás partidos del día."""
    return _p(t, t.goles_l.astype(float).groupby(t.fecha).transform("mean"))


def posicion_final(t):
    puntos = np.where(t.goles_l > t.goles_v, 3, np.where(t.goles_l == t.goles_v, 1, 0))
    return _p(t, pd.Series(puntos, t.index).groupby([t.temporada, t.local]).transform("sum") / 50)


def orden_de_jornada(t):
    """Usa el partido anterior de la lista, no de la fecha: aquí, el siguiente en el calendario."""
    return _p(t, t.goles_l.astype(float).shift(-1).fillna(0))


def temporada_nueva(t):
    """Valoración de arranque calculada con lo que pasó en esa misma temporada."""
    return _p(t, t.goles_l.astype(float).groupby([t.local, t.temporada]).transform("first")
              + t.goles_l.astype(float).groupby([t.local, t.temporada]).transform("last"))


def ascendidos_con_su_futuro(t):
    primera = t.groupby("local").temporada.transform("min")
    debut = t[t.temporada == primera].groupby("local").goles_l.mean().astype(float)
    return _p(t, t.local.map(debut))


def solo_sobrevivientes(t):
    """Pronostica solo a los equipos que siguen en la última temporada de la tabla."""
    siguen = set(t[t.temporada == t.temporada.max()].local)
    r = _p(t, np.zeros(len(t)))
    return r[(t.local.isin(siguen) & t.visitante.isin(siguen)).to_numpy()]


def escalado_global(t):
    x = t.groupby("local").cumcount().astype(float)
    return _p(t, (x - x.mean()) / x.std())


SEMBRADAS = [propio_partido, mismo_dia, posicion_final, orden_de_jornada, temporada_nueva,
             ascendidos_con_su_futuro, solo_sobrevivientes, escalado_global]


@pytest.mark.parametrize("fuga", SEMBRADAS, ids=lambda f: f.__name__)
def test_atrapa_la_fuga_sembrada(tabla, fechas, fuga):
    with pytest.raises(FugaError):
        fugas.revisar(fuga, tabla, fechas, semilla=1)


def test_atrapa_un_elo_que_actualiza_dentro_del_dia(tabla, monkeypatch):
    """El mismo Elo con el orden dañado: pronostica después de sumar los resultados del día."""
    original = modelos._elo_liga

    def danado(t, c):
        adelantada = t.assign(fecha=t.fecha + pd.Timedelta(days=0))
        d = original(adelantada, c)
        goles = (t.goles_l - t.goles_v).astype(float).to_numpy()
        return d + c.k * np.sign(goles)

    monkeypatch.setattr(modelos, "_elo_liga", danado)
    with pytest.raises(FugaError):
        fugas.revisar(lambda t: modelos.elo_1x2(t, ELO), tabla, [tabla.fecha.max()], semilla=1)


# ------------------------------------- riesgos que se cierran en la tabla misma
def test_no_hay_cuotas_ni_alineaciones_ni_arbitro(tabla):
    """Lista cerrada de columnas: agregar una obliga a decidir si se conoce antes de T."""
    calendario = {"partido", "liga", "temporada", "fecha", "corte_t", "local", "visitante", "episodio"}
    assert set(tabla.columns) == calendario | set(datos.RESULTADO)


def test_los_descendidos_siguen_en_la_tabla():
    t = datos.cargar_desarrollo(("premier-league",))
    assert {"derby", "portsmouth", "wigan"} <= set(t.local)
