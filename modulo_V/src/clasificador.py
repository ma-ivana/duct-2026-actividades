PAISES = ["Argentina", "México", "Colombia"]

def clasificar(encontrados, morfologia, minimo=3, margen=2):
    # Cada marcador se cuenta una sola vez por país y nombre,
    # aunque el patrón tenga varias variantes coincidentes.
    puntuaciones = {pais: 0 for pais in PAISES}
    evidencias = {pais: [] for pais in PAISES}
    vistos = set()

    for item in encontrados:
        pais = item["pais"]
        clave = (pais, item["marcador"])
        if pais not in puntuaciones or clave in vistos:
            continue
        vistos.add(clave)
        puntuaciones[pais] += item["peso"]
        evidencias[pais].append(item["marcador"])

    # El voseo es compartido: se registra como evidencia ambigua
    # y no se adjudica automáticamente a Argentina o Colombia.
    cantidad_voseo = len(morfologia.get("voseo", []))
    cantidad_imperativos = len(morfologia.get("imperativos_voseantes", []))
    voseo_total = cantidad_voseo + cantidad_imperativos

    if voseo_total:
        evidencias["Argentina"].append("voseo_compartido")
        evidencias["Colombia"].append("voseo_compartido")

    orden = sorted(puntuaciones.items(), key=lambda x: x[1], reverse=True)
    primero, segundo = orden[0], orden[1]

    if primero[1] < minimo:
        etiqueta = "Indeterminado"
    elif primero[1] - segundo[1] < margen:
        etiqueta = "Ambiguo"
    else:
        etiqueta = primero[0]

    total = sum(puntuaciones.values())
    confianza_relativa = round(primero[1] / total, 3) if total else 0.0

    return {
        "clasificacion": etiqueta,
        "puntuaciones": puntuaciones,
        "evidencias": evidencias,
        "voseo_detectado": voseo_total,
        "confianza_relativa": confianza_relativa
    }
