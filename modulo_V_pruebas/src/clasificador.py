PAISES = ["Argentina", "México", "Colombia"]
CODIGOS = {"Argentina": "AR", "México": "MX", "Colombia": "CO"}


def clasificar(encontrados, morfologia=None):
    """Asigna MX/AR/CO según el mayor puntaje de marcadores, o NEUTRO.

    El voseo se conserva como evidencia compartida, pero no suma puntos,
    porque aparece tanto en Argentina como en algunas zonas de Colombia.
    En caso de empate, se informa en ``empate`` y se aplica un desempate
    estable por orden MX, AR, CO para mantener una única etiqueta por segmento.
    """
    morfologia = morfologia or {}
    puntuaciones = {pais: 0 for pais in PAISES}
    evidencias = {pais: [] for pais in PAISES}
    vistos = set()

    for item in encontrados:
        pais = item.get("pais")
        nombre = item.get("marcador", "sin_nombre")
        clave = (pais, nombre)
        if pais not in puntuaciones or clave in vistos:
            continue
        vistos.add(clave)
        peso = item.get("peso", 1)
        if not isinstance(peso, (int, float)) or peso <= 0:
            continue
        puntuaciones[pais] += peso
        evidencias[pais].append(nombre)

    voseo_total = (len(morfologia.get("voseo", [])) +
                   len(morfologia.get("imperativos_voseantes", [])))
    if voseo_total:
        evidencias["Argentina"].append("voseo_compartido")
        evidencias["Colombia"].append("voseo_compartido")

    if not any(puntuaciones.values()):
        etiqueta = "NEUTRO"
        empate = False
        paises_empatados = []
    else:
        maximo = max(puntuaciones.values())
        ganadores = [p for p in PAISES if puntuaciones[p] == maximo]
        empate = len(ganadores) > 1
        paises_empatados = [CODIGOS[p] for p in ganadores] if empate else []
        # Desempate estable: MX, AR, CO. La existencia del empate queda
        # explícita en el resultado para que pueda revisarse manualmente.
        prioridad = ["México", "Argentina", "Colombia"]
        ganador = next(p for p in prioridad if p in ganadores)
        etiqueta = CODIGOS[ganador]

    total = sum(puntuaciones.values())
    maximo = max(puntuaciones.values()) if total else 0
    confianza_relativa = round(maximo / total, 3) if total else 0.0

    return {
        "clasificacion": etiqueta,
        "puntuaciones": puntuaciones,
        "evidencias": evidencias,
        "voseo_detectado": voseo_total,
        "confianza_relativa": confianza_relativa,
        "empate": empate,
        "paises_empatados": paises_empatados
    }
