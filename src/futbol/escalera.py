"""Compara los peldaños de cada mercado y aplica los descartes de la sección 5 del protocolo.

Uso: python -m futbol.escalera
Escribe runs/desarrollo/escalera.json y reports/desarrollo_escalera.md. Los pronósticos quedan en
runs/desarrollo/cache/ (fuera de git) para no repetir el cálculo; se borran solos si cambia el código.
"""
from __future__ import annotations

import hashlib
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from . import conteos, datos, desarrollo, gbm, metricas, modelos
from .conteos import ConfigConteo
from .gbm import ConfigGBM
from .modelos import ConfigElo

MERCADOS = {"1x2": "Quién gana (1X2)", "goles": "Más/menos 2,5 goles", "ambos_marcan": "Ambos marcan",
            "corners": "Córners", "tarjetas": "Tarjetas"}
GOLES = ("1x2", "goles", "ambos_marcan")
TOTALES = ("corners", "tarjetas")
SIGMAS_GOLES, SIGMAS_TOTALES = (0.15, 0.25, 0.40), (0.05, 0.10, 0.20)
# Listas cerradas, escritas en docs/decisiones.md (punto 16) antes de correr.
POISSON = [ConfigConteo(None, s) for s in SIGMAS_GOLES]
DIXON_COLES = [ConfigConteo(v, s) for v in (180, 365, 730, 1460) for s in SIGMAS_GOLES]
TOTAL = [ConfigConteo(v, s) for v in (365, 730, 1460) for s in SIGMAS_TOTALES]
# Ganadores de las fases 3 y 4: de ellos salen los insumos de gradient boosting (punto 22).
ELO_ELEGIDO = ConfigElo(10, 65, True, 0.1)
ELEGIDOS = {"1x2": ("dixon_coles", ConfigConteo(365, 0.40)), "goles": ("dixon_coles", ConfigConteo(365, 0.15)),
            "ambos_marcan": ("dixon_coles", ConfigConteo(730, 0.15)),
            "corners": ("total_nb", ConfigConteo(365, 0.10)), "tarjetas": ("total_poisson", ConfigConteo(365, 0.20))}
GBM = [(h, d) for h in (4, 8) for d in (False, True)]          # hojas, parte del peldaño anterior
PELDANOS = {"elo": "1. Elo", "poisson": "2a. Poisson", "dixon_coles": "2b. Dixon-Coles",
            "total_poisson": "3. Poisson del total", "total_nb": "3. Binomial negativa",
            "gbm": "4. Gradient boosting"}
CACHE = datos.RAIZ / "runs" / "desarrollo" / "cache"


# ------------------------------------------------------------------ pronósticos
def con_tarjetas(t: pd.DataFrame) -> pd.DataFrame:
    return t.assign(tarjetas_l=t.amarillas_l + t.rojas_l, tarjetas_v=t.amarillas_v + t.rojas_v)


def linea_central(t: pd.DataFrame, mercado: str) -> np.ndarray:
    x = datos.lineas()[mercado]
    return np.full(len(t), x["central"]) if "central" in x else t.liga.map(
        {k: v["central"] for k, v in x.items()}).to_numpy(float)


def pronosticar_goles(t: pd.DataFrame, c: ConfigConteo, dixon_coles: bool) -> dict[str, pd.DataFrame]:
    e = conteos.esperanzas(t, "goles_l", "goles_v", c, "rho")
    q = e.notna().all(axis=1).to_numpy()
    m = conteos.matriz_marcadores(e.l[q].to_numpy(), e.v[q].to_numpy(),
                                  e.rho[q].to_numpy() if dixon_coles else None)
    return {k: _tabla(p, q, e.index) for k, p in conteos.mercados_de_goles(m).items()}


