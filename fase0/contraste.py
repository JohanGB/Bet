"""Contrasta marcadores y fechas de football-datasets contra openfootball (solo desarrollo).

Uso: python -m fase0.contraste
Los equipos se emparejan por las fechas en que juegan de local, sin mirar los marcadores.
"""
from __future__ import annotations

import json
from collections import defaultdict

from fase0.comun import CRUDO, LIGAS, PRUEBA, TEMPORADAS, fecha, partidos


def emparejar(a: dict[str, set], b: dict[str, set]) -> dict[str, str]:
    pares = sorted(((len(a[x] & b[y]) / len(a[x] | b[y]), x, y) for x in a for y in b), reverse=True)
    r: dict[str, str] = {}
    for _, x, y in pares:
        if x not in r and y not in r.values():
            r[x] = y
    return r


def comparar(liga: str, temporada: str) -> dict | None:
    clave = LIGAS[liga][1]
    ruta = CRUDO / "openfootball" / clave / f"20{temporada[:2]}-{temporada[2:]}.json"
    if not ruta.exists():
        return None
    uno, otro = {}, {}
    fa, fb = defaultdict(set), defaultdict(set)
    for f in partidos(liga, temporada):
        dia = fecha(f["Date"]).date().isoformat()
        uno[f["HomeTeam"], f["AwayTeam"]] = (dia, (int(f["FTHG"]), int(f["FTAG"])))
        fa[f["HomeTeam"]].add(dia)
    for m in json.loads(ruta.read_text(encoding="utf-8"))["matches"]:
        marcador = m.get("score")
        marcador = marcador.get("ft") if isinstance(marcador, dict) else marcador
        otro[m["team1"], m["team2"]] = (m["date"], tuple(marcador) if marcador else None)
        fb[m["team1"]].add(m["date"])
    nombre = emparejar(fa, fb)
    r = {"partidos": len(uno), "comunes": 0, "sin_marcador": 0, "marcador": [], "fecha": 0}
    for (l, v), (dia, goles) in uno.items():
        par = otro.get((nombre.get(l), nombre.get(v)))
        if par is None:
            continue
        if par[1] is None:
            r["sin_marcador"] += 1
            continue
        r["comunes"] += 1
        r["fecha"] += dia != par[0]
        if goles != par[1]:
            r["marcador"].append((dia, l, v, goles, par[1]))
    return r


def main() -> None:
    print("| liga | temporadas | partidos | en las dos | marcador distinto | fecha distinta |")
    print("|---|---|---|---|---|---|")
    detalle = []
    for liga, (nombre, _) in LIGAS.items():
        rs = [r for t in TEMPORADAS if t not in PRUEBA and (r := comparar(liga, t))]
        distintos = [d for r in rs for d in r["marcador"]]
        detalle += distintos
        print(f"| {nombre} | {len(rs)} | {sum(r['partidos'] for r in rs)} | "
              f"{sum(r['comunes'] for r in rs)} | {len(distintos)} | {sum(r['fecha'] for r in rs)} |")
    print()
    for d in detalle:
        print("-", *d)


if __name__ == "__main__":
    main()
