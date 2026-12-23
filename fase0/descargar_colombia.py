"""Descarga de RSSSF los resultados de la Primera A de Colombia, una página por año.

Uso: python -m fase0.descargar_colombia
RSSSF permite copiar citando a los autores. Aun así se respeta su robots.txt, se pide una página
cada 5 segundos y no se vuelve a bajar lo que ya está. Imprime cuántos marcadores hay por año;
de las temporadas de prueba no se imprime nada más que ese conteo.
"""
from __future__ import annotations

import re
import time
import urllib.error
import urllib.request
from datetime import date
from urllib.robotparser import RobotFileParser

from fase0.comun import CRUDO, RAIZ, anotar, sha256

SITIO = "https://rsssf.org"
ANIOS = range(2017, 2027)
AGENTE = "proyecto-futbol-academico/1.0 (uso personal, una descarga)"
# «Equipo   2-1 Otro», pero no las filas de la tabla de posiciones («18.Equipo  20 5 5 10 21-27 20»)
MARCADOR = re.compile(r"^(?!\s*\d+\.)\s*\D.*?\s(\d{1,2})-(\d{1,2})\s+\D")


def contar_marcadores(pagina: str) -> int:
    """Marcadores de la liga; se corta donde empieza la Copa Colombia."""
    texto = re.sub(r"<[^>]+>", "", pagina)
    titulos = [m.start() for m in re.finditer(r"^\s*Copa Colombia \d{4}\s*$", texto, re.M)]
    if len(titulos) > 1:  # el primero es el índice de la página
        texto = texto[: titulos[-1]]
    return sum(bool(MARCADOR.match(linea)) for linea in texto.splitlines())


def pedir(url: str) -> bytes:
    with urllib.request.urlopen(
            urllib.request.Request(url, headers={"User-Agent": AGENTE}), timeout=60) as r:
        return r.read()


def permitido(sitio: str) -> bool:
    robots = RobotFileParser()
    try:
        robots.parse(pedir(f"{sitio}/robots.txt").decode("latin-1").splitlines())
    except urllib.error.HTTPError as e:
        return e.code == 404  # sin robots.txt no hay prohibición; con otro error, no se sigue
    return robots.can_fetch(AGENTE, f"{sitio}/tablesc/")


def main(sitio: str = SITIO, espera: float = 5) -> None:
    if not permitido(sitio):
        raise SystemExit("el robots.txt de RSSSF no permite la descarga: Colombia no entra por esta vía")
    carpeta = CRUDO / "rsssf"
    carpeta.mkdir(parents=True, exist_ok=True)
    for anio in ANIOS:
        ruta = carpeta / f"col{anio}_{date.today():%Y%m%d}.html"
        if not ruta.exists():
            try:
                contenido = pedir(f"{sitio}/tablesc/col{anio}.html")
            except urllib.error.HTTPError as e:
                print(anio, "no disponible:", e.code)
                continue
            ruta.write_bytes(contenido)
            time.sleep(espera)
        anotar({str(ruta.relative_to(RAIZ)): {
            "fuente": f"{sitio}/tablesc/col{anio}.html", "version": f"{date.today()}",
            "sha256": sha256(ruta)}})
        print(anio, contar_marcadores(ruta.read_text(encoding="latin-1")), "marcadores")


if __name__ == "__main__":
    main()
