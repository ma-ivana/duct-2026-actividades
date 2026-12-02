import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"

def cargar_json(ruta):
    with open(ruta, "r", encoding="utf-8") as archivo:
        return json.load(archivo)

def cargar_subtitulos():
    ruta = DATA_DIR / "subtitulos.json"
    datos = cargar_json(ruta)
    if isinstance(datos, dict):
        datos = datos.get("subtitulos", [])
    if not isinstance(datos, list):
        raise ValueError("El JSON debe contener una lista de subtítulos.")
    return datos

def cargar_diccionario():
    return cargar_json(DATA_DIR / "diccionario_dialectal.json")

def normalizar_texto(texto):
    texto = str(texto).lower().replace("\u00a0", " ")
    texto = re.sub(r"[ \t]+", " ", texto)
    return texto.strip()

def validar_subtitulos(datos):
    requeridos = ["id", "pelicula", "desde", "hasta",
                  "n_subtitulos", "n_tokens", "texto"]
    validos = []
    for entrada in datos:
        if not isinstance(entrada, dict):
            continue
        if not all(campo in entrada for campo in requeridos):
            continue
        if not isinstance(entrada["texto"], str):
            continue
        copia = entrada.copy()
        copia["texto_normalizado"] = normalizar_texto(copia["texto"])
        validos.append(copia)
    return validos
