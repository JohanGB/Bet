"""Lo publicado en la fase 3 sale de los números guardados y respeta lo declarado."""
from __future__ import annotations

import json

import pytest

from futbol import datos, desarrollo


@pytest.fixture(scope="module")
def resultado():
    return json.loads((datos.RAIZ / "runs/desarrollo/fase3.json").read_text("utf-8"))


def test_el_reporte_sale_del_json(resultado):
    assert (datos.RAIZ / "reports/desarrollo_fase3.md").read_text("utf-8") == desarrollo.reporte(resultado)


def test_la_rejilla_se_publica_completa_y_no_pasa_de_20(resultado):
    assert len(desarrollo.REJILLA) == len(set(desarrollo.REJILLA)) == len(resultado["rejilla"]) == 16
    mejor = min(resultado["rejilla"], key=lambda c: c["log_loss"])
    assert {k: v for k, v in mejor.items() if k != "log_loss"} == resultado["1x2"]["elo"]["config"]


def test_se_evalua_desde_la_cuarta_temporada_y_sin_la_prueba(resultado):
    assert resultado["temporadas"][0] == "0910" and resultado["temporadas"][-1] == "2324"
    assert len(resultado["temporadas"]) == 15
    assert resultado["b0"]["tarjetas"]["partidos"] == resultado["partidos"] - 1


def test_b0_recalculado_da_lo_publicado(resultado):
    from futbol import metricas, modelos
    t = datos.cargar_desarrollo()
    usar = t[desarrollo.evaluables(t)]
    clase = datos.eventos(usar)["1x2"].map({"L": 0, "E": 1, "V": 2}).to_numpy(int)
    perdida = metricas.log_loss(modelos.b0_1x2(t).loc[usar.partido], clase).mean()
    assert perdida == pytest.approx(resultado["1x2"]["b0"]["log_loss"], abs=1e-9)