def pronosticar_total(t: pd.DataFrame, mercado: str, c: ConfigConteo) -> dict[str, pd.DataFrame]:
    e = conteos.esperanzas(con_tarjetas(t), f"{mercado}_l", f"{mercado}_v", c, "alfa")
    q = e.notna().all(axis=1).to_numpy()
    media, linea = (e.l + e.v)[q].to_numpy(), linea_central(t, mercado)[q]
    return {"total_poisson": _tabla(conteos.prob_encima(media, 0.0, linea), q, e.index),
            "total_nb": _tabla(conteos.prob_encima(media, e.alfa[q].to_numpy(), linea), q, e.index)}


def _tabla(p: np.ndarray, q: np.ndarray, indice: pd.Index) -> pd.DataFrame:
    r = pd.DataFrame(np.nan, index=indice, columns=modelos.CLASES if p.shape[1] == 3 else ["no", "si"])
    r.iloc[np.flatnonzero(q)] = p
    return r


def pronosticar_elegido(t: pd.DataFrame, mercado: str) -> pd.DataFrame:
    """El campeón de la fase 4 en ese mercado."""
    peldano, c = ELEGIDOS[mercado]
    if mercado in GOLES:
        return pronosticar_goles(t, c, True)[mercado]
    return pronosticar_total(t, mercado, c)[peldano]


def insumos_gbm(t: pd.DataFrame, mercado: str, anterior: pd.DataFrame) -> pd.DataFrame:
    y = observado(t, mercado)
    if mercado == "1x2":
        reciente = pd.DataFrame({c: (y == i).astype(float) for i, c in enumerate(modelos.CLASES)})
    else:
        reciente = y.to_frame("si")
    previos = [modelos.diferencias_elo(t, ELO_ELEGIDO).rename("elo"), anterior.iloc[:, 1:].add_prefix("anterior_")]
    tt = con_tarjetas(t)
    for m, conteo in (("1x2", "goles"), ("corners", "corners"), ("tarjetas", "tarjetas")):
        e = conteos.esperanzas(tt, f"{conteo}_l", f"{conteo}_v", ELEGIDOS[m][1], "rho" if m == "1x2" else "alfa")
        previos.append(e[["l", "v"]].add_prefix(f"esperanza_{conteo}_"))
    return gbm.insumos(t, reciente, pd.concat(previos, axis=1))


def pronosticar_gbm(t: pd.DataFrame, mercado: str, hojas: int, desde_anterior: bool,
                    arboles: tuple[int, ...] = gbm.ARBOLES) -> dict[int, pd.DataFrame]:
    anterior = pronosticar_elegido(t, mercado)
    return gbm.pronosticar(t, insumos_gbm(t, mercado, anterior), observado(t, mercado), anterior, hojas,
                           desde_anterior, datos.particion()["semilla"], arboles)


def _huella(tipo: str) -> str:
    h = hashlib.sha256()
    for f in ("conteos.py", "datos.py", "modelos.py", *(("gbm.py",) if tipo == "gbm" else ())):
        h.update(Path(__file__).with_name(f).read_bytes())
    for f in ("particion.json", "lineas.json", "equipos.csv"):
        h.update((datos.CONFIG / f).read_bytes())
    return h.hexdigest()[:16]


def _calcular(tarea: tuple) -> dict[str, pd.DataFrame]:
    tipo, *resto = tarea
    archivo = CACHE / f"{_huella(tipo)}-{hashlib.sha256(repr(tarea).encode()).hexdigest()[:16]}.pkl"
    if archivo.exists():
        return pd.read_pickle(archivo)
    t = datos.cargar_desarrollo()
    if tipo == "elo":
        r = {"1x2": modelos.elo_1x2(t, resto[0])}
    elif tipo in ("poisson", "dixon_coles"):
        r = pronosticar_goles(t, resto[0], tipo == "dixon_coles")
    elif tipo == "gbm":
        r = {ConfigGBM(resto[1], resto[2], n).nombre: p for n, p in pronosticar_gbm(t, *resto).items()}
    else:
        r = pronosticar_total(t, resto[0], resto[1])
    archivo.parent.mkdir(parents=True, exist_ok=True)
    pd.to_pickle(r, archivo)
    return r


