"""Peldaño 4: gradient boosting (LightGBM) con calibración posterior.

Un modelo por mercado con las cinco ligas juntas, reentrenado cada lunes con todo lo anterior. Solo la
variante sin cuotas: la fase 0 no encontró cuotas con fecha válida. Tampoco hay altitud de los estadios.
"""
from __future__ import annotations

from dataclasses import dataclass

import lightgbm as lgb
import numpy as np
import pandas as pd

from . import datos

VENTANAS = (5, 20)
ARBOLES = (60, 150)
MINIMO_CALIBRAR = 500      # pronósticos previos antes de empezar a calibrar


@dataclass(frozen=True)
class ConfigGBM:
    hojas: int
    desde_anterior: bool   # parte del pronóstico del peldaño anterior y aprende solo lo que le falta
    arboles: int

    @property
    def nombre(self) -> str:
        return (f"{self.hojas} hojas, {self.arboles} árboles, "
                f"{'sobre el peldaño anterior' if self.desde_anterior else 'desde cero'}")


# ------------------------------------------------------------------------ insumos
def insumos(t: pd.DataFrame, ocurrio: pd.DataFrame, previos: pd.DataFrame) -> pd.DataFrame:
    """Una fila por partido. Todo sale de días anteriores.

    `ocurrio`: columnas 0/1 cuya frecuencia reciente en la liga entra como insumo.
    `previos`: salidas de los peldaños anteriores, ya calculadas con origen móvil.
    """
    pares = {"goles": "goles", "tiros": "tiros", "arco": "tiros_arco", "corners": "corners"}
    lados = []
    for yo, el in (("l", "v"), ("v", "l")):
        x = pd.DataFrame({"partido": t.partido, "fecha": t.fecha, "temporada": t.temporada, "lado": yo,
                          "equipo": t.local if yo == "l" else t.visitante})
        for n, c in pares.items():
            x[f"{n}_f"], x[f"{n}_c"] = (t[f"{c}_{s}"].astype("Float64").astype(float) for s in (yo, el))
        for n, s in (("f", yo), ("c", el)):
            x[f"tarjetas_{n}"] = (t[f"amarillas_{s}"] + t[f"rojas_{s}"]).astype("Float64").astype(float)
        x["puntos"] = np.select([x.goles_f > x.goles_c, x.goles_f == x.goles_c], [3.0, 1.0], 0.0)
        lados.append(x)
    x = pd.concat(lados, ignore_index=True).sort_values(["equipo", "fecha"], ignore_index=True)
    cifras = [c for c in x if c not in ("partido", "fecha", "temporada", "lado", "equipo")]
    g = x.groupby("equipo", sort=False)
    r = pd.DataFrame({"partido": x.partido, "lado": x.lado})
    for v in VENTANAS:
        # Un equipo no juega dos veces el mismo día: correr un puesto basta para excluir el propio
        m = g[cifras].rolling(v, min_periods=1).mean().reset_index(level=0, drop=True).sort_index()
        r[[f"{c}_{v}" for c in cifras]] = m.groupby(x.equipo, sort=False).shift(1).to_numpy()
    r["descanso"] = g.fecha.diff().dt.days.clip(upper=30).to_numpy()
    r["jugados"] = x.groupby(["equipo", "temporada"]).cumcount().to_numpy()
    temporadas = sorted(set(t.temporada))
    anterior = dict(zip(temporadas[1:], temporadas))
    estuvo = set(zip(x.equipo, x.temporada))
    r["ascendido"] = [float((e, anterior.get(s)) not in estuvo) for e, s in zip(x.equipo, x.temporada)]
    ancho = r.pivot(index="partido", columns="lado")
    ancho.columns = [f"{a}_{b}" for a, b in ancho.columns]
    s = ancho.reindex(t.partido)
    s["mes"] = t.fecha.dt.month.to_numpy()
    s["liga"] = pd.Categorical(t.liga, sorted(datos.particion()["ligas"])).codes
    for c in ocurrio:
        s[f"reciente_{c}"] = frecuencia_reciente(t, ocurrio[c].to_numpy(float))
    return pd.concat([s, previos.reindex(t.partido)], axis=1)


def frecuencia_reciente(t: pd.DataFrame, y: np.ndarray, dias: int = 365) -> np.ndarray:
    """Proporción en la liga en los `dias` anteriores al del partido."""
    r = np.full(len(t), np.nan)
    dia = t.fecha.to_numpy("datetime64[D]").astype(int)
    for _, f in t.groupby("liga", sort=False).indices.items():
        f = f[np.argsort(dia[f], kind="stable")]
        d, v = dia[f], y[f]
        suma, n = np.r_[0, np.nancumsum(v)], np.r_[0, np.cumsum(np.isfinite(v))]
        a, b = np.searchsorted(d, d - dias), np.searchsorted(d, d)
        with np.errstate(invalid="ignore", divide="ignore"):
            r[f] = (suma[b] - suma[a]) / (n[b] - n[a])
    return r


