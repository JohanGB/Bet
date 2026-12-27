"""Pronostica los partidos que vienen y califica los que ya se jugaron.

    PYTHONPATH=src python -m pronosticos.correr [--sin-descargar] [--siempre] [--hoy 2026-12-24]

Usa los modelos sellados en la etiqueta prerregistro-final: si algo de ellos cambió, no corre.
Escribe pronosticos/registro.csv, pronosticos/web.json y reports/pronosticos.md.
"""
from __future__ import annotations

import argparse
import json
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone

import pandas as pd

from futbol import datos, modelos as base, sello
from pronosticos import calendario, modelos, registro

DIAS = 21
URL = "https://raw.githubusercontent.com/openfootball/football.json/master/20{}-{}/{}.json"
LIGAS = {"premier-league": "Inglaterra", "la-liga": "España", "serie-a": "Italia", "bundesliga": "Alemania",
         "ligue-1": "Francia"}
REPORTE = datos.RAIZ / "reports" / "pronosticos.md"
WEB = datos.RAIZ / "pronosticos" / "web.json"


def traer(url: str, espera: float = 20, intentos: int = 5) -> bytes:
    """Descarga con reintentos: el servidor a veces responde 503 o 429 cuando está lleno."""
    for i in range(intentos):
        try:
            with urllib.request.urlopen(url, timeout=60) as x:
                return x.read()
        except urllib.error.URLError as e:                # HTTPError es una de sus subclases
            codigo = getattr(e, "code", None)
            if i == intentos - 1 or (codigo is not None and codigo < 500 and codigo != 429):
                raise                                     # un 404 no se arregla esperando
            time.sleep(espera * 2 ** i)


def descargar() -> bool:
    """Trae el calendario. Devuelve si algo cambió."""
    cambio = False
    for liga, clave in calendario.CLAVES.items():
        s = calendario.TEMPORADA
        nuevo = traer(URL.format(s[:2], s[2:], clave))
        calendario.leer(liga, json.loads(nuevo))          # si no se entiende, falla antes de reemplazar
        ruta = calendario.ruta(liga)
        ruta.parent.mkdir(parents=True, exist_ok=True)
        if not ruta.exists() or ruta.read_bytes() != nuevo:
            ruta.write_bytes(nuevo)
            cambio = True
    return cambio


def pronosticar(actual: pd.DataFrame, hoy: pd.Timestamp) -> tuple[pd.DataFrame, pd.DataFrame]:
    """(pronósticos de los próximos partidos, repaso de los ya jugados esta temporada)"""
    futuros = modelos.proximos(actual, hoy, DIAS)
    jugados = actual[actual.goles_l.notna() & (actual.fecha <= hoy)]
    columnas = ["partido", "liga", "temporada", "fecha", "corte_t", "local", "visitante", "episodio", *datos.RESULTADO]
    t = pd.concat([sello.abrir(), jugados[columnas], futuros[columnas]], ignore_index=True).sort_values(
        ["fecha", "liga", "partido"], ignore_index=True)
    p = modelos.pronosticar(t, mercados=tuple(registro.P))
    llena = t.assign(goles_l=t.goles_l.fillna(0), goles_v=t.goles_v.fillna(0))
    b0 = {m: (base.b0_1x2(llena) if m == "1x2" else base.b0_binario(llena, m)) for m in registro.P}
    esperados = modelos.marcador_probable(t)
    hasta = jugados.groupby("liga").fecha.max()

    def tabla(x: pd.DataFrame) -> pd.DataFrame:
        i = x.partido
        r = pd.DataFrame({"partido": i, "liga": x.liga, "fecha": x.fecha.dt.strftime("%Y-%m-%d"), "hora": x.hora,
                          "local": x.nombre_l, "visitante": x.nombre_v, "hecho": hoy.strftime("%Y-%m-%d"),
                          "resultados_hasta": x.liga.map(hasta).dt.strftime("%Y-%m-%d")}).reset_index(drop=True)
        for m, c in registro.P.items():
            for prefijo, q in (("", p[m]), ("b0_", b0[m])):
                v = q.loc[i].to_numpy()
                v = v if m == "1x2" else v[:, 1:]
                r[[prefijo + (n.removeprefix("p_") if prefijo else n) for n in c]] = v.round(4)
        r[["goles_esp_local", "goles_esp_visitante"]] = esperados.loc[i, ["l", "v"]].to_numpy().round(2)
        return r.reindex(columns=registro.FIJAS)

    return tabla(futuros), registro.calificar(tabla(jugados).assign(goles_local=pd.NA, goles_visitante=pd.NA), actual)