def candidatos() -> dict[str, dict[str, list[tuple[str, pd.DataFrame]]]]:
    """mercado -> peldaño -> [(nombre de la configuración, pronósticos)]"""
    tareas = ([("elo", c) for c in desarrollo.REJILLA] + [("poisson", c) for c in POISSON]
              + [("dixon_coles", c) for c in DIXON_COLES] + [("total", m, c) for m in TOTALES for c in TOTAL]
              + [("gbm", m, h, d) for m in MERCADOS for h, d in GBM])
    with ProcessPoolExecutor(2) as ex:
        hechos = list(ex.map(_calcular, tareas))
    r: dict = {m: {} for m in MERCADOS}
    for tarea, salida in zip(tareas, hechos):
        if tarea[0] == "gbm":
            r[tarea[1]].setdefault("gbm", []).extend(salida.items())
            continue
        nombre = tarea[-1].nombre
        for clave, p in salida.items():
            mercado, peldano = (tarea[1], clave) if tarea[0] == "total" else (clave, tarea[0])
            r[mercado].setdefault(peldano, []).append((nombre, p))
    return r


# --------------------------------------------------------------------- descartes
def comparar(base: pd.DataFrame, peldanos: dict[str, list[tuple[str, pd.DataFrame]]], y: np.ndarray,
             fecha: pd.Series) -> dict:
    """Aplica en orden los criterios de descarte. `y` es la columna que ocurrió."""
    perdida = lambda p: pd.Series(metricas.log_loss(p.loc[fecha.index], y), fecha.index)
    lb = perdida(base)
    r = {"partidos": len(y), "b0": {"log_loss": lb.mean()}, "peldanos": {}, "campeon": "b0"}
    mejores = {}
    for k, lista in peldanos.items():
        todas = [(n, float(perdida(p).mean())) for n, p in lista]
        i = int(np.argmin([x for _, x in todas]))
        p = lista[i][1].loc[fecha.index]
        mejores[k] = perdida(p)
        dm = metricas.diebold_mariano(mejores[k], lb, fecha)
        pend = {c: metricas.pendiente_calibracion(p[c], y == j)[1] for j, c in enumerate(p.columns)
                if (y == j).sum() >= 500}
        r["peldanos"][k] = {
            "config": todas[i][0], "log_loss": mejores[k].mean(), "p_b0": dm.p, "pendientes": pend,
            "brier": metricas.brier(p, y).mean(),
            "configuraciones": [{"config": n, "log_loss": x} for n, x in todas]}
        if p.shape[1] == 3:
            r["peldanos"][k]["rps"] = metricas.rps(p, y).mean()
    ajustados = metricas.holm({k: x["p_b0"] for k, x in r["peldanos"].items()})
    for k, x in r["peldanos"].items():
        x["p_b0_holm"] = ajustados[k]
        if not (x["log_loss"] < lb.mean() and ajustados[k] < 0.05):
            x["resultado"] = "descartado: no supera a B0"
        elif not all(0.8 <= b <= 1.2 for b in x["pendientes"].values()):
            x["resultado"] = "descartado: mal calibrado"
        elif r["campeon"] == "b0":
            x["resultado"], r["campeon"] = "avanza", k
        else:
            rival = r["campeon"]
            dm = metricas.diebold_mariano(mejores[k], mejores[rival], fecha)
            x["rival_anterior"], x["p_anterior"] = rival, dm.p
            if dm.diferencia < 0 and dm.p < 0.05:
                x["resultado"], r["campeon"] = "avanza", k
            else:
                x["resultado"] = "no avanza: no supera al anterior"
    return r


def observado(t: pd.DataFrame, mercado: str) -> pd.Series:
    """Columna que ocurrió, o NaN si falta el dato."""
    if mercado == "1x2":
        return datos.eventos(t)["1x2"].map({c: i for i, c in enumerate(modelos.CLASES)}).astype(float)
    return modelos.ocurrio(t, mercado)


