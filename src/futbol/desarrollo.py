"""Fase 3: B0 y Elo en desarrollo, con la rejilla completa.

Uso: python -m futbol.desarrollo
Escribe runs/desarrollo/fase3.json, reports/desarrollo_fase3.md y la figura de fiabilidad.
"""
from __future__ import annotations

import json
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict

import numpy as np
import pandas as pd

from . import datos, metricas, modelos
from .modelos import CLASES, ConfigElo

# Lista cerrada, escrita en docs/decisiones.md (punto 12) antes de correr. Máximo 20.
REJILLA = [ConfigElo(k, 65, g, r) for k in (10, 20, 30) for g in (False, True) for r in (0.1, 0.3)]
REJILLA += [ConfigElo(20, h, g, 0.3) for h in (40, 90) for g in (False, True)]
BINARIOS = ("goles", "ambos_marcan", "corners", "tarjetas")
NOMBRES = {"goles": "Más/menos goles", "ambos_marcan": "Ambos marcan", "corners": "Córners",
           "tarjetas": "Tarjetas"}


def evaluables(t: pd.DataFrame) -> pd.Series:
    """Desde la cuarta temporada: las tres primeras solo entrenan."""
    return ~t.temporada.isin(datos.particion()["solo_entrenan"])


def _elo(c: ConfigElo) -> pd.DataFrame:
    return modelos.elo_1x2(datos.cargar_desarrollo(), c)


def _resumen(perdida: pd.Series, t: pd.DataFrame, por: str) -> dict:
    return perdida.groupby(t.set_index("partido")[por].reindex(perdida.index)).mean().round(5).to_dict()


def correr() -> tuple[dict, pd.DataFrame]:
    t = datos.cargar_desarrollo()
    usar = t[evaluables(t)]
    fecha = usar.set_index("partido").fecha
    clase = datos.eventos(usar)["1x2"].map({c: i for i, c in enumerate(CLASES)}).to_numpy(int)
    base = modelos.b0_1x2(t).loc[usar.partido]
    ll_base = pd.Series(metricas.log_loss(base, clase), base.index)

    with ProcessPoolExecutor(2) as ex:
        elos = [e.loc[usar.partido] for e in ex.map(_elo, REJILLA)]
    rejilla = [{**asdict(c), "log_loss": float(metricas.log_loss(e, clase).mean())}
               for c, e in zip(REJILLA, elos)]
    mejor = int(np.argmin([r["log_loss"] for r in rejilla]))
    elo = elos[mejor]
    ll_elo = pd.Series(metricas.log_loss(elo, clase), elo.index)
    dm = metricas.diebold_mariano(ll_elo, ll_base, fecha)
    pendientes = {c: metricas.pendiente_calibracion(elo[c], clase == i)[1] for i, c in enumerate(CLASES)}
    casos = {c: int((clase == i).sum()) for i, c in enumerate(CLASES)}
    calibrado = all(0.8 <= pendientes[c] <= 1.2 for c in CLASES if casos[c] >= 500)
    supera = bool(ll_elo.mean() < ll_base.mean() and dm.p < 0.05)

    r = {
        "partidos": len(usar), "fechas": dm.fechas, "temporadas": sorted(set(usar.temporada)),
        "1x2": {
            "b0": {"log_loss": ll_base.mean(), "brier": metricas.brier(base, clase).mean(),
                   "rps": metricas.rps(base, clase).mean()},
            "elo": {"config": asdict(REJILLA[mejor]), "nombre": REJILLA[mejor].nombre,
                    "log_loss": ll_elo.mean(), "brier": metricas.brier(elo, clase).mean(),
                    "rps": metricas.rps(elo, clase).mean()},
            "dm": asdict(dm), "pendientes": pendientes, "casos": casos,
            "supera_a_b0": supera, "calibrado": calibrado, "avanza": supera and calibrado,
            "por_liga": {"b0": _resumen(ll_base, usar, "liga"), "elo": _resumen(ll_elo, usar, "liga")},
            "por_temporada": {"b0": _resumen(ll_base, usar, "temporada"),
                              "elo": _resumen(ll_elo, usar, "temporada")},
            "sin_publico": {"b0": _resumen(ll_base, usar, "episodio")[True],
                            "elo": _resumen(ll_elo, usar, "episodio")[True]},
        },
        "rejilla": rejilla, "b0": {},
    }
    for m in BINARIOS:
        y, p = modelos.ocurrio(usar, m), modelos.b0_binario(t, m).loc[usar.partido]
        hay = y.notna().to_numpy()
        yy, pp = y[hay].to_numpy(int), p[hay]
        ll = pd.Series(metricas.log_loss(pp, yy), pp.index)
        r["b0"][m] = {"partidos": int(hay.sum()), "frecuencia": float(yy.mean()), "log_loss": ll.mean(),
                      "brier": metricas.brier(pp, yy).mean(), "por_liga": _resumen(ll, usar, "liga")}
    tramos = []
    for i, c in enumerate(CLASES):
        f = metricas.fiabilidad(elo[c], clase == i, fecha.to_numpy(), datos.particion()["semilla"])
        tramos.append(f.assign(clase=c))
    return r, pd.concat(tramos, ignore_index=True)


