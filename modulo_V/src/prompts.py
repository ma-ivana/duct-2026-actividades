"""Prompts del Paso 4 (clasificación con LLM).

Cada prompt tiene un identificador. NO se editan los existentes: si cambiás algo,
creá uno nuevo (v3, v4...) para poder comparar resultados y documentarlos en el README.
"""

_BASE = """Sos un lingüista especializado en variedades del español de América.
Vas a recibir un fragmento de subtítulos de una película o serie (varios subtítulos consecutivos, en minúsculas y sin puntuación).
Tu tarea es decidir si el fragmento contiene marcas propias del español de un país concreto:
- MX: México
- AR: Argentina
- CO: Colombia
- NEUTRO: no hay marcas suficientes para atribuirlo a uno de esos tres países
Tené en cuenta voseo, tuteo y usted, léxico, diminutivos, muletillas y expresiones.
Importante: muchas palabras se usan en varios países. No elijas un país por una sola marca débil o ambigua; si la evidencia no alcanza, respondé NEUTRO.
Basate solo en el texto del fragmento.
Respondé únicamente con un objeto JSON, sin texto adicional ni formato markdown, con esta forma:
{"variante": "MX|AR|CO|NEUTRO", "confianza": número entre 0 y 1, "evidencias": ["palabras o frases del fragmento que justifican la decisión"]}
Si la variante es NEUTRO, "evidencias" puede ser una lista vacía."""

_EJEMPLOS = """

Ejemplos (inventados, solo para mostrar el formato):
Fragmento: "che vení un segundo\\ntenés que ver esto\\nno te puedo creer boludo"
Respuesta: {"variante": "AR", "confianza": 0.95, "evidencias": ["che", "vení", "tenés", "boludo"]}
Fragmento: "órale güey ahorita te alcanzo\\nno manches qué padre\\nvamos a la chamba"
Respuesta: {"variante": "MX", "confianza": 0.95, "evidencias": ["órale", "güey", "ahorita", "no manches", "chamba"]}
Fragmento: "parce qué más hágale pues\\nesa vaina está muy bacano\\nqué pena con usted"
Respuesta: {"variante": "CO", "confianza": 0.9, "evidencias": ["parce", "vaina", "bacano", "qué pena"]}
Fragmento: "tú sabes que no puedo ir\\nestá bien dime qué pasó\\nvamos a llegar tarde"
Respuesta: {"variante": "NEUTRO", "confianza": 0.8, "evidencias": []}"""

PROMPTS = {
    "v1": _BASE,              # zero-shot
    "v2": _BASE + _EJEMPLOS,  # few-shot (4 ejemplos inventados)
}

ESQUEMA = {
    "type": "object",
    "properties": {
        "variante": {"enum": ["MX", "AR", "CO", "NEUTRO"]},
        "confianza": {"type": "number"},
        "evidencias": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["variante", "confianza", "evidencias"],
}
