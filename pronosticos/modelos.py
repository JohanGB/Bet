"""Aplica los campeones de config/campeones.json a partidos que aún no se juegan.

Los modelos son los sellados: aquí solo se arma la tabla. Dos cuidados:

- Un partido por jugar no tiene marcador. Donde el código sellado exige un número va un 0-0 de relleno
  que no puede influir en nada; una prueba lo cambia y exige los mismos pronósticos.
- La fuente de la temporada en curso solo trae goles. Los promedios de tiros, córners y tarjetas usan
  los últimos partidos que sí tienen el dato.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from futbol import datos, escalera, gbm, modelos
from futbol.conteos import ConfigConteo, esperanzas
from futbol.prueba_final import campeones

CIFRAS = {"tiros": "tiros", "arco": "tiros_arco", "corners": "corners", "tarjetas": "tarjetas"}


def proximos(t: pd.DataFrame, hoy: pd.Timestamp, dias: int) -> pd.DataFrame:
    """El siguiente partido de cada equipo, si se juega después de `hoy` y antes de `dias` días.

    Uno por equipo: pronosticar el segundo exigiría conocer el resultado del primero.
    """
    f = t[t.goles_l.isna() & (t.fecha > hoy) & (t.fecha <= hoy + pd.Timedelta(days=dias))]
    f = f.sort_values(["fecha", "partido"])
    vistos, quedan = set(), []
    for i, liga, l, v in f[["liga", "local", "visitante"]].itertuples():
        libre = (liga, l) not in vistos and (liga, v) not in vistos
        vistos |= {(liga, l), (liga, v)}
        if libre:
            quedan.append(i)
    return f.loc[quedan]


def promedios_disponibles(t: pd.DataFrame) -> pd.DataFrame:
    """Los promedios de `gbm.insumos` de tiros, córners y tarjetas, saltando los partidos sin el dato."""
    tt, lados = escalera.con_tarjetas(t), []
    for yo, el in (("l", "v"), ("v", "l")):
        x = pd.DataFrame({"partido": t.partido, "fecha": t.fecha, "lado": yo,
                          "equipo": t.local if yo == "l" else t.visitante})
        for n, c in CIFRAS.items():
            x[f"{n}_f"], x[f"{n}_c"] = (tt[f"{c}_{s}"].astype("Float64").astype(float) for s in (yo, el))
        lados.append(x)
    x = pd.concat(lados, ignore_index=True).sort_values(["equipo", "fecha"], ignore_index=True)
    r = pd.DataFrame({"partido": x.partido, "lado": x.lado})
    for v in gbm.VENTANAS:
        for c in [f"{n}_{s}" for n in CIFRAS for s in "fc"]:
            con = x[x[c].notna()]
            m = con.groupby("equipo", sort=False)[c].rolling(v, min_periods=1).mean().reset_index(level=0, drop=True)
            # Último promedio conocido antes de cada partido
            r[f"{c}_{v}"] = m.reindex(x.index).groupby(x.equipo, sort=False).ffill().groupby(
                x.equipo, sort=False).shift(1).to_numpy()
    ancho = r.pivot(index="partido", columns="lado")
    ancho.columns = [f"{a}_{b}" for a, b in ancho.columns]
    return ancho.reindex(t.partido)


def _insumos(vacia: pd.DataFrame, llena: pd.DataFrame, mercado: str, anterior: pd.DataFrame,
             y: pd.Series) -> pd.DataFrame:
    """Los mismos de `escalera.insumos_gbm`, con el resultado de lo no jugado en blanco."""
    ocurrio = (pd.DataFrame({c: (y == i).astype(float).where(y.notna()) for i, c in enumerate(modelos.CLASES)})
               if mercado == "1x2" else y.to_frame("si"))
    previos = [modelos.diferencias_elo(llena, escalera.ELO_ELEGIDO).rename("elo"),
               anterior.iloc[:, 1:].add_prefix("anterior_")]
    tt = escalera.con_tarjetas(vacia)
    for m, conteo in (("1x2", "goles"), ("corners", "corners"), ("tarjetas", "tarjetas")):
        e = esperanzas(tt, f"{conteo}_l", f"{conteo}_v", escalera.ELEGIDOS[m][1], "rho" if m == "1x2" else "alfa")
        previos.append(e[["l", "v"]].add_prefix(f"esperanza_{conteo}_"))
    x = gbm.insumos(llena, ocurrio, pd.concat(previos, axis=1))
    disponibles = promedios_disponibles(vacia)
    x[disponibles.columns] = disponibles
    return x


def pronosticar(t: pd.DataFrame, relleno: tuple[int, int] = (0, 0), mercados: tuple[str, ...] = datos.MERCADOS
                ) -> dict[str, pd.DataFrame]:
    """Probabilidades por mercado para toda la tabla. Los partidos sin goles son los que faltan por jugar."""
    t = t.reset_index(drop=True)
    falta = t.goles_l.isna()
    futuros = pd.concat([t[falta].liga + t[falta].local, t[falta].liga + t[falta].visitante])
    if futuros.duplicated().any():
        raise ValueError("un equipo aparece en dos partidos por jugar")
    llena = t.assign(goles_l=t.goles_l.fillna(relleno[0]), goles_v=t.goles_v.fillna(relleno[1]))
    r = {}
    for m, e in campeones().items():
        if m not in mercados:
            continue
        c = e["config"]
        if e["peldano"] == "dixon_coles":
            r[m] = escalera.pronosticar_goles(t, ConfigConteo(**c), True)[m]
        elif e["peldano"] == "total_nb":
            r[m] = escalera.pronosticar_total(t, m, ConfigConteo(**c))["total_nb"]
        elif e["peldano"] == "gbm":
            anterior = escalera.pronosticar_elegido(t, m)
            y = escalera.observado(llena, m).mask(falta)
            r[m] = gbm.pronosticar(t, _insumos(t, llena, m, anterior, y), y, anterior, c["hojas"],
                                   c["desde_anterior"], datos.particion()["semilla"], (c["arboles"],))[c["arboles"]]
        else:
            raise ValueError(f"peldaño sin soporte: {e['peldano']}")
    return r


def marcador_probable(t: pd.DataFrame) -> pd.DataFrame:
    """Goles esperados por lado, con el Dixon-Coles elegido para 1X2."""
    return esperanzas(t, "goles_l", "goles_v", escalera.ELEGIDOS["1x2"][1], "rho")
