"""Paso 2 - Ventanas de subtítulos consecutivos.

Un subtítulo suelto tiene ~6 palabras: casi nunca alcanza para detectar una variante
del español. Se agrupan N subtítulos consecutivos en una "ventana", que pasa a ser la
unidad de análisis de todo el proyecto (léxico, LLM y métricas).

Lee  : output/json/<pelicula>.json   (salida del Paso 1)
Escribe: output/ventanas.json         (todas las películas)
         data/subtitulos.json          (mismo contenido; es la entrada de main.py)
         output/ventanas_resumen.csv

Uso:
    python src/ventanas.py                 # ventanas de 10 subtítulos, sin solape
    python src/ventanas.py --tam 8 --solape 2
"""
from __future__ import annotations

import argparse
import csv
import json
import statistics
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
DIR_JSON = RAIZ / "output" / "json"
DIR_OUT = RAIZ / "output"
DIR_DATA = RAIZ / "data"

TAM_DEFECTO = 10
SOLAPE_DEFECTO = 0


def crear_ventanas(subs: list[str], tam: int = TAM_DEFECTO, solape: int = SOLAPE_DEFECTO) -> list[dict]:
    """Agrupa subtítulos en ventanas de `tam` elementos.

    - `solape`: cuántos subtítulos se repiten entre ventanas consecutivas.
    - Si queda un resto menor a la mitad de `tam`, se une a la ventana anterior
      (para no tener ventanas demasiado cortas para clasificar).
    - Los índices `desde` y `hasta` son posiciones en la lista (hasta es exclusivo),
      lo que permite volver al subtítulo original.
    """
    if tam < 1:
        raise ValueError("tam debe ser >= 1")
    if not 0 <= solape < tam:
        raise ValueError("solape debe cumplir 0 <= solape < tam")

    paso = tam - solape
    rangos = []
    inicio = 0
    while inicio < len(subs):
        fin = min(inicio + tam, len(subs))
        rangos.append([inicio, fin])
        if fin == len(subs):
            break
        inicio += paso

    if len(rangos) > 1 and (rangos[-1][1] - rangos[-1][0]) < tam / 2:
        resto = rangos.pop()
        rangos[-1][1] = resto[1]

    return [
        {"desde": d, "hasta": h, "n_subtitulos": h - d,
         "n_tokens": sum(len(s.split()) for s in subs[d:h]),
         "texto": "\n".join(subs[d:h])}
        for d, h in rangos
    ]


def procesar(dir_json: Path = DIR_JSON, dir_out: Path = DIR_OUT,
             tam: int = TAM_DEFECTO, solape: int = SOLAPE_DEFECTO,
             dir_data: Path = DIR_DATA) -> list[dict]:
    archivos = sorted(p for p in dir_json.glob("*.json"))
    if not archivos:
        print(f"No encontré JSON en {dir_json}. ¿Corriste el Paso 1?")
        return []

    todas, filas = [], []
    for ruta in archivos:
        subs = json.loads(ruta.read_text(encoding="utf-8"))
        vs = crear_ventanas(subs, tam, solape)
        for i, v in enumerate(vs):
            todas.append({"id": f"{ruta.stem}_{i:04d}", "pelicula": ruta.stem, **v})
        tokens = [v["n_tokens"] for v in vs]
        filas.append({
            "pelicula": ruta.stem, "subtitulos": len(subs), "ventanas": len(vs),
            "tokens_mediana": statistics.median(tokens), "tokens_min": min(tokens),
            "tokens_max": max(tokens),
        })

    contenido = json.dumps(todas, ensure_ascii=False, indent=2)
    dir_out.mkdir(parents=True, exist_ok=True)
    dir_data.mkdir(parents=True, exist_ok=True)
    (dir_out / "ventanas.json").write_text(contenido, encoding="utf-8")
    (dir_data / "subtitulos.json").write_text(contenido, encoding="utf-8")
    with (dir_out / "ventanas_resumen.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=filas[0].keys())
        w.writeheader()
        w.writerows(filas)
    for fila in filas:
        print(fila)
    print(f"\nTotal de ventanas: {len(todas)}")
    return todas


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--tam", type=int, default=TAM_DEFECTO, help="subtítulos por ventana")
    ap.add_argument("--solape", type=int, default=SOLAPE_DEFECTO, help="subtítulos compartidos")
    args = ap.parse_args()
    procesar(tam=args.tam, solape=args.solape)
