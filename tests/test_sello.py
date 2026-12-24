"""Fase 6: el candado del prerregistro y un ensayo de la prueba final sin tocar los datos reservados."""
from __future__ import annotations

import json
import shutil
import subprocess

import numpy as np
import pandas as pd
import pytest

from futbol import datos, metricas, modelos, prueba_final, sello
from futbol.datos import CandadoError


@pytest.fixture
def repo(tmp_path, monkeypatch):
    """Copia del proyecto en un repositorio de git nuevo."""
    for d in ("config", "docs", "src", "data/raw/football-datasets"):
        shutil.copytree(datos.RAIZ / d, tmp_path / d, ignore=shutil.ignore_patterns("__pycache__"))
    (tmp_path / "config" / "sello.json").unlink(missing_ok=True)
    for f in (tmp_path / "docs/prerregistro.md", tmp_path / "config/campeones.json"):
        if not f.exists():
            f.write_text("{}\n", encoding="utf-8")
    monkeypatch.setattr(datos, "RAIZ", tmp_path)
    monkeypatch.setattr(datos, "CONFIG", tmp_path / "config")
    monkeypatch.setattr(datos, "CRUDO", tmp_path / "data/raw/football-datasets")

    def git(*a):
        subprocess.run(["git", "-C", str(tmp_path), "-c", "user.name=x", "-c", "user.email=x@x", *a],
                       check=True, capture_output=True)
    git("init", "-q")
    return tmp_path, git


def sellar(git):
    sello.preparar()
    git("add", "-A"); git("commit", "-qm", "sello"); git("tag", sello.ETIQUETA)


def test_sin_etiqueta_no_abre(repo):
    sello.preparar()
    with pytest.raises(CandadoError, match="falta la etiqueta"):
        sello.abrir()


def test_con_todo_igual_verifica(repo):
    sellar(repo[1])
    sello.verificar()


@pytest.mark.parametrize("archivo", ["src/futbol/modelos.py", "config/campeones.json", "docs/prerregistro.md",
                                     "data/raw/football-datasets/serie-a/season-2526.csv"])
def test_un_byte_distinto_no_abre(repo, archivo):
    raiz, git = repo
    sellar(git)
    p = raiz / archivo
    p.write_bytes(p.read_bytes() + b" ")
    with pytest.raises(CandadoError, match="cambió"):
        sello.verificar()


def test_un_archivo_de_codigo_nuevo_no_abre(repo):
    raiz, git = repo
    sellar(git)
    (raiz / "src/futbol/otro.py").write_text("x = 1\n")
    with pytest.raises(CandadoError, match="otro.py"):
        sello.verificar()


def test_no_se_puede_rehacer_el_sello_despues_de_la_etiqueta(repo):
    raiz, git = repo
    sellar(git)
    with pytest.raises(CandadoError):
        sello.preparar()
    s = json.loads(sello.ruta().read_text("utf-8"))
    s["sha256"]["src/futbol/modelos.py"] = "0" * 64
    sello.ruta().write_text(json.dumps(s), encoding="utf-8")
    with pytest.raises(CandadoError, match="no es el que quedó"):
        sello.verificar()


def test_otra_version_de_una_biblioteca_no_abre(repo, monkeypatch):
    sellar(repo[1])
    monkeypatch.setattr(sello.importlib.metadata, "version", lambda b: "0.0")
    with pytest.raises(CandadoError, match="entorno"):
        sello.verificar()


def test_los_saltos_de_linea_de_windows_no_rompen_el_sello(repo):
    raiz, git = repo
    sellar(git)
    p = raiz / "src/futbol/modelos.py"
    p.write_bytes(p.read_bytes().replace(b"\n", b"\r\n"))
    sello.verificar()


# ------------------------------------------------------------------------ ensayo
ELEGIDOS = {"1x2": {"peldano": "elo", "config": {"k": 10, "local": 65, "por_goles": True, "regresion": 0.1}},
            "goles": {"peldano": "dixon_coles", "config": {"vida": 365, "sigma": 0.15}},
            "ambos_marcan": {"peldano": "b0"},
            "corners": {"peldano": "total_nb", "config": {"vida": 365, "sigma": 0.1}},
            "tarjetas": {"peldano": "total_poisson", "config": {"vida": 365, "sigma": 0.2}}}


