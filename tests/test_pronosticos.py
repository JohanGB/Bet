"""Pronósticos a futuro: que nada de lo no jugado influya y que el registro no se pueda reescribir."""
from __future__ import annotations

import json

import numpy as np
import pandas as pd
import pytest

from futbol import datos, escalera, gbm, modelos as base
from pronosticos import calendario, correr, modelos, registro


@pytest.fixture(scope="module")
def historia():
    """Dos ligas y seis temporadas de desarrollo."""
    t = datos.cargar_desarrollo(("bundesliga", "ligue-1"))
    return t[t.temporada.isin(sorted(set(t.temporada))[-6:])].reset_index(drop=True)


@pytest.fixture(scope="module")
def recortada(historia):
    """La última temporada hasta el 24 de diciembre, y el siguiente partido de cada equipo sin marcador."""
    hoy = pd.Timestamp("2023-12-24")
    actual = historia[historia.temporada == "2324"].copy()
    vacia = actual.assign(**dict.fromkeys(datos.RESULTADO, pd.NA)).astype({c: "Int16" for c in datos.RESULTADO})
    futuros = modelos.proximos(vacia, hoy, 30)
    t = pd.concat([historia[historia.fecha <= hoy], futuros], ignore_index=True)
    return t.sort_values(["fecha", "liga", "partido"], ignore_index=True), futuros


def test_un_partido_por_equipo(recortada):
    f = recortada[1]
    equipos = pd.concat([f.liga + f.local, f.liga + f.visitante])
    assert len(f) == 18 and not equipos.duplicated().any()


@pytest.mark.parametrize("mercado", datos.MERCADOS)
def test_el_relleno_no_influye(recortada, mercado):
    t, f = recortada
    a = modelos.pronosticar(t, (0, 0), (mercado,))[mercado]
    b = modelos.pronosticar(t, (7, 1), (mercado,))[mercado]
    pd.testing.assert_frame_equal(a, b)
    p = a.loc[f.partido].to_numpy()
    assert np.isfinite(p).all() and np.allclose(p.sum(1), 1)


def test_coincide_con_el_codigo_de_la_prueba_final(historia, recortada):
    """Con todos los datos, sale lo mismo que el código sellado da para esos partidos en la primera semana."""
    from futbol.prueba_final import campeones, pronosticar
    t, f = recortada
    semana = f[f.fecha < f.fecha.min().normalize() + pd.Timedelta(days=1)].partido
    for m in ("1x2", "ambos_marcan"):
        e = campeones()[m]
        esperado = pronosticar(historia, m, e["peldano"], e["config"]).loc[semana]
        pd.testing.assert_frame_equal(modelos.pronosticar(t, mercados=(m,))[m].loc[semana], esperado, atol=1e-9)


def test_promedios_iguales_si_no_falta_nada(historia):
    x = gbm.insumos(historia, pd.DataFrame(index=historia.index), pd.DataFrame(index=historia.partido))
    y = modelos.promedios_disponibles(historia)
    pd.testing.assert_frame_equal(x[y.columns], y, check_dtype=False, check_index_type=False)


def test_promedios_usan_lo_ultimo_conocido(historia):
    t = historia.copy()
    otras = [c for c in datos.RESULTADO if not c.startswith("goles")]
    t.loc[t.temporada == "2324", otras] = pd.NA
    y = modelos.promedios_disponibles(t)
    ultimo = t[(t.temporada == "2324") & (t.local == "leverkusen")].partido.iloc[-1]
    con = historia[(historia.temporada < "2324") & ((historia.local == "leverkusen") | (historia.visitante == "leverkusen"))]
    favor = np.where(con.local == "leverkusen", con.corners_l, con.corners_v)[-5:].astype(float)
    assert y.loc[ultimo, "corners_f_5_l"] == pytest.approx(favor.mean())


def test_el_mapa_cubre_la_temporada_y_no_repite():
    a = calendario.temporada_actual()
    assert a.groupby("liga").size().to_dict() == {"bundesliga": 306, "la-liga": 380, "ligue-1": 306,
                                                  "premier-league": 380, "serie-a": 380}
    e = pd.read_csv(calendario.CARPETA / "equipos.csv")
    assert not e.duplicated(["liga", "id"]).any() and not e.duplicated(["liga", "nombre"]).any()


def test_lee_las_dos_formas_de_marcador():
    m = {"date": "2026-08-21", "team1": "Arsenal FC", "team2": "Chelsea FC"}
    otro = {"date": "2026-08-22", "team1": "Chelsea FC", "team2": "Arsenal FC", "score": [1, 2]}
    t = calendario.leer("premier-league", {"matches": [{**m, "score": {"ht": [0, 0], "ft": [3, 0]}}, otro]})
    assert t[["goles_l", "goles_v"]].astype(int).to_numpy().tolist() == [[3, 0], [1, 2]]
    assert calendario.leer("premier-league", {"matches": [m]}).goles_l.isna().all()
    with pytest.raises(datos.CandadoError, match="sin identidad"):
        calendario.leer("premier-league", {"matches": [{**m, "team1": "Otro FC"}]})


