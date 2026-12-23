"""Copia a data/raw/ los archivos usados de repositorios de GitHub, en un commit fijo.

Uso: python -m fase0.copiar_github CARPETA_CON_LOS_CLONES
La carpeta debe tener football-datasets, football.json y south-america ya clonados.
"""
from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

from fase0.comun import CRUDO, LIGAS, PRUEBA, RAIZ, TEMPORADAS, anotar, sha256


def lista() -> list[tuple[str, str, str]]:
    """(repositorio, ruta de origen, ruta bajo data/raw)."""
    r = []
    for liga, (_, clave) in LIGAS.items():
        for t in TEMPORADAS:
            r.append(("datasets/football-datasets", f"datasets/{liga}/season-{t}.csv",
                      f"football-datasets/{liga}/season-{t}.csv"))
            # Para el contraste, solo temporadas de desarrollo.
            if "1415" <= t and t not in PRUEBA:
                r.append(("openfootball/football.json", f"20{t[:2]}-{t[2:]}/{clave}.json",
                          f"openfootball/{clave}/20{t[:2]}-{t[2:]}.json"))
    for a in (2023, 2024, 2025):
        r.append(("openfootball/south-america", f"colombia/{a}_co1.txt", f"openfootball/co.1/{a}_co1.txt"))
    return r


def main(clones: Path) -> None:
    versiones, entradas = {}, {}
    for repo, origen, destino in lista():
        base = clones / repo.split("/")[1]
        if repo not in versiones:
            versiones[repo] = subprocess.run(
                ["git", "-C", str(base), "log", "-1", "--format=%H %cs"],
                check=True, capture_output=True, text=True).stdout.split()
        if not (base / origen).exists():
            print("no existe en la fuente:", repo, origen)
            continue
        final = CRUDO / destino
        if not final.exists():
            final.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(base / origen, final)
        commit, dia = versiones[repo]
        entradas[str(final.relative_to(RAIZ))] = {
            "fuente": f"https://github.com/{repo}/blob/{commit}/{origen}",
            "version": dia, "sha256": sha256(final)}
    anotar(entradas)
    print(len(entradas), "archivos anotados")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
