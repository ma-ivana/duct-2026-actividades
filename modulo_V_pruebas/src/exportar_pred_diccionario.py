"""Convierte output/resumen_dialectal.csv (resultado del diccionario) al formato común
[{"id": ..., "variante": "MX|AR|CO|NEUTRO"}] que usan evaluar_llm.py y veredicto.py.

Así el diccionario y el LLM se pueden comparar con las mismas métricas y el mismo gold.

Regla de conversión de la columna `clasificacion` (sin distinguir mayúsculas ni tildes):
  contiene "argentin" o es "AR" -> AR      contiene "mexic" o es "MX" -> MX
  contiene "colombi"  o es "CO" -> CO      cualquier otra cosa (neutro, vacío...) -> NEUTRO
Si la ventana está empatada (columna `empate`), por defecto se cuenta como NEUTRO
(--empate clasificacion usa lo que diga `clasificacion`).

Uso:
    python src/exportar_pred_diccionario.py
    python src/evaluar_llm.py --gold data/gold_anotado.csv \
        --pred Diccionario=output/pred_diccionario.json --pred LLM=output/resultados_llm_v1_x.json
"""
from __future__ import annotations

import argparse
import csv
import json
import unicodedata
from collections import Counter
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]


def _norm(s: str) -> str:
    s = unicodedata.normalize("NFD", (s or "").strip().lower())
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


def a_variante(valor: str) -> str:
    n = _norm(valor)
    if "argentin" in n or n == "ar":
        return "AR"
    if "mexic" in n or n == "mx":
        return "MX"
    if "colombi" in n or n == "co":
        return "CO"
    return "NEUTRO"


def es_verdadero(valor: str) -> bool:
    return _norm(valor) in {"true", "1", "si", "yes", "verdadero", "x"}


def convertir(filas: list[dict], empate: str = "neutro") -> tuple[list[dict], Counter]:
    salida, mapeo = [], Counter()
    for f in filas:
        crudo = f.get("clasificacion", "")
        if empate == "neutro" and es_verdadero(f.get("empate", "")):
            v = "NEUTRO"
        else:
            v = a_variante(crudo)
        mapeo[(crudo, v)] += 1
        salida.append({"id": f["id"], "variante": v})
    return salida, mapeo


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--entrada", type=Path, default=RAIZ / "output" / "resumen_dialectal.csv")
    ap.add_argument("--salida", type=Path, default=RAIZ / "output" / "pred_diccionario.json")
    ap.add_argument("--empate", choices=["neutro", "clasificacion"], default="neutro")
    a = ap.parse_args()
    with a.entrada.open(encoding="utf-8-sig", newline="") as f:
        filas = list(csv.DictReader(f))
    salida, mapeo = convertir(filas, a.empate)
    a.salida.write_text(json.dumps(salida, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"{len(salida)} ventanas -> {a.salida}\n\nConversión de la columna 'clasificacion':")
    for (crudo, v), n in sorted(mapeo.items(), key=lambda x: -x[1]):
        print(f"  {crudo!r:28} -> {v:7} ({n})")
    print(f"\nEmpates tratados como: {'NEUTRO' if a.empate == 'neutro' else 'su clasificación'}")
    print("Revisá la tabla: si algún valor quedó en NEUTRO por error, avisame o ajustá a_variante().")


if __name__ == "__main__":
    main()
