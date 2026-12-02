import pandas as pd
from pathlib import Path

def generar_csv(resultados, output_dir):
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    filas_resumen = []
    filas_marcadores = []

    for item in resultados:
        base = {
            "id": item["id"],
            "pelicula": item["pelicula"],
            "desde": item["desde"],
            "hasta": item["hasta"],
            "clasificacion": item["clasificacion"]["clasificacion"],
            "n_tokens": item["n_tokens"]
        }
        for pais, puntos in item["clasificacion"]["puntuaciones"].items():
            base[f"puntos_{pais.lower()}"] = puntos
        base["voseo_detectado"] = item["clasificacion"]["voseo_detectado"]
        filas_resumen.append(base)

        for marcador in item["marcadores_detectados"]:
            filas_marcadores.append({
                "id": item["id"],
                "pelicula": item["pelicula"],
                "pais": marcador["pais"],
                "marcador": marcador["marcador"],
                "coincidencia": marcador["coincidencia"],
                "categoria": marcador["categoria"],
                "peso": marcador["peso"],
                "ambiguedad": marcador["ambiguedad"]
            })

    pd.DataFrame(filas_resumen).to_csv(
        output_dir / "resumen_dialectal.csv",
        index=False, encoding="utf-8-sig"
    )
    pd.DataFrame(filas_marcadores).to_csv(
        output_dir / "frecuencias_marcadores.csv",
        index=False, encoding="utf-8-sig"
    )
