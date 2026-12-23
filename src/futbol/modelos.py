"""Peldaños B0 y 1 de la escalera (sección 4 del protocolo)."""
from __future__ import annotations

from dataclasses import asdict, dataclass

import numpy as np
import pandas as pd

from . import datos

CLASES = ["L", "E", "V"]


# ------------------------------------------------------- B0: frecuencias de la liga
def _expansiva(valor: pd.DataFrame, t: pd.DataFrame) -> pd.DataFrame:
    """Promedio por liga de todo lo jugado en días anteriores. NA si falta historia o el dato."""
    presentes = valor.notna()
    diario = pd.concat([valor.fillna(0).astype(float), presentes.astype(float).add_suffix("#")], axis=1)
    diario = diario.groupby([t.liga, t.fecha]).sum()
    antes = diario.groupby(level=0).cumsum() - diario  # sin el propio día
    r = pd.DataFrame({c: antes[c] / antes[c + "#"].where(antes[c + "#"] > 0) for c in valor})
    llave = pd.MultiIndex.from_arrays([t.liga, t.fecha])
    r = r.reindex(llave)
    r.index = pd.Index(t.partido, name="partido")
    return r


def b0_1x2(t: pd.DataFrame) -> pd.DataFrame:
    y = datos.eventos(t)["1x2"]
    return _expansiva(pd.DataFrame({c: (y == c).astype(float) for c in CLASES}), t)


def b0_binario(t: pd.DataFrame, mercado: str) -> pd.DataFrame:
    """Columnas no y sí."""
    si = ocurrio(t, mercado)
    return _expansiva(pd.DataFrame({"no": 1 - si, "si": si}), t)


def ocurrio(t: pd.DataFrame, mercado: str) -> pd.Series:
    """1 si el evento binario pasó, 0 si no, NaN si falta el dato. Usa la línea central."""
    e = datos.eventos(t)
    if mercado == "ambos_marcan":
        return e.ambos_marcan.astype(float)
    lineas = datos.lineas()[mercado]
    central = lineas["central"] if "central" in lineas else e.liga.map(
        {liga: x["central"] for liga, x in lineas.items()})
    conteo = e[mercado].astype("Float64")
    return (conteo > central).astype("Float64").astype(float)


# --------------------------------------------------- 1: Elo con logística ordenada
@dataclass(frozen=True)
class ConfigElo:
    k: float
    local: float          # ventaja de local, en puntos Elo, al actualizar
    por_goles: bool       # las goleadas mueven más la valoración
    regresion: float      # cuánto vuelve cada valoración a su media al cambiar de temporada

    @property
    def nombre(self) -> str:
        return (f"K={self.k:g} local={self.local:g} goles={'sí' if self.por_goles else 'no'} "
                f"regresión={self.regresion:g}")


INICIAL = 1500.0


def _peso_goles(diferencia: int, activo: bool) -> float:
    """1 hasta un gol, 1,5 con dos y (11 + d) / 8 con tres o más."""
    d = abs(diferencia)
    if not activo or d <= 1:
        return 1.0
    return 1.5 if d == 2 else (11 + d) / 8


def diferencias_elo(t: pd.DataFrame, c: ConfigElo) -> pd.Series:
    """Valoración del local menos la del visitante antes de cada partido (sin ventaja de local)."""
    r = pd.Series(np.nan, index=pd.Index(t.partido, name="partido"))
    for _, liga in t.groupby("liga", sort=False):
        r.update(_elo_liga(liga, c))
    return r


def _elo_liga(t: pd.DataFrame, c: ConfigElo) -> pd.Series:
    valor: dict[str, float] = {}
    presentes: set[str] = set()
    ascensos: list[float] = []      # valoración con que terminaron su primer año los ascendidos
    nuevos: list[str] = []
    salida: dict[str, float] = {}
    for _, temporada in t.groupby("temporada", sort=True):
        # Los participantes salen del calendario, que se publica antes de empezar. Con la tabla
        # cortada en un día de agosto aún no se ven todos: por eso cada equipo entra al jugar.
        ascensos += [valor[e] for e in nuevos]
        media_liga = np.mean([valor[e] for e in sorted(presentes)]) if presentes else INICIAL
        anteriores, presentes, nuevos = presentes, set(), []
        entrada = float(np.mean(ascensos)) if ascensos else None

        def valoracion(e: str) -> float:
            if e in presentes:
                return valor[e]
            presentes.add(e)
            if not anteriores:                       # primera temporada de la muestra
                valor[e] = INICIAL
            elif e in anteriores:
                valor[e] += c.regresion * (media_liga - valor[e])
            else:                                    # ascendido, con o sin historia
                nuevos.append(e)
                base = entrada if entrada is not None else media_liga
                # Quien vuelve conserva su historia, acercada a la de un ascendido típico
                valor[e] = valor[e] + c.regresion * (base - valor[e]) if e in valor else base
            return valor[e]

        for _, dia in temporada.groupby("fecha", sort=True):
            cambios = []
            for p, l, v, gl, gv in dia[["partido", "local", "visitante", "goles_l", "goles_v"]].itertuples(
                    index=False):
                d = valoracion(l) - valoracion(v)
                salida[p] = d
                esperado = 1 / (1 + 10 ** (-(d + c.local) / 400))
                logro = 1.0 if gl > gv else 0.5 if gl == gv else 0.0
                paso = c.k * _peso_goles(int(gl) - int(gv), c.por_goles) * (logro - esperado)
                cambios.append((l, paso))
                cambios.append((v, -paso))
            for e, paso in cambios:                  # al cierre del día, no entre partidos
                valor[e] += paso
    return pd.Series(salida)


