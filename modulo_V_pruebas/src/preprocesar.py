"""Paso 1 - Preprocesamiento de subtítulos.

Convierte cada .txt de data/ en un .json de output/json/ con una lista de
strings: un string por subtítulo, en minúsculas y sin puntuación.

Acepta dos formatos de entrada:
  * SRT (con índices y líneas "00:01:02,000 --> 00:01:04,500")
  * texto plano (un subtítulo por línea)

Uso:
    python src/preprocesar.py
    python src/preprocesar.py --data data --out output/json
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import statistics
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
DIR_DATA = RAIZ / "data"
DIR_JSON = RAIZ / "output" / "json"

ENCODINGS = ("utf-8-sig", "utf-8", "cp1252", "latin-1")

# Acepta "00:01:02,000 --> 00:01:04,500" (SRT) y "00:00:03 - 00:00:05" (exportaciones tipo NoteGPT)
RE_TIEMPO = re.compile(
    r"\d{1,2}:\d{2}:\d{2}(?:[,.]\d{1,3})?\s*(?:-->|-)\s*\d{1,2}:\d{2}:\d{2}(?:[,.]\d{1,3})?"
)
RE_HTML = re.compile(r"<[^>]+>")                 # <i>, </i>, <font ...>
RE_ASS = re.compile(r"\{[^}]*\}")                # {\an8}
RE_ACOTACION = re.compile(r"\[[^\]]*\]|\([^)]*\)")  # [música], (risas)
RE_HABLANTE = re.compile(r"^\s*[A-ZÁÉÍÓÚÑÜ][A-ZÁÉÍÓÚÑÜ .'-]{1,20}:\s*")  # DOC: hola
RE_NO_PALABRA = re.compile(r"[^\w\s]|_", re.UNICODE)  # deja letras (con tilde), ñ, dígitos
RE_ESPACIOS = re.compile(r"\s+")


def leer_texto(ruta: Path) -> str:
    """Lee el archivo probando varias codificaciones."""
    datos = ruta.read_bytes()
    for enc in ENCODINGS:
        try:
            return datos.decode(enc)
        except UnicodeDecodeError:
            continue
    return datos.decode("utf-8", errors="replace")


def limpiar_linea(linea: str) -> str:
    """Limpia una línea de subtítulo (sin unir con otras)."""
    linea = RE_HTML.sub(" ", linea)
    linea = RE_ASS.sub(" ", linea)
    linea = RE_ACOTACION.sub(" ", linea)
    linea = RE_HABLANTE.sub("", linea)   # antes de pasar a minúsculas
    linea = linea.lower()
    linea = RE_NO_PALABRA.sub(" ", linea)
    return RE_ESPACIOS.sub(" ", linea).strip()


def segmentar(texto: str) -> list[list[str]]:
    """Devuelve los subtítulos crudos (cada uno es una lista de líneas)."""
    texto = texto.replace("\r\n", "\n").replace("\r", "\n")
    if RE_TIEMPO.search(texto):  # formato SRT
        subs = []
        for bloque in re.split(r"\n\s*\n", texto):
            lineas = [l for l in bloque.split("\n") if l.strip()]
            if lineas and lineas[0].strip().isdigit():
                lineas = lineas[1:]
            lineas = [l for l in lineas if not RE_TIEMPO.search(l)]
            if lineas:
                subs.append(lineas)
        return subs
    return [[l] for l in texto.split("\n") if l.strip()]  # texto plano


def texto_a_subtitulos(texto: str) -> list[str]:
    """Texto completo -> lista de subtítulos limpios (sin vacíos)."""
    limpios = []
    for lineas in segmentar(texto):
        unido = " ".join(limpiar_linea(l) for l in lineas)
        unido = RE_ESPACIOS.sub(" ", unido).strip()
        if unido:
            limpios.append(unido)
    return limpios


def estadisticas(subs: list[str]) -> dict:
    tokens = [t for s in subs for t in s.split()]
    return {
        "lineas": len(subs),
        "tokens": len(tokens),
        "vocabulario": len(set(tokens)),
        "mediana_tokens_por_linea": statistics.median(len(s.split()) for s in subs) if subs else 0,
    }


def procesar_archivo(ruta_txt: Path, dir_salida: Path) -> dict:
    subs = texto_a_subtitulos(leer_texto(ruta_txt))
    dir_salida.mkdir(parents=True, exist_ok=True)
    destino = dir_salida / f"{ruta_txt.stem}.json"
    destino.write_text(json.dumps(subs, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"archivo": ruta_txt.name, **estadisticas(subs)}


def main(dir_data: Path = DIR_DATA, dir_out: Path = DIR_JSON) -> list[dict]:
    txts = sorted(dir_data.glob("*.txt"))
    if not txts:
        print(f"No encontré archivos .txt en {dir_data}")
        return []
    filas = [procesar_archivo(t, dir_out) for t in txts]
    resumen = dir_out / "resumen_preprocesamiento.csv"
    with resumen.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=filas[0].keys())
        w.writeheader()
        w.writerows(filas)
    for fila in filas:
        print(fila)
    print(f"\nJSON en {dir_out}\nResumen en {resumen}")
    return filas


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--data", type=Path, default=DIR_DATA)
    ap.add_argument("--out", type=Path, default=DIR_JSON)
    args = ap.parse_args()
    main(args.data, args.out)
