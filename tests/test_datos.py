"""Fase 1: tabla única, identidad de equipos, corte T, líneas y candado."""
from __future__ import annotations

import shutil
from datetime import date, datetime

import pandas as pd
import pytest

from fase0 import cobertura
from futbol import datos, preparar
from futbol.datos import CandadoError


@pytest.fixture(scope="module")
def tabla():
    return datos.cargar_desarrollo()


@pytest.fixture
def copia(tmp_path, monkeypatch):
    """Repositorio de mentira para poder dañar los datos."""
    for d in ("config", "data/raw/football-datasets"):
        shutil.copytree(datos.RAIZ / d, tmp_path / d)
    monkeypatch.setattr(datos, "RAIZ", tmp_path)
    monkeypatch.setattr(datos, "CONFIG", tmp_path / "config")
    monkeypatch.setattr(datos, "CRUDO", tmp_path / "data/raw/football-datasets")
    datos.particion.cache_clear()
    datos.equipos.cache_clear()
    yield tmp_path
    datos.particion.cache_clear()
    datos.equipos.cache_clear()


# ------------------------------------------------------------------- candado
def test_desarrollo_no_trae_ni_un_partido_de_prueba(tabla):
    p = datos.particion()
    assert set(tabla.temporada) == set(p["desarrollo"])
    assert not set(tabla.temporada) & set(p["prueba"])
    assert tabla.fecha.max() < pd.Timestamp("2024-08-01")


def test_desarrollo_ni_siquiera_abre_los_archivos_de_prueba(monkeypatch):
    abiertos = []
    original = datos._filas
    monkeypatch.setattr(datos, "_filas", lambda r: abiertos.append(r.name) or original(r))
    datos.cargar_desarrollo()
    assert len(abiertos) == 90
    assert not [a for a in abiertos if any(t in a for t in datos.particion()["prueba"])]


def test_un_partido_tardio_colado_en_desarrollo_no_sale(copia, monkeypatch):
    """Aunque el archivo se dañe y pase el hash, el corte por fecha lo deja fuera."""
    archivo = datos.ruta("premier-league", "2324")
    texto = archivo.read_text("utf-8-sig")
    fila = next(x for x in texto.splitlines() if "Arsenal,Everton" in x)
    archivo.write_text(texto + "2024-08-17," + fila.split(",", 1)[1].replace("Everton", "Wolves") + "\n",
                       encoding="utf-8")
    with pytest.raises(CandadoError):
        datos.cargar_desarrollo()
    monkeypatch.setattr(datos, "_verificar", lambda r: None)
    assert datos.cargar_desarrollo(("premier-league",)).fecha.max() < pd.Timestamp("2024-08-01")


def test_un_byte_distinto_cierra_el_candado(copia):
    archivo = datos.ruta("serie-a", "0607")
    archivo.write_bytes(archivo.read_bytes().replace(b"Roma", b"Rona", 1))
    with pytest.raises(CandadoError):
        datos.cargar_desarrollo()


def test_la_prueba_solo_se_cuenta():
    with pytest.raises(CandadoError):
        datos.cargar_prueba()
    c = datos.contar_prueba()
    assert int(c.partidos.sum()) == 3504
    assert int(c[["goles_l", "goles_v"]].to_numpy().sum()) == 0


# --------------------------------------------------------------------- tabla
def test_los_conteos_cuadran_con_la_fase_0(tabla):
    for liga in datos.particion()["ligas"]:
        fase0 = sum(cobertura.cobertura(liga, t)["n"] for t in cobertura.DESARROLLO)
        fuera = {"serie-a": 1, "ligue-1": 1}.get(liga, 0)  # los dos partidos asignados
        assert (tabla.liga == liga).sum() == fase0 - fuera


def test_solo_faltan_las_tarjetas_de_un_partido(tabla):
    faltan = tabla[tabla[list(datos.RESULTADO)].isna().any(axis=1)]
    assert faltan.partido.tolist() == ["serie-a/1415/roma/juventus"]
    e = datos.eventos(faltan)
    assert e.tarjetas.isna().all() and e.corners.notna().all() and e.goles.notna().all()


