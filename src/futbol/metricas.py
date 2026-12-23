"""Métricas y comparaciones de la sección 5 del protocolo. Menor es mejor."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy import stats


def _validar(p: np.ndarray, y: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """`p`: una fila por partido y una columna por resultado. `y`: columna que ocurrió."""
    p, y = np.asarray(p, float), np.asarray(y, int)
    if p.ndim != 2 or len(p) != len(y):
        raise ValueError("dimensiones que no coinciden")
    if not np.isfinite(p).all() or (p < 0).any() or not np.allclose(p.sum(axis=1), 1, atol=1e-9):
        raise ValueError("las probabilidades deben ser finitas, no negativas y sumar 1")
    return p, y


def log_loss(p: np.ndarray, y: np.ndarray) -> np.ndarray:
    """Pérdida de cada partido. Una probabilidad 0 a lo que ocurrió cuesta infinito: no se recorta."""
    p, y = _validar(p, y)
    with np.errstate(divide="ignore"):
        return -np.log(p[np.arange(len(y)), y])


def brier(p: np.ndarray, y: np.ndarray) -> np.ndarray:
    p, y = _validar(p, y)
    return ((p - np.eye(p.shape[1])[y]) ** 2).sum(axis=1)


def rps(p: np.ndarray, y: np.ndarray) -> np.ndarray:
    """Respeta el orden de las columnas: local, empate, visitante."""
    p, y = _validar(p, y)
    d = np.cumsum(p - np.eye(p.shape[1])[y], axis=1)[:, :-1]
    return (d**2).sum(axis=1) / (p.shape[1] - 1)


# ------------------------------------------------------------- Diebold-Mariano
@dataclass(frozen=True)
class DM:
    diferencia: float  # pérdida del modelo menos la del rival, por partido
    estadistico: float
    p: float           # unilateral: el modelo pierde menos que el rival
    fechas: int


def diebold_mariano(modelo: pd.Series, rival: pd.Series, fecha: pd.Series) -> DM:
    """Diferencia promediada por fecha; varianza HAC de Bartlett; corrección HLN.

    `modelo` y `rival` van indexadas por partido y deben traer exactamente los mismos.
    """
    if not modelo.index.is_unique or not modelo.index.equals(rival.index):
        raise ValueError("los modelos se comparan sobre los mismos partidos")
    d = modelo - rival
    por_fecha = d.groupby(fecha.reindex(d.index)).mean().sort_index().to_numpy(float)
    n = len(por_fecha)
    e = por_fecha - por_fecha.mean()
    rezagos = min(int(4 * (n / 100) ** (2 / 9)), n - 1)
    varianza = e @ e / n
    for k in range(1, rezagos + 1):
        varianza += 2 * (1 - k / (rezagos + 1)) * (e[k:] @ e[:-k]) / n
    if varianza <= 0:
        return DM(float(d.mean()), 0.0, 1.0, n)
    # Harvey-Leybourne-Newbold con horizonte 1: factor raíz((n - 1) / n) y t de n - 1 grados
    t = por_fecha.mean() / np.sqrt(varianza / n) * np.sqrt((n - 1) / n)
    return DM(float(d.mean()), float(t), float(stats.t.cdf(t, n - 1)), n)


def holm(p: dict[str, float]) -> dict[str, float]:
    """p ajustados de Holm, en el orden de entrada."""
    ajustado, maximo = {}, 0.0
    for i, (k, v) in enumerate(sorted(p.items(), key=lambda x: x[1])):
        maximo = max(maximo, min(1.0, (len(p) - i) * v))
        ajustado[k] = maximo
    return {k: ajustado[k] for k in p}


# ----------------------------------------------------------------- calibración
def pendiente_calibracion(p: np.ndarray, ocurrio: np.ndarray) -> tuple[float, float]:
    """(intercepto, pendiente) de la logística de «ocurrió» sobre el logit de la probabilidad."""
    p = np.asarray(p, float)
    x = np.column_stack([np.ones(len(p)), np.log(p / (1 - p))])
    y, b = np.asarray(ocurrio, float), np.array([0.0, 1.0])
    for _ in range(100):
        m = 1 / (1 + np.exp(-x @ b))
        paso = np.linalg.solve(x.T @ (x * (m * (1 - m))[:, None]), x.T @ (y - m))
        b = b + paso
        if np.abs(paso).max() < 1e-10:
            return float(b[0]), float(b[1])
    raise RuntimeError("la pendiente de calibración no convergió")


def fiabilidad(p: np.ndarray, ocurrio: np.ndarray, fecha: np.ndarray, semilla: int,
               tramos: int = 10, muestras: int = 1000) -> pd.DataFrame:
    """Tramos de igual ancho, con banda del 95 % por remuestreo de fechas completas."""
    p, y = np.asarray(p, float), np.asarray(ocurrio, float)
    tramo = np.minimum((p * tramos).astype(int), tramos - 1)
    _, f = np.unique(np.asarray(fecha), return_inverse=True)
    nf = f.max() + 1
    n = np.zeros((nf, tramos)); s = np.zeros((nf, tramos))
    np.add.at(n, (f, tramo), 1); np.add.at(s, (f, tramo), y)
    g = np.random.default_rng(semilla)
    pesos = g.multinomial(nf, np.full(nf, 1 / nf), size=muestras)
    with np.errstate(invalid="ignore", divide="ignore"):
        frec = (pesos @ s) / (pesos @ n)
    filas = []
    for k in range(tramos):
        q = tramo == k
        if not q.any():
            continue
        bajo, alto = np.nanpercentile(frec[:, k], [2.5, 97.5])
        filas.append({"desde": k / tramos, "hasta": (k + 1) / tramos, "casos": int(q.sum()),
                      "pronosticado": p[q].mean(), "observado": y[q].mean(), "bajo": bajo,
                      "alto": alto, "con_veredicto": bool(q.sum() >= 50)})
    return pd.DataFrame(filas)
