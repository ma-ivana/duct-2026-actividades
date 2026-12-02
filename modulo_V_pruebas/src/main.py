import json
import sys
from pathlib import Path

# Permite ejecutar: python src/main.py desde la raíz del proyecto.
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))

from procesamiento import (
    cargar_subtitulos, cargar_diccionario, validar_subtitulos
)
from detector import detectar_marcadores, resumir_por_categoria
from analisis_morfologico import cargar_modelo, analizar_morfologia
from clasificador import clasificar
from evaluacion import generar_csv

OUTPUT_DIR = ROOT / "output"

def procesar():
    subtitulos = validar_subtitulos(cargar_subtitulos())
    diccionario = cargar_diccionario()
    nlp = cargar_modelo()

    resultados = []

    for entrada in subtitulos:
        texto = entrada["texto_normalizado"]

        marcadores = detectar_marcadores(texto, diccionario)
        morfologia = analizar_morfologia(texto, nlp)
        clasificacion = clasificar(marcadores, morfologia)

        resultados.append({
            "id": entrada["id"],
            "pelicula": entrada["pelicula"],
            "desde": entrada["desde"],
            "hasta": entrada["hasta"],
            "n_subtitulos": entrada["n_subtitulos"],
            "n_tokens": entrada["n_tokens"],
            "texto": entrada["texto"],
            "clasificacion": clasificacion,
            "marcadores_detectados": marcadores,
            "resumen_categorias": resumir_por_categoria(marcadores),
            "analisis_morfologico": morfologia
        })

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    ruta_json = OUTPUT_DIR / "resultados_dialectales.json"
    with open(ruta_json, "w", encoding="utf-8") as archivo:
        json.dump(resultados, archivo, ensure_ascii=False, indent=2)

    generar_csv(resultados, OUTPUT_DIR)

    print(f"Entradas procesadas: {len(resultados)}")
    print(f"Resultados guardados en: {OUTPUT_DIR}")

if __name__ == "__main__":
    procesar()
