"""Genera la muestra de ventanas para anotar a mano (gold standard).

Toma N ventanas por película al azar (semilla fija) y las mezcla. Anotá la columna
'etiqueta' con MX, AR, CO o NEUTRO y guardá el archivo como data/gold_anotado.csv.
Consejo: anotá mirando solo 'texto' (no el id, que incluye el nombre de la película).

Uso:  python src/preparar_muestra.py --n 40
"""
import argparse
import csv
import json
import random
from collections import defaultdict
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]


def muestrear(ventanas, n, semilla=42):
    rnd = random.Random(semilla)
    por_peli = defaultdict(list)
    for v in ventanas:
        por_peli[v["pelicula"]].append(v)
    elegidas = []
    for peli in sorted(por_peli):
        vs = por_peli[peli]
        elegidas += rnd.sample(vs, min(n, len(vs)))
    rnd.shuffle(elegidas)
    return elegidas


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--n", type=int, default=40, help="ventanas por película")
    ap.add_argument("--entrada", type=Path, default=RAIZ / "data" / "subtitulos.json")
    ap.add_argument("--salida", type=Path, default=RAIZ / "data" / "muestra_para_anotar.csv")
    a = ap.parse_args()
    ventanas = json.loads(a.entrada.read_text(encoding="utf-8"))
    muestra = muestrear(ventanas, a.n)
    with a.salida.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["id", "texto", "etiqueta"])
        for v in muestra:
            w.writerow([v["id"], v["texto"].replace("\n", " / "), ""])
    print(f"{len(muestra)} ventanas para anotar en {a.salida}")


if __name__ == "__main__":
    main()
