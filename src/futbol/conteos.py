"""Peldaños 2a, 2b y 3: Poisson, Dixon-Coles y binomial negativa (sección 4 del protocolo).

Los tres comparten las esperanzas por lado, estimadas por liga cada lunes con todo lo anterior:

    log E[local]     = m + h + ataque[local]     - defensa[visitante]
    log E[visitante] = m     + ataque[visitante] - defensa[local]

`ataque` y `defensa` llevan un previo normal de desviación `sigma`, que evita valores extremos en
equipos con pocos partidos. El peso de un partido se reduce a la mitad cada `vida` días.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy.special import gammaln
from scipy.stats import nbinom, poisson

MAXIMO = 15  # goles por equipo en la matriz de marcadores; lo que queda por fuera se reparte


@dataclass(frozen=True)
class ConfigConteo:
    vida: float | None   # días; None = todos los partidos pesan igual
    sigma: float

    @property
    def nombre(self) -> str:
        return f"{'sin ponderar' if self.vida is None else f'vida media {self.vida:g} días'}, sigma {self.sigma:g}"


# -------------------------------------------------------------- esperanzas por lado
def ajustar_esperanzas(l, v, gl, gv, w, n, sigma, centro=None, inicio=None):
    """Máximo a posteriori por Newton. Devuelve [m, h, ataque(n), defensa(n)]."""
    c = np.zeros(2 * n) if centro is None else np.asarray(centro, float)
    if inicio is None:
        media = max(np.average(np.r_[gl, gv], weights=np.r_[w, w]), 1e-3)
        b = np.r_[np.log(media), 0.0, c]
    else:
        b = inicio.copy()
    pre = 1 / sigma**2
    a, d = slice(2, 2 + n), slice(2 + n, 2 + 2 * n)
    suma = lambda i, x: np.bincount(i, x, n)
    cruz = lambda i, j, x: np.bincount(i * n + j, x, n * n).reshape(n, n)
    fijo = np.r_[(w * (gl + gv)).sum(), (w * gl).sum(), suma(l, w * gl) + suma(v, w * gv),
                 -suma(v, w * gl) - suma(l, w * gv)]

    def objetivo(b):
        el = b[0] + b[1] + b[a][l] - b[d][v]
        ev = b[0] + b[a][v] - b[d][l]
        ml, mv = w * np.exp(el), w * np.exp(ev)
        return ml.sum() + mv.sum() - fijo @ b + 0.5 * pre * ((b[2:] - c) ** 2).sum(), ml, mv

    valor, ml, mv = objetivo(b)
    for _ in range(100):
        g = np.empty(2 + 2 * n)
        g[0], g[1] = ml.sum() + mv.sum(), ml.sum()
        sa, sd = suma(l, ml) + suma(v, mv), -suma(v, ml) - suma(l, mv)
        g[a], g[d] = sa, sd
        h = np.zeros((2 + 2 * n, 2 + 2 * n))
        h[0, 0], h[0, 1], h[1, 0], h[1, 1] = g[0], g[1], g[1], g[1]
        h[0, 2:] = h[2:, 0] = np.r_[sa, sd]
        h[1, 2:] = h[2:, 1] = np.r_[suma(l, ml), -suma(v, ml)]
        h[a, a], h[d, d] = np.diag(sa), np.diag(-sd)
        x = -cruz(l, v, ml) - cruz(v, l, mv)
        h[a, d], h[d, a] = x, x.T
        h[np.arange(2, 2 + 2 * n), np.arange(2, 2 + 2 * n)] += pre
        g -= fijo
        g[2:] += pre * (b[2:] - c)
        paso = np.linalg.solve(h, g)
        while True:
            nuevo = b - paso
            v2, ml2, mv2 = objetivo(nuevo)
            if v2 <= valor + 1e-9 * abs(valor) or np.abs(paso).max() < 1e-12:
                break
            paso = paso / 2
        b, valor, ml, mv = nuevo, v2, ml2, mv2
        if np.abs(paso).max() < 1e-9:
            return b
    raise RuntimeError("las esperanzas no convergieron")


# ------------------------------------------------------- Dixon-Coles: marcadores bajos
def ajustar_rho(ll, lv, gl, gv, w) -> float:
    """Corrección de 0-0, 1-0, 0-1 y 1-1, con las esperanzas ya estimadas."""
    c = np.select([(gl == 0) & (gv == 0), (gl == 0) & (gv == 1), (gl == 1) & (gv == 0),
                   (gl == 1) & (gv == 1)], [-ll * lv, ll, lv, -np.ones_like(ll)], 0.0)
    q = c != 0
    c, w = c[q], w[q]
    if not len(c):
        return 0.0
    # 1 + c·rho > 0 en todos los partidos
    bajo = max(-1 / c[c > 0].max() if (c > 0).any() else -1.0, -1.0) * 0.999
    alto = min(-1 / c[c < 0].min() if (c < 0).any() else 1.0, 1.0) * 0.999
    r = 0.0
    for _ in range(100):
        u = c / (1 + c * r)
        paso = (w * u).sum() / (w * u * u).sum()
        nuevo = min(max(r + paso, (r + bajo) / 2), (r + alto) / 2)
        if abs(nuevo - r) < 1e-10:
            return float(nuevo)
        r = nuevo
    return float(r)


def matriz_marcadores(ll, lv, rho=None) -> np.ndarray:
    """Partido, goles del local, goles del visitante. Suma 1 en cada partido."""
    k = np.arange(MAXIMO + 1)
    pl, pv = poisson.pmf(k, np.asarray(ll)[:, None]), poisson.pmf(k, np.asarray(lv)[:, None])
    m = pl[:, :, None] * pv[:, None, :]
    if rho is not None:
        m[:, 0, 0] *= 1 - ll * lv * rho
        m[:, 0, 1] *= 1 + ll * rho
        m[:, 1, 0] *= 1 + lv * rho
        m[:, 1, 1] *= 1 - rho
        # Una esperanza extrema puede volver negativa una casilla: se deja en cero
        np.clip(m[:, :2, :2], 0, None, out=m[:, :2, :2])
    return m / m.sum(axis=(1, 2), keepdims=True)


def mercados_de_goles(m: np.ndarray, linea: float = 2.5) -> dict[str, np.ndarray]:
    k = np.arange(m.shape[1])
    dif, tot = k[:, None] - k[None, :], k[:, None] + k[None, :]
    mas = m[:, tot > linea].sum(axis=1)
    ambos = m[:, 1:, 1:].sum(axis=(1, 2))
    local, empate = m[:, dif > 0].sum(axis=1), m[:, dif == 0].sum(axis=1)
    return {"1x2": np.column_stack([local, empate, 1 - local - empate]),
            "goles": np.column_stack([1 - mas, mas]), "ambos_marcan": np.column_stack([1 - ambos, ambos])}


# --------------------------------------------------- binomial negativa del total
def ajustar_dispersion(total, media, w) -> float:
    """alfa de Var = media + alfa·media². 0 si los datos no son más variables que una Poisson.

    Se estima sobre el total y no por lado: así recoge también la correlación entre los dos equipos.
    """
    def pendiente(alfa):  # derivada del log de la verosimilitud respecto de alfa
        e = 1e-6
        return (_ll_nb(total, media, alfa + e, w) - _ll_nb(total, media, alfa, w)) / e

    if (w * ((total - media) ** 2 - media)).sum() <= 0:  # signo de esa derivada en alfa = 0
        return 0.0
    bajo, alto = 1e-7, 1.0
    if pendiente(bajo) <= 0:
        return 0.0
    for _ in range(40):
        medio = np.sqrt(bajo * alto)
        bajo, alto = (medio, alto) if pendiente(medio) > 0 else (bajo, medio)
    return float(np.sqrt(bajo * alto))


def _ll_nb(y, m, alfa, w) -> float:
    r = 1 / alfa
    return float((w * (gammaln(y + r) - gammaln(r) - gammaln(y + 1) + r * np.log(r / (r + m))
                       + y * np.log(m / (r + m)))).sum())


def prob_encima(media, alfa, linea) -> np.ndarray:
    """Columnas no y sí para un total por encima de la línea."""
    media, linea = np.asarray(media, float), np.floor(np.asarray(linea, float))
    alfa = np.broadcast_to(np.asarray(alfa, float), media.shape)
    nb = alfa > 0
    si = poisson.sf(linea, media)
    if nb.any():
        r = 1 / np.where(nb, alfa, 1.0)
        si = np.where(nb, nbinom.sf(linea, r, r / (r + media)), si)
    return np.column_stack([1 - si, si])


# --------------------------------------------------------------- origen móvil
def esperanzas(t: pd.DataFrame, local: str, visitante: str, c: ConfigConteo, extra: str) -> pd.DataFrame:
    """Esperanza de cada lado y parámetro `extra` ('rho' o 'alfa'), desde la tercera temporada.

    `local` y `visitante` son las columnas de conteo. Un partido sin el dato no entrena.
    """
    r = pd.DataFrame(np.nan, index=pd.Index(t.partido, name="partido"), columns=["l", "v", extra])
    for _, filas in t.groupby("liga", sort=False).indices.items():
        r.iloc[filas] = _liga(t.iloc[filas], local, visitante, c, extra)
    return r


def _liga(t: pd.DataFrame, local: str, visitante: str, c: ConfigConteo, extra: str) -> np.ndarray:
    equipos = sorted(set(t.local) | set(t.visitante))
    pos = {e: i for i, e in enumerate(equipos)}
    n = len(equipos)
    l, v = t.local.map(pos).to_numpy(), t.visitante.map(pos).to_numpy()
    y = t[[local, visitante]].astype("Float64").to_numpy(float, na_value=np.nan)
    hay = np.isfinite(y).all(axis=1)
    dia = (t.fecha - pd.Timestamp("2000-01-03")).dt.days.to_numpy()   # el 3-ene-2000 fue lunes
    lunes = dia - dia % 7
    temporadas = sorted(set(t.temporada))
    s = t.temporada.map({x: i for i, x in enumerate(temporadas)}).to_numpy()
    participa = [set(l[s == i]) | set(v[s == i]) for i in range(len(temporadas))]
    salida = np.full((len(t), 3), np.nan)
    ascensos: list[np.ndarray] = []        # (ataque, defensa) de cada ascendido tras su primer año
    b, anterior = None, None
    for semana in np.unique(lunes[s >= 2]):
        esta = np.flatnonzero((lunes == semana) & (s >= 2))
        i = s[esta[0]]
        atras = np.flatnonzero((dia < semana) & hay)
        tipico = np.mean(ascensos, axis=0) if ascensos else np.zeros(2)
        # Ascendidos que ya jugaron esta temporada: su previo se centra en el ascendido típico
        ya = atras[s[atras] == i]
        nuevos = np.array(sorted((set(l[ya]) | set(v[ya])) - participa[i - 1]), int)
        centro = np.zeros(2 * n)
        centro[nuevos], centro[n + nuevos] = tipico
        w = np.ones(len(atras)) if c.vida is None else 0.5 ** ((semana - dia[atras]) / c.vida)
        b = ajustar_esperanzas(l[atras], v[atras], y[atras, 0], y[atras, 1], w, n, c.sigma, centro, b)
        ataque, defensa = b[2:2 + n].copy(), b[2 + n:].copy()
        if i != anterior:                  # primera semana: la temporada previa ya está completa
            previos = sorted(participa[i - 1] - participa[i - 2])
            ascensos += [np.array([ataque[e], defensa[e]]) for e in previos]
            tipico, anterior = np.mean(ascensos, axis=0) if ascensos else tipico, i
        # Ascendido que aún no juega esta temporada: entra como el ascendido típico
        juegan = set(l[esta]) | set(v[esta])
        for e in juegan - participa[i - 1] - set(nuevos):
            ataque[e], defensa[e] = tipico
        ml = np.exp(b[0] + b[1] + ataque[l[esta]] - defensa[v[esta]])
        mv = np.exp(b[0] + ataque[v[esta]] - defensa[l[esta]])
        fl = np.exp(b[0] + b[1] + b[2:2 + n][l[atras]] - b[2 + n:][v[atras]])
        fv = np.exp(b[0] + b[2:2 + n][v[atras]] - b[2 + n:][l[atras]])
        z = (ajustar_rho(fl, fv, y[atras, 0], y[atras, 1], w) if extra == "rho"
             else ajustar_dispersion(y[atras].sum(axis=1), fl + fv, w))
        salida[esta] = np.column_stack([ml, mv, np.full(len(esta), z)])
    return salida