# -------------------------------------------------------------------- calibración
def ajustar_calibracion(p: np.ndarray, y: np.ndarray) -> np.ndarray:
    """[pendiente, sesgo de cada clase menos la última]: p' proporcional a exp(sesgo + pendiente·log p)."""
    k = p.shape[1]
    z, b = np.log(p), np.r_[1.0, np.zeros(k - 1)]
    x = np.zeros((len(p), k, k))                     # partido, clase, parámetro
    x[:, :, 0] = z
    for j in range(k - 1):
        x[:, j, 1 + j] = 1
    for _ in range(50):
        q = _softmax(np.einsum("ijk,k->ij", x, b))
        e = np.eye(k)[y] - q
        grad = np.einsum("ij,ijk->k", e, x)
        mx = np.einsum("ij,ijk->ik", q, x)
        h = np.einsum("ij,ijk,ijl->kl", q, x, x) - mx.T @ mx
        paso = np.linalg.solve(h + 1e-9 * np.eye(k), grad)
        b = b + paso
        if np.abs(paso).max() < 1e-9:
            return b
    raise RuntimeError("la calibración no convergió")


def calibrar(p: np.ndarray, b: np.ndarray) -> np.ndarray:
    return _softmax(b[0] * np.log(p) + np.r_[b[1:], 0.0])


def _softmax(z: np.ndarray) -> np.ndarray:
    e = np.exp(z - z.max(axis=1, keepdims=True))
    return e / e.sum(axis=1, keepdims=True)


# ------------------------------------------------------------------- origen móvil
def pronosticar(t: pd.DataFrame, x: pd.DataFrame, y: pd.Series, anterior: pd.DataFrame, hojas: int,
                desde_anterior: bool, semilla: int, arboles: tuple[int, ...] = ARBOLES) -> dict[int, pd.DataFrame]:
    """Pronósticos calibrados desde la cuarta temporada, uno por cada cantidad de árboles.

    `y` es la columna que ocurrió (NaN si falta). Entrena desde la tercera temporada, la primera con
    pronósticos del peldaño anterior.
    """
    k = anterior.shape[1]
    temporadas = sorted(set(t.temporada))
    s = t.temporada.map({a: i for i, a in enumerate(temporadas)}).to_numpy()
    dia = (t.fecha - pd.Timestamp("2000-01-03")).dt.days.to_numpy()
    lunes = dia - dia % 7
    yy, xx = y.to_numpy(float), x.to_numpy(float)
    base = np.log(anterior.reindex(t.partido).to_numpy(float))
    z0 = base[:, 1] - base[:, 0] if k == 2 else base           # margen inicial de LightGBM
    sirve = np.isfinite(yy) & (s >= 2)
    parametros = {
        "objective": "binary" if k == 2 else "multiclass", **({} if k == 2 else {"num_class": k}),
        "num_leaves": hojas, "learning_rate": 0.06, "min_data_in_leaf": 100, "feature_fraction": 0.5,
        "bagging_fraction": 0.7, "bagging_freq": 1, "lambda_l2": 10.0, "max_bin": 63, "seed": semilla,
        "deterministic": True, "force_col_wise": True, "num_threads": 1, "verbosity": -1,
        "boost_from_average": not desde_anterior}
    crudo = {n: np.full((len(t), k), np.nan) for n in arboles}
    final = {n: np.full((len(t), k), np.nan) for n in arboles}
    for semana in np.unique(lunes[s >= 3]):
        esta = np.flatnonzero((lunes == semana) & (s >= 3))
        e = np.flatnonzero(sirve & (dia < semana))
        d = lgb.Dataset(xx[e], yy[e], init_score=(z0[e].ravel("F") if desde_anterior else None),
                        categorical_feature=[x.columns.get_loc("liga")], free_raw_data=True)
        m = lgb.train(parametros, d, max(arboles))
        for n in arboles:
            z = m.predict(xx[esta], num_iteration=n, raw_score=True)
            z = z + z0[esta] if desde_anterior else z
            p = _softmax(np.column_stack([np.zeros(len(z)), z]) if k == 2 else z)
            crudo[n][esta] = p
            previos = np.flatnonzero(np.isfinite(crudo[n][:, 0]) & (dia < semana) & np.isfinite(yy))
            final[n][esta] = (calibrar(p, ajustar_calibracion(crudo[n][previos], yy[previos].astype(int)))
                              if len(previos) >= MINIMO_CALIBRAR else p)
    return {n: pd.DataFrame(v, index=pd.Index(t.partido, name="partido"), columns=anterior.columns)
            for n, v in final.items()}