# ------------------------------------------------------------------- reporte
def _n(x: float, d: int = 4) -> str:
    return f"{x:.{d}f}".replace(".", ",")


def _miles(x: int) -> str:
    return f"{x:,}".replace(",", ".")


def _lectura(r: dict) -> list[str]:
    """Avisos que salen de los números, no de una opinión."""
    c, avisos = r["1x2"]["elo"]["config"], []
    bordes = [n for k, n in (("k", "K"), ("regresion", "la regresión"))
              if c[k] in (min(x[k] for x in r["rejilla"]), max(x[k] for x in r["rejilla"]))]
    if bordes:
        avisos.append(f"- La ganadora quedó en el borde de la rejilla en {' y '.join(bordes)}: podría haber un valor "
                      "mejor por fuera. La rejilla era cerrada y no se amplía después de ver el resultado.")
    if min(r["1x2"]["pendientes"].values()) < 1:
        avisos.append("- Una pendiente menor que 1 indica exceso de confianza: los favoritos ganan algo menos de lo "
                      "que dice el modelo.")
    return [*avisos, ""] if avisos else []


def reporte(r: dict) -> str:
    x, ligas = r["1x2"], datos.particion()["ligas"]
    mejora = 100 * (1 - x["elo"]["log_loss"] / x["b0"]["log_loss"])
    p = "menor que 0,0001" if x["dm"]["p"] < 1e-4 else _n(x["dm"]["p"])
    veredicto = ("**Elo avanza al peldaño siguiente.**" if x["avanza"]
                 else "**Elo queda descartado** según la sección 5 del protocolo.")
    s = [
        "# Fase 3: bases y Elo en desarrollo", "",
        "> No es asesoría de apuestas. Son cifras de **desarrollo**: sirven para elegir, no para concluir. "
        "La del ganador es optimista, porque se escogió sobre estos mismos partidos. Las temporadas "
        "2024-25 y 2025-26 siguen cerradas.", "",
        f"{_miles(r['partidos'])} partidos de cinco ligas, 2009-10 a 2023-24. Cada uno se pronosticó solo "
        "con lo jugado hasta el día anterior. Generado por `python -m futbol.desarrollo`.", "",
        "## Quién gana (1X2)", "",
        "| modelo | log loss | Brier | RPS |", "|---|---|---|---|",
        *[f"| {n} | {_n(x[k]['log_loss'])} | {_n(x[k]['brier'])} | {_n(x[k]['rps'])} |"
          for k, n in (("b0", "B0, frecuencias de la liga"), ("elo", f"Elo ({x['elo']['nombre']})"))], "",
        f"Elo mejora el log loss un **{_n(mejora, 1)} %** frente a B0 (Diebold-Mariano unilateral, "
        f"p {p}, {_miles(r['fechas'])} fechas). {veredicto}", "",
        "Pendiente de calibración (ideal 1, se acepta de 0,8 a 1,2): "
        + "; ".join(f"{n} {_n(x['pendientes'][c], 2)}" for c, n in
                    (("L", "local"), ("E", "empate"), ("V", "visitante"))) + ".", "",
        "![Fiabilidad de Elo](figuras/fiabilidad_elo.png)", "",
        *_lectura(r),
        "| liga | B0 | Elo |", "|---|---|---|",
        *[f"| {n} | {_n(x['por_liga']['b0'][k])} | {_n(x['por_liga']['elo'][k])} |" for k, n in ligas.items()],
        f"| Temporadas con partidos sin público (2019-20 y 2020-21) | {_n(x['sin_publico']['b0'])} | "
        f"{_n(x['sin_publico']['elo'])} |", "",
        "## Rejilla completa de Elo", "",
        "| K | ventaja de local | pesa goleadas | regresión | log loss |", "|---|---|---|---|---|",
        *[f"| {c['k']} | {c['local']} | {'sí' if c['por_goles'] else 'no'} | {_n(c['regresion'], 1)} | "
          f"{_n(c['log_loss'], 5)} |" for c in sorted(r["rejilla"], key=lambda c: c["log_loss"])], "",
        "## La vara de los otros mercados (B0)", "",
        "Es lo que tendrán que superar los modelos de las fases 4 y 5.", "",
        "| mercado | partidos | frecuencia de «más» o «sí» | log loss | Brier |", "|---|---|---|---|---|",
        *[f"| {NOMBRES[m]} | {_miles(b['partidos'])} | {_n(100 * b['frecuencia'], 1)} % | "
          f"{_n(b['log_loss'])} | {_n(b['brier'])} |" for m, b in r["b0"].items()], "",
        "Como referencia, decir siempre 50 % da un log loss de 0,6931.", "",
        "## Log loss de 1X2 por temporada", "", "| temporada | B0 | Elo |", "|---|---|---|",
        *[f"| 20{k[:2]}-{k[2:]} | {_n(v)} | {_n(x['por_temporada']['elo'][k])} |"
          for k, v in x["por_temporada"]["b0"].items()],
    ]
    return "\n".join(s) + "\n"


