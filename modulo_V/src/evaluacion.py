import pandas as pd
from pathlib import Path

ETIQUETAS = ["MX", "AR", "CO", "NEUTRO"]


def generar_csv(resultados, output_dir):
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    filas_resumen = []
    filas_marcadores = []

    for item in resultados:
        clasif = item["clasificacion"]
        base = {
            "id": item["id"],
            "pelicula": item["pelicula"],
            "desde": item["desde"],
            "hasta": item["hasta"],
            "clasificacion": clasif["clasificacion"],
            "empate": clasif.get("empate", False),
            "paises_empatados": ",".join(clasif.get("paises_empatados", [])),
            "n_tokens": item["n_tokens"]
        }
        for pais, puntos in clasif["puntuaciones"].items():
            base[f"puntos_{pais.lower()}"] = puntos
        base["voseo_detectado"] = clasif["voseo_detectado"]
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

    df_resumen = pd.DataFrame(filas_resumen)
    df_resumen.to_csv(output_dir / "resumen_dialectal.csv",
                      index=False, encoding="utf-8-sig")
    pd.DataFrame(filas_marcadores).to_csv(
        output_dir / "frecuencias_marcadores.csv",
        index=False, encoding="utf-8-sig"
    )

    # Cantidad y porcentaje de segmentos de cada etiqueta por película.
    if not df_resumen.empty:
        conteos = (df_resumen.groupby(["pelicula", "clasificacion"])
                   .size().unstack(fill_value=0))
        for etiqueta in ETIQUETAS:
            if etiqueta not in conteos.columns:
                conteos[etiqueta] = 0
        conteos = conteos[ETIQUETAS]
        totales = conteos.sum(axis=1)
        salida = pd.DataFrame({"total_segmentos": totales})
        for etiqueta in ETIQUETAS:
            salida[f"cantidad_{etiqueta}"] = conteos[etiqueta]
            salida[f"porcentaje_{etiqueta}"] = (
                conteos[etiqueta] / totales * 100
            ).round(2)
        salida = salida.reset_index()
        salida.to_csv(output_dir / "resumen_por_pelicula.csv",
                      index=False, encoding="utf-8-sig")
    else:
        pd.DataFrame(columns=["pelicula", "total_segmentos"]).to_csv(
            output_dir / "resumen_por_pelicula.csv",
            index=False, encoding="utf-8-sig"
        )
