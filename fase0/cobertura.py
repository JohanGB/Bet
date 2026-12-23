"""Cobertura por liga, temporada y variable; y cuántas cuotas cumplirían el corte T.

Uso: python -m fase0.cobertura   (imprime tablas en Markdown)
De las temporadas de prueba solo cuenta filas y vacíos.
"""
from __future__ import annotations

from collections import Counter

from fase0.comun import LIGAS, PRIMERA_DESARROLLO, PRUEBA, TEMPORADAS, fecha, partidos

VARIABLES = {
    "goles": ("FTHG", "FTAG"),
    "tiros": ("HS", "AS"),
    "córners": ("HC", "AC"),
    "tarjetas": ("HY", "AY", "HR", "AR"),
    "árbitro": ("Referee",),
}
UMBRAL = 0.95
DESARROLLO = [t for t in TEMPORADAS if t >= PRIMERA_DESARROLLO and t not in PRUEBA]


def cobertura(liga: str, temporada: str) -> dict[str, float]:
    filas = partidos(liga, temporada)
    r: dict[str, float] = {"n": len(filas)}
    for nombre, columnas in VARIABLES.items():
        llenas = sum(all((f.get(c) or "").strip() for c in columnas) for f in filas)
        r[nombre] = llenas / len(filas)
    return r


def dias_sin_cuota_valida(liga: str) -> dict[str, float]:
    """Proporción de partidos de desarrollo cuya cuota no serviría como rival.

    La fuente recoge el viernes por la tarde (fin de semana) y el martes por la tarde (entre
    semana). Con T a las 23:59 del día anterior: viernes y martes se recogen después de T, y el
    lunes pasan más de 48 h desde el viernes. Es el caso favorable: se dan por buenos todos los
    demás días, aunque el domingo por la noche también pase de 48 h.
    """
    c = Counter(fecha(f["Date"]).weekday() for t in DESARROLLO for f in partidos(liga, t))
    n = sum(c.values())
    r = {"viernes": c[4] / n, "martes": c[1] / n, "lunes": c[0] / n}
    return {"n": n, **r, "total": sum(r.values())}


def temporadas_validas(liga: str, variable: str, temporadas: list[str]) -> int:
    return sum(cobertura(liga, t)[variable] >= UMBRAL for t in temporadas)


def main() -> None:
    print("| liga | partidos de desarrollo | goles | tiros | córners | tarjetas | árbitro | partidos de prueba |")
    print("|---|---|---|---|---|---|---|---|")
    for liga, (nombre, _) in LIGAS.items():
        n = sum(cobertura(liga, t)["n"] for t in DESARROLLO)
        p = sum(cobertura(liga, t)["n"] for t in PRUEBA)
        celdas = " | ".join(
            f"{temporadas_validas(liga, v, DESARROLLO)} + {temporadas_validas(liga, v, list(PRUEBA))}"
            for v in VARIABLES)
        print(f"| {nombre} | {n} | {celdas} | {p} |")
    print()
    print("| liga | viernes | martes | lunes | cuota no válida | cuota válida, como máximo |")
    print("|---|---|---|---|---|---|")
    for liga, (nombre, _) in LIGAS.items():
        d = dias_sin_cuota_valida(liga)
        print("| " + nombre + " | " + " | ".join(
            f"{100 * x:.1f} %".replace(".", ",")
            for x in (d["viernes"], d["martes"], d["lunes"], d["total"], 1 - d["total"])) + " |")


if __name__ == "__main__":
    main()
