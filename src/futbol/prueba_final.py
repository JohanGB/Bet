"""Prueba final (fase 7). Se corre UNA vez, con el prerregistro aprobado.

    python -m futbol.prueba_final

Pronostica 2024-25 y 2025-26 con los campeones de config/campeones.json, los compara con B0 y publica todo.
No imprime cifras mientras corre. Si runs/prueba_final/INICIADA.json existe, no vuelve a correr.
"""
from __future__ import annotations

import gzip
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from . import conteos, datos, desarrollo, escalera, metricas, modelos, sello
from .conteos import ConfigConteo
from .modelos import ConfigElo

SALIDA = datos.RAIZ / "runs" / "prueba_final"
REPORTE = datos.RAIZ / "reports" / "prueba_final.md"
MINIMO = 500  # con menos partidos, una liga y mercado es solo descriptiva


def campeones() -> dict:
    return json.loads((datos.CONFIG / "campeones.json").read_text(encoding="utf-8"))


def pronosticar(t: pd.DataFrame, mercado: str, peldano: str, c: dict) -> pd.DataFrame:
    if peldano == "elo":
        return modelos.elo_1x2(t, ConfigElo(**c))
    if peldano in ("poisson", "dixon_coles"):
        return escalera.pronosticar_goles(t, ConfigConteo(**c), peldano == "dixon_coles")[mercado]
    if peldano in ("total_poisson", "total_nb"):
        return escalera.pronosticar_total(t, mercado, ConfigConteo(**c))[peldano]
    if peldano == "gbm":
        return escalera.pronosticar_gbm(t, mercado, c["hojas"], c["desde_anterior"], (c["arboles"],))[c["arboles"]]
    raise ValueError(f"peldaño desconocido: {peldano}")


def _base(t: pd.DataFrame, mercado: str) -> pd.DataFrame:
    return modelos.b0_1x2(t) if mercado == "1x2" else modelos.b0_binario(t, mercado)


def evaluar(t: pd.DataFrame, temporadas: list[str], elegidos: dict) -> tuple[dict, pd.DataFrame]:
    """Veredictos (Holm entre mercados) y pronósticos partido a partido."""
    usar = t[t.temporada.isin(temporadas)]
    r: dict = {"temporadas": temporadas, "partidos": len(usar), "mercados": {}}
    largos, p_valores = [], {}
    for m, e in elegidos.items():
        y = escalera.observado(usar, m)
        q = y.notna().to_numpy()
        u, yy = usar[q], y[q].to_numpy(int)
        fecha = u.set_index("partido").fecha
        base = _base(t, m).loc[fecha.index]
        lb = pd.Series(metricas.log_loss(base, yy), fecha.index)
        x = {"modelo": e["peldano"], "partidos": len(yy), "b0": {"log_loss": lb.mean(),
             "brier": metricas.brier(base, yy).mean()}}
        if e["peldano"] == "b0":
            x["veredicto"] = "sin modelo útil: no se prueba"
            r["mercados"][m] = x
            continue
        p = pronosticar(t, m, e["peldano"], e["config"]).loc[fecha.index]
        lm = pd.Series(metricas.log_loss(p, yy), fecha.index)
        dm = metricas.diebold_mariano(lm, lb, fecha)
        p_valores[m] = dm.p
        x["campeon"] = {"log_loss": lm.mean(), "brier": metricas.brier(p, yy).mean()}
        if p.shape[1] == 3:
            x["b0"]["rps"], x["campeon"]["rps"] = metricas.rps(base, yy).mean(), metricas.rps(p, yy).mean()
        x["mejora_pct"] = 100 * (1 - lm.mean() / lb.mean())
        x["p"], x["fechas"] = dm.p, dm.fechas
        x["pendientes"] = {c: metricas.pendiente_calibracion(p[c], yy == i)[1] for i, c in enumerate(p.columns)}
        for por in ("liga", "temporada"):
            x[f"por_{por}"] = {"b0": desarrollo._resumen(lb, u, por), "campeon": desarrollo._resumen(lm, u, por),
                               "partidos": u[por].value_counts().to_dict()}
        r["mercados"][m] = x
        largos.append(pd.DataFrame({"partido": np.repeat(fecha.index, p.shape[1]), "mercado": m,
                                    "resultado": np.tile(p.columns, len(p)), "modelo": p.to_numpy().ravel(),
                                    "b0": base.to_numpy().ravel(),
                                    "ocurrio": (np.arange(p.shape[1]) == yy[:, None]).ravel().astype(int)}))
    for m, p in metricas.holm(p_valores).items():
        x = r["mercados"][m]
        x["p_holm"] = p
        exito = x["campeon"]["log_loss"] < x["b0"]["log_loss"] and p < 0.05
        x["veredicto"] = "supera las frecuencias" if exito else "no confirmado"
    r["descriptivo"] = _conteos(t, usar)
    return r, pd.concat(largos, ignore_index=True)