def fila(partido, fecha, p=0.5, hecho="2026-12-24"):
    return {c: 0.25 for c in registro.FIJAS} | {"partido": partido, "liga": "x", "fecha": fecha, "hora": "",
            "local": "a", "visitante": "b", "hecho": hecho, "resultados_hasta": "2026-09-20", "p_local": p}


def test_lo_pronosticado_no_se_reescribe_despues():
    hoy = pd.Timestamp("2026-12-26")
    viejo = pd.DataFrame([fila("a", "2026-12-26"), fila("b", "2026-12-28")]).assign(goles_local=pd.NA, goles_visitante=pd.NA)
    con_datos = {"resultados_hasta": "2026-12-20"}
    unir = lambda f: registro.unir(viejo, pd.DataFrame([f]), hoy).set_index("partido").p_local.to_dict()
    assert unir(fila("b", "2026-12-28", 0.6) | con_datos) == {"a": 0.5, "b": 0.6}
    assert unir(fila("b", "2026-12-28", 0.6)) == {"a": 0.5, "b": 0.5}                  # sin resultados nuevos
    assert unir(fila("a", "2027-02-01", 0.9) | con_datos) == {"a": 0.5, "b": 0.5}      # cerrado y luego aplazado
    assert unir(fila("c", "2027-02-01", 0.9)) == {"a": 0.5, "b": 0.5, "c": 0.9}
    with pytest.raises(ValueError, match="posteriores a hoy"):
        unir(fila("a", "2026-12-26", 0.9))


def test_solo_corre_si_hay_algo_nuevo():
    hoy, corte = pd.Timestamp("2026-12-24"), pd.Timestamp("2026-09-20")
    actual = calendario.temporada_actual()
    actual.loc[actual.fecha > corte, ["goles_l", "goles_v"]] = pd.NA
    futuros = modelos.proximos(actual, hoy, correr.DIAS)
    r = futuros[["partido", "liga"]].assign(resultados_hasta="2026-09-20")
    assert not correr.hay_novedad(r, actual, hoy)
    assert correr.hay_novedad(r.iloc[1:], actual, hoy)
    i = actual.index[actual.fecha > corte][0]
    actual.loc[i, ["goles_l", "goles_v"]] = [1, 0]
    assert correr.hay_novedad(r, actual, hoy)


def test_califica_y_hace_balance():
    r = pd.DataFrame([fila("a", "2026-12-26"), fila("b", "2026-12-28")])
    actual = pd.DataFrame({"partido": ["a", "b"], "goles_l": pd.array([2, None], "Int16"), "goles_v": pd.array([1, None], "Int16")})
    r = registro.calificar(r, actual)
    b = registro.balance(r)
    assert b["1x2"]["partidos"] == 1 and b["1x2"]["log_loss"] == pytest.approx(-np.log(0.5))
    assert b["goles"]["acierta_el_favorito"] == 0       # 0,25 de más de 2,5 y salieron 3 goles


def test_el_registro_publicado_es_valido():
    r = registro.leer()
    assert not r.partido.duplicated().any()
    assert (pd.to_datetime(r.hecho) < pd.to_datetime(r.fecha)).all()
    assert np.allclose(r[registro.P["1x2"]].astype(float).sum(axis=1), 1, atol=2e-4)
    web = json.loads((datos.RAIZ / "pronosticos" / "web.json").read_text(encoding="utf-8"))
    assert [x["partido"] for x in web["partidos"]] == r.partido.tolist()


def test_la_descarga_reintenta_solo_lo_pasajero(monkeypatch):
    import io
    import urllib.error

    import pytest

    from pronosticos import correr

    def servidor(codigos):
        pedidos = []

        def abrir(url, timeout):
            pedidos.append(url)
            if len(pedidos) <= len(codigos):
                raise urllib.error.HTTPError(url, codigos[len(pedidos) - 1], "x", None, None)
            return io.BytesIO(b"{}")
        monkeypatch.setattr(correr.urllib.request, "urlopen", abrir)
        return pedidos

    pedidos = servidor([503, 429])
    assert correr.traer("u", espera=0) == b"{}" and len(pedidos) == 3
    pedidos = servidor([404])
    with pytest.raises(urllib.error.HTTPError):
        correr.traer("u", espera=0)
    assert len(pedidos) == 1
    pedidos = servidor([503] * 9)
    with pytest.raises(urllib.error.HTTPError):
        correr.traer("u", espera=0)
    assert len(pedidos) == 5
