import json

import pytest

from ventanas import crear_ventanas, procesar

SUBS = [f"linea {i} con tres" for i in range(25)]  # 4 tokens por subtítulo


def test_ventanas_sin_solape_cubren_todo_sin_repetir():
    vs = crear_ventanas(SUBS, tam=10)
    assert [(v["desde"], v["hasta"]) for v in vs] == [(0, 10), (10, 20), (20, 25)]


def test_resto_chico_se_une_a_la_ventana_anterior():
    vs = crear_ventanas(SUBS[:22], tam=10)          # resto de 2 < 5
    assert [(v["desde"], v["hasta"]) for v in vs] == [(0, 10), (10, 22)]


def test_solape():
    vs = crear_ventanas(SUBS[:20], tam=10, solape=5)
    assert [(v["desde"], v["hasta"]) for v in vs][:3] == [(0, 10), (5, 15), (10, 20)]


def test_texto_y_tokens():
    v = crear_ventanas(SUBS, tam=10)[0]
    assert v["texto"].count("\n") == 9
    assert v["n_tokens"] == 40


def test_lista_vacia_y_lista_corta():
    assert crear_ventanas([], tam=10) == []
    assert len(crear_ventanas(["hola"], tam=10)) == 1


def test_parametros_invalidos():
    with pytest.raises(ValueError):
        crear_ventanas(SUBS, tam=0)
    with pytest.raises(ValueError):
        crear_ventanas(SUBS, tam=5, solape=5)


def test_procesar_genera_archivos(tmp_path):
    entrada, salida, datos = tmp_path / "json", tmp_path / "out", tmp_path / "data"
    entrada.mkdir()
    (entrada / "peli.json").write_text(json.dumps(SUBS), encoding="utf-8")
    todas = procesar(entrada, salida, tam=10, dir_data=datos)
    assert todas[0]["id"] == "peli_0000" and todas[0]["pelicula"] == "peli"
    assert (salida / "ventanas.json").exists()
    assert (salida / "ventanas_resumen.csv").exists()
    # subtitulos.json (entrada de main.py) es idéntico a ventanas.json
    assert (datos / "subtitulos.json").read_text(encoding="utf-8") == \
        (salida / "ventanas.json").read_text(encoding="utf-8")