def test_todos_contra_todos_una_vez_de_local(tabla):
    """Si un equipo tuviera dos nombres, o dos equipos uno solo, esto no cuadraría."""
    assert tabla.partido.is_unique
    incompletas = {}
    for (liga, temporada), g in tabla.groupby(["liga", "temporada"]):
        n = g.local.nunique()
        con_18 = liga == "bundesliga" or (liga, temporada) == ("ligue-1", "2324")  # Francia bajó a 18
        assert n == g.visitante.nunique() == (18 if con_18 else 20)
        assert (g.local != g.visitante).all()
        if len(g) != n * (n - 1):
            incompletas[liga, temporada] = n * (n - 1) - len(g)
    assert incompletas == {("ligue-1", "1920"): 101, ("serie-a", "1213"): 1, ("ligue-1", "1617"): 1}


def test_identidad_de_equipos():
    e = datos.equipos()
    assert not e.duplicated(["liga", "id"]).any() and not e.duplicated(["liga", "nombre_fuente"]).any()
    assert not e.id.duplicated().any()
    assert len(e) == 207
    distintos = {"ajaccio", "ajaccio-gfco", "paris-fc", "paris-sg", "ath-bilbao", "ath-madrid"}
    assert distintos <= set(e.id)


def test_fechas_dentro_de_su_temporada(tabla):
    inicio = 2000 + tabla.temporada.str[:2].astype(int)
    assert (tabla.fecha >= pd.to_datetime(inicio.astype(str) + "-07-15")).all()
    assert (tabla.fecha <= pd.to_datetime((inicio + 1).astype(str) + "-08-10")).all()


def test_nadie_juega_dos_veces_el_mismo_dia(tabla):
    largo = pd.concat([tabla[["fecha", x]].rename(columns={x: "equipo"}) for x in ("local", "visitante")])
    assert not largo.duplicated().any()


# ------------------------------------------------------------------- corte T
def test_corte_t():
    assert datos.corte_t(date(2024, 3, 1)) == datetime(2024, 2, 29, 23, 59)


def test_antes_de_no_ve_el_mismo_dia(tabla):
    dia = tabla.fecha.iloc[20_000]
    vistos = datos.antes_de(tabla, dia)
    assert vistos.fecha.max() < dia
    assert len(vistos) == (tabla.fecha < dia).sum() > 0
    assert (vistos.fecha <= tabla.corte_t.iloc[20_000]).all()


def test_el_episodio_marca_las_dos_temporadas(tabla):
    assert set(tabla[tabla.episodio].temporada) == {"1920", "2021"}


# ------------------------------------------------------------------- eventos
def test_eventos_a_mano():
    t = pd.DataFrame([[2, 1, 5, 4, 1, 2, 0, 1], [0, 0, 3, 6, 0, 0, 0, 0], [0, 3, 1, 1, 4, 2, 1, 1]],
                     columns=["goles_l", "goles_v", "corners_l", "corners_v",
                              "amarillas_l", "amarillas_v", "rojas_l", "rojas_v"])
    t["partido"], t["liga"] = ["a", "b", "c"], "x"
    e = datos.eventos(t)
    assert e["1x2"].tolist() == ["L", "E", "V"]
    assert e.goles.tolist() == [3, 0, 3]
    assert e.ambos_marcan.tolist() == [True, False, False]
    assert e.corners.tolist() == [9, 9, 2]
    assert e.tarjetas.tolist() == [4, 0, 8]


# -------------------------------------------------------------------- líneas
def test_linea_central_a_mano():
    assert preparar.linea_central(pd.Series([1, 2, 3, 4])) == 2.5
    assert preparar.linea_central(pd.Series([1, 2, 2, 2, 3, 9, 9])) == 2.5  # 3 de 7 por encima
    assert preparar.linea_central(pd.Series([0, 1, 2, 2, 2, 3])) == 1.5


def test_lo_fijado_coincide_con_el_recalculo(capsys):
    preparar.main()
    assert capsys.readouterr().out.count("coincide") == 3


def test_lo_fijado_no_se_puede_sobrescribir(copia):
    (copia / "config" / "lineas.json").write_text("{}", encoding="utf-8")
    with pytest.raises(SystemExit):
        preparar._fijar("lineas.json", "otra cosa")
    assert (copia / "config" / "lineas.json").read_text("utf-8") == "{}"