def correr(cand: dict | None = None) -> tuple[dict, pd.DataFrame]:
    t = datos.cargar_desarrollo()
    usar = t[desarrollo.evaluables(t)]
    cand = cand or candidatos()
    r, tramos = {}, []
    for m in MERCADOS:
        base = modelos.b0_1x2(t) if m == "1x2" else modelos.b0_binario(t, m)
        y = observado(usar, m)
        q = y.notna().to_numpy()
        yy, fecha = y[q].to_numpy(int), usar[q].set_index("partido").fecha
        r[m] = comparar(base, cand[m], yy, fecha)
        r[m]["reciente"] = float(metricas.log_loss(reciente(t, m).loc[fecha.index], yy).mean())
        if r[m]["campeon"] != "b0":
            nombre = r[m]["peldanos"][r[m]["campeon"]]["config"]
            p = dict(cand[m][r[m]["campeon"]])[nombre].loc[fecha.index]
            for i, c in enumerate(p.columns):
                if p.shape[1] == 3 or c == "si":
                    f = metricas.fiabilidad(p[c], yy == i, fecha.to_numpy(), datos.particion()["semilla"])
                    tramos.append(f.assign(mercado=m, clase=c))
    return r, pd.concat(tramos, ignore_index=True)


def reciente(t: pd.DataFrame, mercado: str) -> pd.DataFrame:
    """Frecuencia de la liga en los últimos 365 días. Descriptiva: no es rival (punto 27)."""
    y = observado(t, mercado)
    if mercado == "1x2":
        p = np.column_stack([gbm.frecuencia_reciente(t, (y == i).astype(float).to_numpy()) for i in range(3)])
    else:
        si = gbm.frecuencia_reciente(t, y.to_numpy())
        p = np.column_stack([1 - si, si])
    return _tabla(p, np.ones(len(t), bool), pd.Index(t.partido, name="partido"))


# ----------------------------------------------------------------------- reporte
def _p(x: float) -> str:
    return "< 0,0001" if x < 1e-4 else desarrollo._n(x)


def reporte(r: dict) -> str:
    n, miles = desarrollo._n, desarrollo._miles
    nombre = lambda k: "B0 (sin modelo útil)" if k == "b0" else PELDANOS[k]
    s = ["# Escalera de modelos en desarrollo", "",
         "> No es asesoría de apuestas. Son cifras de **desarrollo**: sirven para elegir, no para concluir. La de "
         "cada ganador es optimista, porque se escogió sobre estos mismos partidos. Las temporadas 2024-25 y "
         "2025-26 siguen cerradas.", "",
         "2009-10 a 2023-24, cinco ligas. Generado por `python -m futbol.escalera`. Menor log loss es mejor.", "",
         "| mercado | campeón | B0 | solo datos recientes | campeón | mejora |", "|---|---|---|---|---|---|"]
    for m, x in r.items():
        c = x["b0"] if x["campeon"] == "b0" else x["peldanos"][x["campeon"]]
        mejora = 100 * (1 - c["log_loss"] / x["b0"]["log_loss"])
        s.append(f"| {MERCADOS[m]} | {nombre(x['campeon'])} | {n(x['b0']['log_loss'])} | {n(x['reciente'])} | "
                 f"{n(c['log_loss'])} | {n(mejora, 2)} % |")
    s += ["", "«Solo datos recientes» es la frecuencia de la liga en el último año, sin mirar los equipos. No es rival: "
          "muestra cuánto de la mejora no viene de conocerlos.", "",
          "![Calibración de los campeones](figuras/fiabilidad_campeones.png)"]
    for m, x in r.items():
        s += ["", f"## {MERCADOS[m]}", "", f"{miles(x['partidos'])} partidos. B0: {n(x['b0']['log_loss'])}.", "",
              "| peldaño | mejor configuración | log loss | p frente a B0 (Holm) | p frente al anterior | "
              "calibración | resultado |", "|---|---|---|---|---|---|---|"]
        for k, q in x["peldanos"].items():
            pend = " / ".join(n(b, 2) for b in (q["pendientes"].values() if m == "1x2"
                                              else list(q["pendientes"].values())[-1:]))
            anterior = f"{_p(q['p_anterior'])} ({PELDANOS[q['rival_anterior']]})" if "p_anterior" in q else "—"
            s.append(f"| {PELDANOS[k]} | {q['config']} | {n(q['log_loss'])} | {_p(q['p_b0_holm'])} | {anterior} | "
                     f"{pend} | {q['resultado']} |")
    s += ["", "Calibración: pendiente ideal 1, se acepta de 0,8 a 1,2. En 1X2, local / empate / visitante.", "",
          "## Todas las configuraciones", ""]
    for m, x in r.items():
        s += [f"### {MERCADOS[m]}", "", "| peldaño | configuración | log loss |", "|---|---|---|"]
        s += [f"| {PELDANOS[k]} | {c['config']} | {n(c['log_loss'], 5)} |" for k, q in x["peldanos"].items()
              for c in sorted(q["configuraciones"], key=lambda c: c["log_loss"])]
        s.append("")
    return "\n".join(s)


