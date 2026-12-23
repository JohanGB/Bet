"""Constantes y ayudas de la fase 0 (fuentes y cobertura)."""
from __future__ import annotations

import csv
import hashlib
import json
from datetime import datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
CRUDO = RAIZ / "data" / "raw"
MANIFIESTO = CRUDO / "manifiesto.json"

# carpeta en datasets/football-datasets -> (nombre, clave en openfootball/football.json)
LIGAS = {
    "premier-league": ("Inglaterra", "en.1"),
    "la-liga": ("España", "es.1"),
    "serie-a": ("Italia", "it.1"),
    "bundesliga": ("Alemania", "de.1"),
    "ligue-1": ("Francia", "fr.1"),
}
TEMPORADAS = [f"{a:02d}{a + 1:02d}" for a in range(5, 26)]  # 2005-06 a 2025-26
PRUEBA = ("2425", "2526")  # de estas solo se cuentan filas y vacíos
PRIMERA_DESARROLLO = "0607"


def sha256(ruta: Path) -> str:
    return hashlib.sha256(ruta.read_bytes()).hexdigest()


def leer_manifiesto() -> dict:
    return json.loads(MANIFIESTO.read_text(encoding="utf-8")) if MANIFIESTO.exists() else {}


def anotar(entradas: dict) -> None:
    """Agrega archivos al manifiesto. Nunca cambia uno que ya esté (la copia cruda no se reemplaza)."""
    m = leer_manifiesto()
    for ruta, datos in entradas.items():
        if ruta in m and m[ruta]["sha256"] != datos["sha256"]:
            raise SystemExit(f"{ruta} ya existe con otro contenido; guárdalo con otro nombre")
        m.setdefault(ruta, datos)
    MANIFIESTO.write_text(
        json.dumps(dict(sorted(m.items())), ensure_ascii=False, indent=1) + "\n", encoding="utf-8"
    )


def fecha(texto: str) -> datetime:
    for formato in ("%Y-%m-%d", "%d/%m/%Y", "%d/%m/%y"):
        try:
            return datetime.strptime(texto, formato)
        except ValueError:
            continue
    raise ValueError(f"fecha desconocida: {texto!r}")


def partidos(liga: str, temporada: str) -> list[dict]:
    ruta = CRUDO / "football-datasets" / liga / f"season-{temporada}.csv"
    with ruta.open(encoding="utf-8-sig", errors="replace", newline="") as f:
        return [fila for fila in csv.DictReader(f) if (fila.get("Date") or "").strip()]
