"""Completa la columna `pais_real` de output/resumen_dialectal.csv (solo modulo_V_pruebas).

`main.py` regenera el CSV en cada corrida y la columna se pierde; este script la vuelve a
agregar deduciendo el país del nombre de la película (argentin -> AR, colombi -> CO, mexic -> MX).
Para casos que no se deducen: --mapa "Nombre exacto de la película=AR" (repetible).
Por defecto no pisa valores ya escritos (usá --forzar para sobrescribir).

Uso (después de main.py):
    python src/agregar_pais_real.py
"""
from __future__ import annotations

import argparse
import csv
import unicodedata
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
VALIDOS = {"MX", "AR", "CO", "NEUTRO"}


def pais_del_nombre(nombre: str) -> str | None:
    n = "".join(c for c in unicodedata.normalize("NFD", nombre.lower()) if unicodedata.category(c) != "Mn")
    for clave, pais in (("argentin", "AR"), ("colombi", "CO"), ("mexic", "MX")):
        if clave in n:
            return pais
    return None


def completar(filas: list[dict], mapa: dict | None = None, forzar: bool = False):
    mapa = mapa or {}
    sin_pais = set()
    for f in filas:
        if f.get("pais_real", "").strip() and not forzar:
            continue
        pais = mapa.get(f["pelicula"]) or pais_del_nombre(f["pelicula"])
        if pais:
            f["pais_real"] = pais
        else:
            f["pais_real"] = f.get("pais_real", "")
            sin_pais.add(f["pelicula"])
    return filas, sorted(sin_pais)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--entrada", type=Path, default=RAIZ / "output" / "resumen_dialectal.csv")
    ap.add_argument("--mapa", action="append", default=[], metavar="PELICULA=PAIS")
    ap.add_argument("--forzar", action="store_true")
    a = ap.parse_args()
    mapa = {}
    for m in a.mapa:
        k, v = m.split("=", 1)
        if v.strip().upper() not in VALIDOS:
            raise SystemExit(f"País inválido en --mapa: {v!r} (usá MX, AR, CO o NEUTRO)")
        mapa[k] = v.strip().upper()
    with a.entrada.open(encoding="utf-8-sig", newline="") as f:
        lector = csv.DictReader(f)
        campos = list(lector.fieldnames)
        filas = list(lector)
    if "pais_real" not in campos:
        campos.append("pais_real")
        for fila in filas:
            fila["pais_real"] = ""
    filas, sin = completar(filas, mapa, a.forzar)
    with a.entrada.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=campos)
        w.writeheader()
        w.writerows(filas)
    cuenta = {}
    for fila in filas:
        cuenta[(fila["pelicula"], fila["pais_real"])] = cuenta.get((fila["pelicula"], fila["pais_real"]), 0) + 1
    for (peli, pais), n in sorted(cuenta.items()):
        print(f"  {peli[:45]:45} -> {pais or '(vacío)'} ({n} ventanas)")
    if sin:
        print("\nNo pude deducir el país de:", *sin, sep="\n  ")
        print('Usá --mapa "NOMBRE=AR" para indicarlo.')


if __name__ == "__main__":
    main()