def _sig(z: np.ndarray) -> np.ndarray:
    return 1 / (1 + np.exp(-z))


def prob_ordenada(x: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Columnas L, E, V. b = (c1, c2, pendiente), con P(V) = s(c1 - b x) y P(V o E) = s(c2 - b x)."""
    v, ve = _sig(b[0] - b[2] * x), _sig(b[1] - b[2] * x)
    return np.column_stack([1 - ve, ve - v, v])


def ajustar_ordenada(x: np.ndarray, y: np.ndarray, inicio: np.ndarray | None = None) -> np.ndarray:
    """Máxima verosimilitud por puntuación de Fisher. `y`: 0 = L, 1 = E, 2 = V."""
    b = np.array([-1.0, 0.2, 0.5]) if inicio is None else inicio.copy()
    actual = -np.log(prob_ordenada(x, b)[np.arange(len(y)), y]).sum()
    for _ in range(50):
        f1, f2 = (f * (1 - f) for f in (_sig(b[0] - b[2] * x), _sig(b[1] - b[2] * x)))
        cero = np.zeros_like(x)
        dp = np.stack([np.stack([cero, -f2, x * f2]), np.stack([-f1, f2, -x * (f2 - f1)]),
                       np.stack([f1, cero, -x * f1])])          # clase, parámetro, partido
        p = prob_ordenada(x, b).T
        info = np.einsum("kin,kjn->ij", dp / p[:, None, :], dp)
        n = np.arange(len(y))
        grad = (dp[y, :, n] / p[y, n][:, None]).sum(axis=0)
        paso = np.linalg.solve(info, grad)
        while True:                                  # si se pasa, se devuelve a la mitad
            nuevo = b + paso
            if nuevo[0] < nuevo[1]:
                valor = -np.log(prob_ordenada(x, nuevo)[n, y]).sum()
                if valor <= actual + 1e-9:
                    break
            paso = paso / 2
            if np.abs(paso).max() < 1e-12:
                return b
        b, actual = nuevo, valor
        if np.abs(paso).max() < 1e-9:
            return b
    raise RuntimeError("la logística ordenada no convergió")


def elo_1x2(t: pd.DataFrame, c: ConfigElo) -> pd.DataFrame:
    """Probabilidades desde la tercera temporada de cada liga.

    La logística se estima por liga cada semana (lunes) con todo lo anterior, sin la primera
    temporada: ahí las valoraciones apenas se separan de su punto de partida.
    """
    d = diferencias_elo(t, c)
    r = pd.DataFrame(np.nan, index=d.index, columns=CLASES)
    clase = datos.eventos(t)["1x2"].map({k: i for i, k in enumerate(CLASES)}).to_numpy(int)
    lunes = (t.fecha - pd.to_timedelta(t.fecha.dt.weekday, unit="D")).to_numpy()
    x = d.to_numpy() / 100
    for _, filas in t.groupby("liga", sort=False).indices.items():
        temporadas = sorted(set(t.temporada.iloc[filas]))
        temporada = t.temporada.to_numpy()[filas]
        entrena = filas[temporada != temporadas[0]]
        b = None
        for semana in np.unique(lunes[filas[np.isin(temporada, temporadas[2:])]]):
            atras = entrena[t.fecha.to_numpy()[entrena] < semana]
            b = ajustar_ordenada(x[atras], clase[atras], b)
            esta = filas[(lunes[filas] == semana) & np.isin(temporada, temporadas[2:])]
            r.iloc[esta] = prob_ordenada(x[esta], b)
    return r


def config_dict(c: ConfigElo) -> dict:
    return asdict(c)
