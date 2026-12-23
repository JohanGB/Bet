"""Fases 4 y 5: descartes, reporte y coherencia de lo publicado."""
from __future__ import annotations

import json

import numpy as np
import pandas as pd
import pytest

from futbol import datos, escalera


def caso(calidades: dict[str, float], n=6000, exceso=None):
    """Peldaños simulados: cuanto mayor la calidad, más se acerca el pronóstico a la verdad."""
    g = np.random.default_rng(8)
    logit = g.normal(0, 1, n)
    y = (g.random(n) < 1 / (1 + np.exp(-logit))).astype(int)
    i = pd.Index([f"p{k}" for k in range(n)])
    fecha = pd.Series(pd.Timestamp("2020-01-01") + pd.to_timedelta(np.arange(n) // 10, unit="D"), i)

    def tabla(z):
        p = 1 / (1 + np.exp(-z))
        return pd.DataFrame({"no": 1 - p, "si": p}, index=i)
    peldanos = {k: [("c", tabla((exceso or {}).get(k, 1.0) * q * logit))] for k, q in calidades.items()}
    return escalera.comparar(tabla(np.zeros(n)), peldanos, y, fecha)


def test_avanza_el_mejor_y_se_queda_el_mas_simple_si_empatan():
    r = caso({"elo": 0.86, "dixon_coles": 1.0, "gbm": 1.0})
    assert r["peldanos"]["elo"]["resultado"] == "avanza"
    assert r["peldanos"]["dixon_coles"]["resultado"] == "avanza"
    assert r["peldanos"]["gbm"]["resultado"] == "no avanza: no supera al anterior"
    assert r["campeon"] == "dixon_coles"


def test_descarta_lo_que_no_supera_la_base():
    r = caso({"elo": -0.1, "poisson": -0.5})
    assert r["campeon"] == "b0"
    assert all(x["resultado"] == "descartado: no supera a B0" for x in r["peldanos"].values())


def test_descarta_lo_mal_calibrado_aunque_gane():
    r = caso({"elo": 1.0, "gbm": 1.0}, exceso={"gbm": 1.5})
    assert r["peldanos"]["gbm"]["p_b0_holm"] < 0.05
    assert r["peldanos"]["gbm"]["resultado"] == "descartado: mal calibrado"


@pytest.fixture(scope="module")
def publicado():
    return json.loads((datos.RAIZ / "runs/desarrollo/escalera.json").read_text("utf-8"))


def test_el_reporte_sale_del_json(publicado):
    assert (datos.RAIZ / "reports/desarrollo_escalera.md").read_text("utf-8") == escalera.reporte(publicado)


def test_ningun_peldano_pasa_de_20_configuraciones(publicado):
    for m, x in publicado.items():
        n = {k: len(q["configuraciones"]) for k, q in x["peldanos"].items()}
        assert n.get("total_poisson", 0) + n.get("total_nb", 0) <= 20 and max(n.values()) <= 20, m


def test_los_campeones_fijados_son_los_que_ganaron(publicado):
    from futbol.conteos import ConfigConteo
    from futbol.gbm import ConfigGBM
    elegidos = json.loads((datos.CONFIG / "campeones.json").read_text("utf-8"))
    assert set(elegidos) == set(publicado) == set(escalera.MERCADOS)
    for m, e in elegidos.items():
        assert e["peldano"] == publicado[m]["campeon"]
        clase = ConfigGBM if e["peldano"] == "gbm" else ConfigConteo
        assert clase(**e["config"]).nombre == publicado[m]["peldanos"][e["peldano"]]["config"]


def test_gbm_parte_de_los_ganadores_de_la_fase_4(publicado):
    for m, (peldano, c) in escalera.ELEGIDOS.items():
        previos = {k: q for k, q in publicado[m]["peldanos"].items() if q["resultado"] == "avanza" and k != "gbm"}
        assert list(previos)[-1] == peldano and previos[peldano]["config"] == c.nombre


def test_el_prerregistro_cita_las_cifras_calculadas():
    texto = (datos.RAIZ / "docs/prerregistro.md").read_text("utf-8")
    x = json.loads((datos.RAIZ / "runs/desarrollo/expectativa.json").read_text("utf-8"))
    n = lambda v: f"{v:.1f}".replace(".", ",")
    for m, e in x.items():
        fila = (f"| {escalera.MERCADOS[m]} | {e['confirmados']} de {e['pares']} | {n(e['mejora_min'])} % · "
                f"{n(e['mejora_mediana'])} % · {n(e['mejora_max'])} % |")
        assert fila in texto, fila
