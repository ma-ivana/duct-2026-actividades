import json

from preprocesar import limpiar_linea, main, texto_a_subtitulos

SRT = """1
00:00:01,000 --> 00:00:03,000
<i>¡Hola, Marty!</i>

2
00:00:03,500 --> 00:00:05,000
DOC: ¿Dónde estás?
Tenés que venir.

3
00:00:06,000 --> 00:00:07,000
[música]

4
00:00:08,000 --> 00:00:09,000
Son las 1:15 a.m.
"""


def test_limpiar_quita_puntuacion_y_pasa_a_minusculas():
    assert limpiar_linea("¡Hola, Marty!") == "hola marty"


def test_conserva_tildes_y_enie():
    assert limpiar_linea("Mañana tenés que venir") == "mañana tenés que venir"


def test_quita_etiquetas_y_acotaciones():
    assert limpiar_linea("<i>Hola</i> (risas) {\\an8}che") == "hola che"


def test_quita_etiqueta_de_hablante():
    assert limpiar_linea("DOC: Hola Marty") == "hola marty"


def test_srt_une_lineas_y_descarta_vacios():
    assert texto_a_subtitulos(SRT) == [
        "hola marty",
        "dónde estás tenés que venir",
        "son las 1 15 a m",
    ]


def test_texto_plano_una_linea_por_subtitulo():
    assert texto_a_subtitulos("Hola.\n\n¿Qué onda?\n") == ["hola", "qué onda"]


def test_main_genera_json_y_resumen(tmp_path):
    datos, salida = tmp_path / "data", tmp_path / "out"
    datos.mkdir()
    (datos / "peli.txt").write_text(SRT, encoding="utf-8")
    filas = main(datos, salida)
    assert filas[0]["lineas"] == 3
    assert json.loads((salida / "peli.json").read_text(encoding="utf-8"))[0] == "hola marty"
    assert (salida / "resumen_preprocesamiento.csv").exists()


def test_lee_latin1(tmp_path):
    datos, salida = tmp_path / "d", tmp_path / "o"
    datos.mkdir()
    (datos / "a.txt").write_bytes("Mañana vení".encode("latin-1"))
    main(datos, salida)
    assert json.loads((salida / "a.json").read_text(encoding="utf-8")) == ["mañana vení"]


NOTEGPT = """00:00:03 - 00:00:05
[música]

00:00:30 - 00:00:32
Ah.

00:01:41 - 00:01:43
Ya vieron
qué pasó
"""


def test_formato_notegpt_sin_indice_ni_milisegundos():
    assert texto_a_subtitulos(NOTEGPT) == ["ah", "ya vieron qué pasó"]
