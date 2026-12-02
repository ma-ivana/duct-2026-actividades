import re

def obtener_marcadores(diccionario):
    resultado = []
    for pais, contenido in diccionario.get("paises", {}).items():
        for marcador in contenido.get("marcadores", []):
            item = marcador.copy()
            item["pais"] = pais
            resultado.append(item)
    return resultado

def obtener_patrones(marcador):
    patrones = marcador.get("patrones")
    if patrones is None:
        patron = marcador.get("patron")
        patrones = [patron] if patron else []
    if isinstance(patrones, str):
        patrones = [patrones]
    return patrones

def detectar_marcadores(texto, diccionario):
    encontrados = []
    vistos = set()
    for marcador in obtener_marcadores(diccionario):
        pais = marcador["pais"]
        nombre = marcador.get("marcador", "sin_nombre")
        categoria = marcador.get("categoria", "sin_categoria")
        peso = marcador.get("peso", 1)
        if not isinstance(peso, (int, float)) or peso <= 0:
            continue
        for patron in obtener_patrones(marcador):
            try:
                coincidencias = re.finditer(patron, texto, re.IGNORECASE)
            except re.error:
                continue
            for match in coincidencias:
                clave = (pais, nombre, match.start(), match.end())
                if clave in vistos:
                    continue
                vistos.add(clave)
                encontrados.append({
                    "pais": pais,
                    "marcador": nombre,
                    "categoria": categoria,
                    "fenomeno": marcador.get("fenomeno", ""),
                    "coincidencia": match.group(),
                    "inicio": match.start(),
                    "fin": match.end(),
                    "peso": peso,
                    "ambiguedad": marcador.get("ambiguedad", "no_especificada"),
                    "observaciones": marcador.get("observaciones", "")
                })
    return encontrados

def resumir_por_categoria(encontrados):
    resumen = {}
    for item in encontrados:
        categoria = item["categoria"]
        resumen[categoria] = resumen.get(categoria, 0) + 1
    return resumen
