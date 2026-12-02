"""Calcula precision, recall y F1 a partir de etiquetas reales anotadas."""
from pathlib import Path
import pandas as pd
from sklearn.metrics import classification_report, confusion_matrix, accuracy_score

ROOT = Path(__file__).resolve().parent.parent
ARCHIVO_ENTRADA = ROOT / "output" / "resumen_dialectal.csv"
OUTPUT_DIR = ROOT / "output"
ETIQUETAS = ["MX", "AR", "CO", "NEUTRO"]


def evaluar():
    if not ARCHIVO_ENTRADA.exists():
        raise FileNotFoundError(
            f"No existe {ARCHIVO_ENTRADA}. Primero ejecutá python src/main.py"
        )

    df = pd.read_csv(ARCHIVO_ENTRADA, dtype=str, keep_default_na=False)
    if "pais_real" not in df.columns:
        raise ValueError(
            "Falta la columna 'pais_real'. Agregala a resumen_dialectal.csv "
            "y completala manualmente con MX, AR, CO o NEUTRO."
        )
    if "clasificacion" not in df.columns:
        raise ValueError("Falta la columna 'clasificacion' del detector.")

    df["pais_real"] = df["pais_real"].str.strip().str.upper()
    df["clasificacion"] = df["clasificacion"].str.strip().str.upper()
    df = df[df["pais_real"].isin(ETIQUETAS) & df["clasificacion"].isin(ETIQUETAS)].copy()
    if df.empty:
        raise ValueError("No hay filas válidas etiquetadas para evaluar.")

    reales = df["pais_real"]
    predichos = df["clasificacion"]
    reporte = classification_report(
        reales, predichos, labels=ETIQUETAS, output_dict=True,
        zero_division=0
    )

    filas = []
    for etiqueta in ETIQUETAS:
        m = reporte[etiqueta]
        filas.append({
            "variedad": etiqueta,
            "precision": round(m["precision"], 4),
            "recall": round(m["recall"], 4),
            "f1_score": round(m["f1-score"], 4),
            "soporte": int(m["support"])
        })
    metricas = pd.DataFrame(filas)
    metricas.to_csv(OUTPUT_DIR / "metricas_evaluacion.csv", index=False,
                    encoding="utf-8-sig")

    matriz = confusion_matrix(reales, predichos, labels=ETIQUETAS)
    pd.DataFrame(matriz, index=[f"real_{x}" for x in ETIQUETAS],
                 columns=[f"predicho_{x}" for x in ETIQUETAS]).to_csv(
        OUTPUT_DIR / "matriz_confusion.csv", encoding="utf-8-sig"
    )

    print("\nMÉTRICAS POR VARIEDAD")
    print(metricas.to_string(index=False))
    print(f"\nExactitud global (accuracy): {accuracy_score(reales, predichos):.4f}")
    print(f"\nSegmentos evaluados: {len(df)}")
    print("Archivos generados:")
    print("- output/metricas_evaluacion.csv")
    print("- output/matriz_confusion.csv")


if __name__ == "__main__":
    evaluar()