def _conteos(t: pd.DataFrame, usar: pd.DataFrame) -> dict:
    """Líneas secundarias y conteo completo con los modelos de conteo de la fase 4. Sin veredicto."""
    r, tt, ev = {}, escalera.con_tarjetas(t), datos.eventos(usar)
    for m in ("goles", "corners", "tarjetas"):
        c = escalera.ELEGIDOS[m][1]
        e = conteos.esperanzas(tt, f"{m}_l", f"{m}_v", c, "rho" if m == "goles" else "alfa").loc[usar.partido]
        y = ev[m].astype("Float64").to_numpy(float, na_value=np.nan)
        q = np.isfinite(y)
        media, y = (e.l + e.v).to_numpy()[q], y[q]
        alfa = np.zeros(len(y)) if m == "goles" else e.alfa.to_numpy()[q]
        if m == "goles":
            mat = conteos.matriz_marcadores(e.l.to_numpy()[q], e.v.to_numpy()[q], e.rho.to_numpy()[q])
        central = escalera.linea_central(usar, m)[q]
        lineas = {}
        for d in (-1, 1):
            p = (conteos.mercados_de_goles(mat, 2.5 + d)["goles"] if m == "goles"
                 else conteos.prob_encima(media, alfa, central + d))
            lineas["abajo" if d < 0 else "arriba"] = float(metricas.log_loss(p, (y > central + d).astype(int)).mean())
        if m == "goles":
            k = np.add.outer(np.arange(mat.shape[1]), np.arange(mat.shape[1]))
            masa = np.array([mat[i][k == v].sum() for i, v in enumerate(y.astype(int))])
        else:
            masa = conteos.prob_encima(media, alfa, y - 1)[:, 1] - conteos.prob_encima(media, alfa, y)[:, 1]
        r[m] = {"lineas_secundarias": lineas, "conteo_completo": float(-np.log(masa).mean())}
    return r


# ------------------------------------------------------------------------ reporte
def reporte(r: dict) -> str:
    n, miles, ligas = desarrollo._n, desarrollo._miles, datos.particion()["ligas"]
    s = ["# Prueba final", "",
         "> No es asesoría de apuestas. No se comparó con el mercado: no hay cuotas gratuitas con fecha válida.", "",
         f"Corrida única sobre {' y '.join(f'20{t[:2]}-{t[2:]}' for t in r['temporadas'])}: "
         f"{miles(r['partidos'])} partidos que ningún modelo había usado. El plan se fijó antes en "
         "[`docs/prerregistro.md`](../docs/prerregistro.md). Los resultados de esas temporadas son públicos: no es una "
         "muestra ciega.", "",
         "| mercado | modelo | log loss B0 | log loss modelo | mejora | p (Holm) | veredicto |",
         "|---|---|---|---|---|---|---|"]
    for m, x in r["mercados"].items():
        if "campeon" not in x:
            s.append(f"| {escalera.MERCADOS[m]} | — | {n(x['b0']['log_loss'])} | — | — | — | {x['veredicto']} |")
            continue
        s.append(f"| {escalera.MERCADOS[m]} | {escalera.PELDANOS[x['modelo']]} | {n(x['b0']['log_loss'])} | "
                 f"{n(x['campeon']['log_loss'])} | {n(x['mejora_pct'], 2)} % | {escalera._p(x['p_holm'])} | "
                 f"**{x['veredicto']}** |")
    s += ["", "Éxito = log loss menor que el de B0 y p ajustado < 0,05. Cualquier otra cosa es «no confirmado».", "",
          "## Calibración", "", "| mercado | pendiente (ideal 1) |", "|---|---|"]
    s += [f"| {escalera.MERCADOS[m]} | " + " / ".join(
        n(b, 2) for b in (x["pendientes"].values() if m == "1x2" else list(x["pendientes"].values())[-1:])) + " |"
        for m, x in r["mercados"].items() if "campeon" in x]
    s += ["", "## Por liga y temporada (descriptivo, sin veredicto)", ""]
    for m, x in r["mercados"].items():
        if "campeon" not in x:
            continue
        s += [f"### {escalera.MERCADOS[m]}", "", "| | partidos | B0 | modelo |", "|---|---|---|---|"]
        for por, nombre in (("liga", ligas.get), ("temporada", lambda k: f"20{k[:2]}-{k[2:]}")):
            y = x[f"por_{por}"]
            s += [f"| {nombre(k)} | {miles(y['partidos'][k])} | {n(y['b0'][k])} | {n(y['campeon'][k])} |" for k in y["b0"]]
        s.append("")
    s += ["## Líneas secundarias y conteo completo (descriptivo)", "",
          "| conteo | línea de abajo | línea de arriba | conteo completo |", "|---|---|---|---|"]
    s += [f"| {escalera.MERCADOS[m]} | {n(x['lineas_secundarias']['abajo'])} | {n(x['lineas_secundarias']['arriba'])} | "
          f"{n(x['conteo_completo'])} |" for m, x in r["descriptivo"].items()]
    return "\n".join(s) + "\n"


# ------------------------------------------------------------------------- corrida
def _escribir(ruta: Path, contenido: bytes) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_bytes(contenido)


def _json(x) -> bytes:
    return (json.dumps(x, ensure_ascii=False, indent=1, default=float) + "\n").encode()


def main() -> None:
    if (SALIDA / "INICIADA.json").exists():
        raise SystemExit("la prueba final ya se inició una vez: no se repite (ver la sección 6 del protocolo)")
    sello.verificar()                        # antes de dejar rastro: un candado cerrado no gasta la corrida
    ahora = lambda: datetime.now(timezone.utc).isoformat(timespec="seconds")
    _escribir(SALIDA / "INICIADA.json", _json({"inicio": ahora()}))
    r, pronosticos = evaluar(sello.abrir(), datos.particion()["prueba"], campeones())
    csv = pronosticos.to_csv(index=False, lineterminator="\n", float_format="%.8f").encode()
    archivos = {SALIDA / "resultado.json": _json(r), SALIDA / "pronosticos.csv.gz": gzip.compress(csv, mtime=0),
                REPORTE: reporte(r).encode()}
    for ruta, contenido in archivos.items():
        _escribir(ruta, contenido)
    _escribir(SALIDA / "HECHO.json", _json({"fin": ahora(), "sha256": {
        k.relative_to(datos.RAIZ).as_posix(): hashlib.sha256(v).hexdigest() for k, v in archivos.items()}}))
    print("terminada: lee reports/prueba_final.md")


if __name__ == "__main__":
    main()
    sys.exit(0)
