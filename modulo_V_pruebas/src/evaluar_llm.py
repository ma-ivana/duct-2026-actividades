"""Evalúa uno o más sistemas (LLM, diccionario...) contra el gold anotado a mano.

Calcula por clase precisión, recall y F1, además de macro-F1, weighted-F1, accuracy,
kappa de Cohen, matriz de confusión e intervalo de confianza (bootstrap) del macro-F1.

Uso:
    python src/evaluar_llm.py --gold data/gold_anotado.csv \
        --pred LLM=output/resultados_llm_v1_xxx.json \
        --pred Diccionario=output/pred_diccionario.json
Cada archivo de predicciones es un JSON: [{"id": "...", "variante": "AR"}, ...]
"""
from __future__ import annotations

import argparse
import csv
import json
import random
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
K = ["MX", "AR", "CO", "NEUTRO"]


def metricas(gold: list[str], pred: list[str]) -> dict:
    M = [[0] * 4 for _ in K]
    for g, p in zip(gold, pred):
        M[K.index(g)][K.index(p)] += 1
    n = len(gold) or 1
    clases = []
    for i, k in enumerate(K):
        tp = M[i][i]
        fp = sum(M[r][i] for r in range(4)) - tp
        fn = sum(M[i]) - tp
        p = tp / (tp + fp) if tp + fp else 0.0
        r = tp / (tp + fn) if tp + fn else 0.0
        f = 2 * p * r / (p + r) if p + r else 0.0
        clases.append({"clase": k, "precision": p, "recall": r, "f1": f, "soporte": tp + fn})
    con_soporte = [c for c in clases if c["soporte"] > 0]
    macro = sum(c["f1"] for c in con_soporte) / (len(con_soporte) or 1)
    weighted = sum(c["f1"] * c["soporte"] for c in clases) / n
    acc = sum(M[i][i] for i in range(4)) / n
    pe = sum(sum(M[i]) * sum(M[r][i] for r in range(4)) for i in range(4)) / (n * n)
    kappa = (acc - pe) / (1 - pe) if pe < 1 else 0.0
    return {"M": M, "clases": clases, "macro_f1": macro, "weighted_f1": weighted,
            "accuracy": acc, "kappa": kappa}


def bootstrap_macro_f1(gold, pred, b: int = 1000, semilla: int = 42):
    rnd = random.Random(semilla)
    n = len(gold)
    vals = []
    for _ in range(b):
        idx = [rnd.randrange(n) for _ in range(n)]
        vals.append(metricas([gold[i] for i in idx], [pred[i] for i in idx])["macro_f1"])
    vals.sort()
    return vals[int(0.025 * b)], vals[int(0.975 * b) - 1]


def normalizar(v) -> str:
    v = str(v or "").strip().upper()
    return v if v in K else "NEUTRO"


def leer_gold(ruta: Path) -> list[dict]:
    with ruta.open(encoding="utf-8-sig", newline="") as f:
        filas = [r for r in csv.DictReader(f) if (r.get("etiqueta") or "").strip()]
    malas = [r["id"] for r in filas if r["etiqueta"].strip().upper() not in K]
    if malas:
        raise SystemExit(f"Etiquetas inválidas (usá MX, AR, CO o NEUTRO) en: {malas[:5]}")
    return [{"id": r["id"], "texto": r.get("texto", ""), "etiqueta": r["etiqueta"].strip().upper()}
            for r in filas]


def leer_pred(ruta: Path) -> dict:
    datos = json.loads(ruta.read_text(encoding="utf-8"))
    return {d["id"]: normalizar(d.get("variante") or d.get("prediccion")) for d in datos
            if d.get("variante") or d.get("prediccion")}


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--gold", type=Path, default=RAIZ / "data" / "gold_anotado.csv")
    ap.add_argument("--pred", action="append", required=True, metavar="NOMBRE=RUTA")
    ap.add_argument("--salida", type=Path, default=RAIZ / "output")
    a = ap.parse_args()

    gold = leer_gold(a.gold)
    if not gold:
        raise SystemExit(f"No hay ventanas con etiqueta en {a.gold}. Completá la columna 'etiqueta'.")
    a.salida.mkdir(parents=True, exist_ok=True)
    (a.salida / "gold_anotado.json").write_text(
        json.dumps(gold, ensure_ascii=False, indent=2), encoding="utf-8")
    G = [g["etiqueta"] for g in gold]
    print(f"Gold: {len(G)} ventanas anotadas")
    comp = []
    for item in a.pred:
        nombre, ruta = item.split("=", 1)
        pm = leer_pred(Path(ruta))
        faltan = sum(1 for g in gold if g["id"] not in pm)
        P = [pm.get(g["id"], "NEUTRO") for g in gold]
        m = metricas(G, P)
        lo, hi = bootstrap_macro_f1(G, P)
        slug = nombre.lower().replace(" ", "_")
        with (a.salida / f"metricas_{slug}.csv").open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=m["clases"][0].keys()); w.writeheader(); w.writerows(m["clases"])
        with (a.salida / f"matriz_confusion_{slug}.csv").open("w", newline="", encoding="utf-8") as f:
            w = csv.writer(f); w.writerow(["real\\predicho"] + K)
            for k, fila in zip(K, m["M"]):
                w.writerow([k] + fila)
        comp.append({"sistema": nombre, "macro_f1": round(m["macro_f1"], 4), "ic95_bajo": round(lo, 4),
                     "ic95_alto": round(hi, 4), "weighted_f1": round(m["weighted_f1"], 4),
                     "accuracy": round(m["accuracy"], 4), "kappa": round(m["kappa"], 4),
                     "sin_prediccion": faltan})
        print(f"\n== {nombre} (sin predicción para {faltan} ventanas, contadas como NEUTRO)")
        for c in m["clases"]:
            print(f"  {c['clase']:7} P={c['precision']:.3f} R={c['recall']:.3f} F1={c['f1']:.3f} n={c['soporte']}")
        print(f"  macro-F1={m['macro_f1']:.3f} IC95%=[{lo:.3f}, {hi:.3f}] acc={m['accuracy']:.3f} kappa={m['kappa']:.3f}")
    with (a.salida / "comparacion_sistemas.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=comp[0].keys()); w.writeheader(); w.writerows(comp)
    print(f"\nResultados en {a.salida}")


if __name__ == "__main__":
    main()
