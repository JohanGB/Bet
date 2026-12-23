"""Pruebas de la fase 0: copias intactas, umbral de entrada, cuotas y descarga de Colombia."""
from __future__ import annotations

import http.server
import threading

import pytest

from fase0 import cobertura, comun, contraste, descargar_colombia as col
from fase0.comun import CRUDO, LIGAS, MANIFIESTO, PRUEBA, RAIZ


def test_copias_intactas_y_todas_anotadas():
    m = comun.leer_manifiesto()
    for ruta, datos in m.items():
        assert comun.sha256(RAIZ / ruta) == datos["sha256"], ruta
    en_disco = {str(p.relative_to(RAIZ)) for p in CRUDO.rglob("*") if p.is_file() and p != MANIFIESTO}
    assert en_disco == set(m)


@pytest.mark.parametrize("liga", LIGAS)
@pytest.mark.parametrize("variable", ["goles", "córners", "tarjetas"])
def test_europa_pasa_el_umbral(liga, variable):
    assert cobertura.temporadas_validas(liga, variable, cobertura.DESARROLLO) == 18
    assert cobertura.temporadas_validas(liga, variable, list(PRUEBA)) == 2


def test_2005_06_queda_fuera_porque_francia_no_trae_corners():
    assert cobertura.cobertura("ligue-1", "0506")["córners"] == 0


@pytest.mark.parametrize("liga", LIGAS)
def test_ninguna_liga_llega_al_95_con_cuotas_validas(liga):
    assert 1 - cobertura.dias_sin_cuota_valida(liga)["total"] < 0.95


def test_el_contraste_solo_difiere_en_los_dos_partidos_conocidos():
    distintos = []
    for liga in LIGAS:
        for t in comun.TEMPORADAS:
            if t not in PRUEBA and (r := contraste.comparar(liga, t)):
                assert r["comunes"] == r["partidos"] and r["fecha"] == 0
                distintos += [d[:3] for d in r["marcador"]]
    assert sorted(distintos) == [("2017-04-16", "Bastia", "Lyon"), ("2020-09-19", "Verona", "Roma")]


def test_no_hay_copia_de_contraste_de_las_temporadas_de_prueba():
    for t in PRUEBA:
        assert not list((CRUDO / "openfootball").rglob(f"20{t[:2]}-{t[2:]}.json"))


def test_el_manifiesto_no_deja_reemplazar(tmp_path, monkeypatch):
    monkeypatch.setattr(comun, "MANIFIESTO", tmp_path / "m.json")
    comun.anotar({"a": {"sha256": "1"}})
    comun.anotar({"a": {"sha256": "1"}})
    with pytest.raises(SystemExit):
        comun.anotar({"a": {"sha256": "2"}})


PAGINA = """<html><pre>
Primera División A 2099
Copa Colombia 2099

Final Table:
 1.Equipo Uno         20  12  5  3  35-15  41
18.Equipo Dos         20   5  5 10  21-27  20

Round 1
[Jan 20]
Uno                2-1 Dos
Tres               0-0 Cuatro
Cinco              bye

Copa Colombia 2099

Uno                4-0 Dos
</pre></html>"""


def test_cuenta_marcadores_sin_la_tabla_ni_la_copa():
    assert col.contar_marcadores(PAGINA) == 2


def test_colombia_no_trae_las_temporadas_de_prueba():
    n = {a: col.contar_marcadores(next((CRUDO / "rsssf").glob(f"col{a}_*.html")).read_text("latin-1"))
         for a in col.ANIOS}
    assert sum(n[a] >= 400 for a in range(2017, 2025)) == 7  # 2020 fue más corta, por la pandemia
    assert n[2025] == 4 and n[2026] == 14


@pytest.fixture
def servidor():
    class M(http.server.BaseHTTPRequestHandler):
        robots = "User-agent: *\nDisallow:\n"

        def do_GET(self):
            cuerpo = {"/robots.txt": self.robots, "/tablesc/col2018.html": PAGINA}.get(self.path)
            self.send_response(200 if cuerpo else 404)
            self.end_headers()
            self.wfile.write((cuerpo or "").encode("latin-1"))

        def log_message(self, *_):
            pass

    s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), M)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    yield M, f"http://127.0.0.1:{s.server_port}"
    s.shutdown()


def test_descarga_guarda_con_hash_y_respeta_robots(servidor, tmp_path, monkeypatch, capsys):
    manejador, sitio = servidor
    monkeypatch.setattr(col, "CRUDO", tmp_path)
    monkeypatch.setattr(col, "RAIZ", tmp_path)
    monkeypatch.setattr(comun, "MANIFIESTO", tmp_path / "m.json")
    col.main(sitio, espera=0)
    assert "2018 2 marcadores" in capsys.readouterr().out
    assert len(comun.leer_manifiesto()) == 1
    manejador.robots = "User-agent: *\nDisallow: /\n"
    with pytest.raises(SystemExit):
        col.main(sitio, espera=0)
