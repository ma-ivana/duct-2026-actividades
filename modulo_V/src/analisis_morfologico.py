import spacy

FORMAS_VOSEANTES = {
    "decís": "decir", "tenés": "tener", "querés": "querer",
    "sabés": "saber", "podés": "poder", "hacés": "hacer",
    "estás": "estar", "hablás": "hablar", "mirás": "mirar",
    "andás": "andar", "vivís": "vivir", "venís": "venir",
    "salís": "salir", "comés": "comer", "corrés": "correr",
    "dormís": "dormir", "sentís": "sentir", "sos": "ser"
}
IMPERATIVOS_VOSEANTES = {
    "vení": "venir", "mirá": "mirar", "hablá": "hablar",
    "andá": "andar", "decí": "decir", "poné": "poner",
    "salí": "salir", "volvé": "volver", "comé": "comer",
    "tomá": "tomar", "pasá": "pasar", "esperá": "esperar",
    "fijate": "fijarse", "quedate": "quedarse",
    "decime": "decir", "contame": "contar", "mostrame": "mostrar",
    "avisame": "avisar", "ayudame": "ayudar"
}

def cargar_modelo():
    try:
        return spacy.load("es_core_news_sm")
    except OSError:
        print("AVISO: no se encontró spaCy es_core_news_sm. "
              "Se omitirá el análisis de lemas. Instalá el modelo con: "
              "python -m spacy download es_core_news_sm")
        return None

def analizar_morfologia(texto, nlp):
    if nlp is None:
        doc = []
    else:
        doc = nlp(texto)

    verbos = []
    for token in doc:
        if token.pos_ in ("VERB", "AUX"):
            verbos.append({
                "forma": token.text,
                "lema": token.lemma_,
                "pos": token.pos_,
                "morfologia": str(token.morph)
            })

    voseo = []
    imperativos = []
    # Se usa tokenización simple también cuando spaCy no está instalado.
    if nlp is not None:
        formas = [t.text.lower() for t in doc]
    else:
        import re
        formas = re.findall(r"\b[\wáéíóúüñ]+\b", texto.lower())

    for forma in formas:
        if forma in FORMAS_VOSEANTES:
            voseo.append({
                "forma": forma, "lema": FORMAS_VOSEANTES[forma],
                "tipo": "voseo_verbal"
            })
        if forma in IMPERATIVOS_VOSEANTES:
            imperativos.append({
                "forma": forma, "lema": IMPERATIVOS_VOSEANTES[forma],
                "tipo": "imperativo_voseante"
            })

    return {
        "verbos": verbos,
        "voseo": voseo,
        "imperativos_voseantes": imperativos
    }