def figura(tramos: pd.DataFrame, destino: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    titulos = {("1x2", "L"): "Gana el local", ("1x2", "E"): "Empate", ("1x2", "V"): "Gana el visitante",
               ("goles", "si"): "Más de 2,5 goles", ("ambos_marcan", "si"): "Ambos marcan",
               ("corners", "si"): "Más córners que la línea", ("tarjetas", "si"): "Más tarjetas que la línea"}
    claves = [k for k in titulos if ((tramos.mercado == k[0]) & (tramos.clase == k[1])).any()]
    fig, ejes = plt.subplots(2, 4, figsize=(12, 6.4), sharex=True, sharey=True)
    for eje in ejes.flat[len(claves):]:
        eje.set_visible(False)
    for eje, k in zip(ejes.flat, claves):
        g = tramos[(tramos.mercado == k[0]) & (tramos.clase == k[1])]
        eje.plot([0, 100], [0, 100], color="#8a8f98", lw=1, ls=(0, (4, 3)))
        for ok, color in ((True, "#1f6f8b"), (False, "#b9bec6")):
            q = g[g.con_veredicto == ok]
            eje.errorbar(100 * q.pronosticado, 100 * q.observado,
                         yerr=100 * np.vstack([q.observado - q.bajo, q.alto - q.observado]).clip(0),
                         fmt="o", ms=4.5, lw=1.3, color=color)
        eje.set_title(titulos[k], fontsize=10.5)
        eje.set(xlim=(0, 100), ylim=(0, 100), aspect="equal")
        eje.grid(color="#e6e8eb", lw=0.6)
        eje.spines[["top", "right"]].set_visible(False)
        eje.tick_params(labelbottom=True)
    fig.supxlabel("Pronosticado (%)", fontsize=10)
    fig.supylabel("Ocurrió (%)", fontsize=10)
    fig.tight_layout(h_pad=2.2)
    fig.savefig(destino, dpi=140, metadata={"Software": None})


def guardar(r: dict, tramos: pd.DataFrame) -> None:
    figura(tramos, datos.RAIZ / "reports/figuras/fiabilidad_campeones.png")
    tramos.to_csv(datos.RAIZ / "runs/desarrollo/escalera_fiabilidad.csv", index=False, lineterminator="\n",
                  float_format="%.6f")
    (datos.RAIZ / "runs/desarrollo/escalera.json").write_text(
        json.dumps(r, ensure_ascii=False, indent=1, default=float) + "\n", encoding="utf-8", newline="\n")
    (datos.RAIZ / "reports/desarrollo_escalera.md").write_text(reporte(r), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    guardar(*correr())
    sys.exit(0)