@pytest.fixture
def ensayo(tmp_path, monkeypatch):
    """Dos ligas y dos temporadas de desarrollo que hacen de prueba."""
    t = datos.cargar_desarrollo(("bundesliga", "premier-league"))
    t = t[t.temporada <= "1112"].reset_index(drop=True)
    p = {**datos.particion(), "prueba": ["1011", "1112"]}
    monkeypatch.setattr(datos, "particion", lambda: p)
    monkeypatch.setattr(sello, "verificar", lambda: None)
    monkeypatch.setattr(sello, "abrir", lambda: t)
    monkeypatch.setattr(prueba_final, "campeones", lambda: ELEGIDOS)
    monkeypatch.setattr(datos, "RAIZ", tmp_path)
    monkeypatch.setattr(prueba_final, "SALIDA", tmp_path / "runs/prueba_final")
    monkeypatch.setattr(prueba_final, "REPORTE", tmp_path / "reports/prueba_final.md")
    return t, tmp_path


def test_ensayo_completo(ensayo, capsys):
    t, raiz = ensayo
    prueba_final.main()
    salida = capsys.readouterr().out
    assert not any(c.isdigit() for c in salida), "no debe imprimir cifras"
    r = json.loads((raiz / "runs/prueba_final/resultado.json").read_text("utf-8"))
    assert r["partidos"] == 2 * (306 + 380)
    assert r["mercados"]["ambos_marcan"]["veredicto"].startswith("sin modelo")
    # Holm sobre los cuatro mercados con modelo
    p = {m: x["p"] for m, x in r["mercados"].items() if "p" in x}
    assert len(p) == 4 and metricas.holm(p) == pytest.approx({m: r["mercados"][m]["p_holm"] for m in p})
    for m in p:
        x = r["mercados"][m]
        assert (x["veredicto"] == "supera las frecuencias") == (x["mejora_pct"] > 0 and x["p_holm"] < 0.05)
    hecho = json.loads((raiz / "runs/prueba_final/HECHO.json").read_text("utf-8"))["sha256"]
    assert len(hecho) == 3
    for archivo, h in hecho.items():
        assert datos.hashlib.sha256((raiz / archivo).read_bytes()).hexdigest() == h
    # Los pronósticos publicados reproducen la cifra del reporte
    q = pd.read_csv(raiz / "runs/prueba_final/pronosticos.csv.gz")
    a = q[(q.mercado == "1x2") & (q.ocurrio == 1)]
    assert -np.log(a.modelo).mean() == pytest.approx(r["mercados"]["1x2"]["campeon"]["log_loss"], abs=1e-6)
    assert "Prueba final" in (raiz / "reports/prueba_final.md").read_text("utf-8")


def test_no_se_repite(ensayo):
    prueba_final.main()
    with pytest.raises(SystemExit, match="no se repite"):
        prueba_final.main()


def test_un_candado_cerrado_no_gasta_la_corrida(ensayo, monkeypatch):
    def cerrado():
        raise CandadoError("cerrado")
    monkeypatch.setattr(sello, "verificar", cerrado)
    with pytest.raises(CandadoError):
        prueba_final.main()
    assert not (ensayo[1] / "runs").exists()


def test_los_datos_reservados_siguen_cerrados_hoy():
    if (datos.RAIZ / "runs/prueba_final/HECHO.json").exists():
        pytest.skip("la prueba final ya se corrió")
    with pytest.raises(CandadoError):
        sello.abrir()
    assert not (datos.RAIZ / "runs/prueba_final").exists()


def test_el_sello_publicado_corresponde_a_lo_que_hay():
    """Si algo sellado cambia antes de la aprobación, hay que volver a preparar el sello."""
    guardado = json.loads((datos.CONFIG / "sello.json").read_text("utf-8"))
    assert sello.calcular()["sha256"] == guardado["sha256"]