def figura(tramos: pd.DataFrame, destino) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ejes = plt.subplots(1, 3, figsize=(10, 3.7), sharey=True)
    for eje, (c, titulo) in zip(ejes, (("L", "Gana el local"), ("E", "Empate"), ("V", "Gana el visitante"))):
        g = tramos[tramos.clase == c]
        eje.plot([0, 100], [0, 100], color="#8a8f98", lw=1, ls=(0, (4, 3)))
        for ok, color in ((True, "#1f6f8b"), (False, "#b9bec6")):
            q = g[g.con_veredicto == ok]
            eje.errorbar(100 * q.pronosticado, 100 * q.observado,
                         yerr=100 * np.vstack([q.observado - q.bajo, q.alto - q.observado]).clip(0),
                         fmt="o", ms=5, lw=1.4, color=color)
        eje.set(title=titulo, xlim=(0, 100), ylim=(0, 100), xlabel="Pronosticado (%)")
        eje.set_aspect("equal")
        eje.grid(color="#e6e8eb", lw=0.6)
        eje.spines[["top", "right"]].set_visible(False)
    ejes[0].set_ylabel("Ocurrió (%)")
    fig.tight_layout()
    destino.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(destino, dpi=150, metadata={"Software": None})


def main() -> None:
    r, tramos = correr()
    salida = datos.RAIZ / "runs" / "desarrollo"
    salida.mkdir(parents=True, exist_ok=True)
    (salida / "fase3.json").write_text(
        json.dumps(r, ensure_ascii=False, indent=1, default=float) + "\n", encoding="utf-8", newline="\n")
    tramos.to_csv(salida / "fase3_fiabilidad.csv", index=False, lineterminator="\n", float_format="%.6f")
    (datos.RAIZ / "reports").mkdir(exist_ok=True)
    (datos.RAIZ / "reports" / "desarrollo_fase3.md").write_text(reporte(r), encoding="utf-8", newline="\n")
    figura(tramos, datos.RAIZ / "reports" / "figuras" / "fiabilidad_elo.png")


if __name__ == "__main__":
    main()