def hay_novedad(r: pd.DataFrame, actual: pd.DataFrame, hoy: pd.Timestamp) -> bool:
    """Hay partidos próximos sin pronóstico, o resultados posteriores a los que se conocían."""
    if set(modelos.proximos(actual, hoy, DIAS).partido) - set(r.partido):
        return True
    ultimo = actual[actual.goles_l.notna()].groupby("liga").fecha.max().dt.strftime("%Y-%m-%d")
    conocido = r.groupby("liga").resultados_hasta.max()
    return bool((ultimo > conocido.reindex(ultimo.index).fillna("")).any())


def _n(x: float, d: int = 0) -> str:
    return f"{x:.{d}f}".replace(".", ",")


def _balance_md(b: dict) -> list[str]:
    nombre = {"1x2": "Quién gana", "goles": "Más de 2,5 goles", "ambos_marcan": "Ambos marcan"}
    s = ["| mercado | partidos | log loss modelo | log loss frecuencias | acierta el favorito | debía acertar |",
         "|---|---|---|---|---|---|"]
    return s + [f"| {nombre[m]} | {x['partidos']} | {_n(x['log_loss'], 4)} | {_n(x['log_loss_b0'], 4)} | "
                f"{_n(100 * x['acierta_el_favorito'])} % | {_n(100 * x['acertaria_en_promedio'])} % |"
                for m, x in b.items() if x["partidos"]]


def reporte(r: pd.DataFrame, repaso: dict, hoy: pd.Timestamp) -> str:
    vienen = r[pd.to_datetime(r.fecha) > hoy]
    hasta = vienen.resultados_hasta.max()
    s = ["# Bet: pronósticos de los próximos partidos", "",
         "> No es asesoría de apuestas. Son probabilidades: un favorito de 60 % pierde o empata 4 de cada 10 veces.", "",
         f"Actualizado el {hoy:%Y-%m-%d}, con resultados hasta el {hasta}. Generado por `python -m pronosticos.correr`.",
         "«Ambos marcan» no superó a las frecuencias en la prueba final; se publica solo para seguirlo.", "",
         "Con resultados de tres meses atrás, el modelo conserva casi toda su ventaja al decir quién gana, pero en más de 2,5 "
         "goles ya no se distingue de las frecuencias ([medición](../analisis/retraso.py)).", ""]
    for liga, nombre in LIGAS.items():
        x = vienen[vienen.liga == liga]
        if len(x):
            s += [f"## {nombre}", "", "| fecha | partido | local | empate | visitante | más de 2,5 | ambos marcan |",
                  "|---|---|---|---|---|---|---|"]
            s += [f"| {f.fecha} | {f.local} – {f.visitante} | " + " | ".join(
                f"{_n(100 * v)} %" for v in (f.p_local, f.p_empate, f.p_visitante, f.p_mas_25, f.p_ambos)) + " |"
                for f in x.itertuples()]
            s.append("")
    s += ["## Cómo van", ""]
    b = registro.balance(r)
    s += (_balance_md(b) if b["1x2"]["partidos"] else
          ["Ninguno de los partidos pronosticados en vivo tiene marcador todavía."])
    s += ["", "## Repaso de lo ya jugado en 2026-27", "",
          "No son pronósticos en vivo: se reconstruyeron después, usando en cada partido solo lo anterior a él.", "",
          *_balance_md(repaso), "",
          "Menor log loss es mejor. «Debía acertar» es lo que el propio modelo esperaba: si las dos últimas columnas "
          "se parecen, no exagera ni se queda corto."]
    return "\n".join(s) + "\n"


def main() -> None:
    a = argparse.ArgumentParser()
    a.add_argument("--hoy")
    a.add_argument("--sin-descargar", action="store_true")
    a.add_argument("--siempre", action="store_true", help="corre aunque no haya nada nuevo")
    a = a.parse_args()
    hoy = pd.Timestamp(a.hoy or datetime.now(timezone.utc).date())
    if not a.sin_descargar:
        descargar()
    actual = calendario.temporada_actual()
    if not a.siempre and not hay_novedad(registro.leer(), actual, hoy):
        print("nada nuevo: no hay resultados ni partidos sin pronosticar")
        return
    nuevos, jugados = pronosticar(actual, hoy)
    r = registro.calificar(registro.unir(registro.leer(), nuevos, hoy), actual)
    r.to_csv(registro.ARCHIVO, index=False, lineterminator="\n")
    repaso = registro.balance(jugados)
    REPORTE.write_text(reporte(r, repaso, hoy), encoding="utf-8", newline="\n")
    WEB.write_text(json.dumps({
        "actualizado": hoy.strftime("%Y-%m-%d"), "ligas": LIGAS,
        "partidos": json.loads(r.drop(columns=[c for c in r if c.startswith("b0_")]).to_json(orient="records", force_ascii=False)),
        "en_vivo": registro.balance(r), "repaso": repaso}, ensure_ascii=False, indent=1) + "\n",
        encoding="utf-8", newline="\n")
    print(len(nuevos), "pronósticos;", int(r.goles_local.notna().sum()), "calificados")


if __name__ == "__main__":
    main()
