from agregar_pais_real import completar, pais_del_nombre


def test_deduce_pais_del_nombre():
    assert pais_del_nombre("The Eternaut S01E01_Argentina") == "AR"
    assert pais_del_nombre("Uno Más_Colombia") == "CO"
    assert pais_del_nombre("Cazados por la Ley_mexicano") == "MX"
    assert pais_del_nombre("Otra peli") is None


def test_completa_sin_pisar_y_avisa_los_que_no_deduce():
    filas = [{"pelicula": "x_Argentina", "pais_real": ""},
             {"pelicula": "y_Colombia", "pais_real": "MX"},
             {"pelicula": "z", "pais_real": ""}]
    sal, sin = completar(filas)
    assert [f["pais_real"] for f in sal] == ["AR", "MX", ""] and sin == ["z"]


def test_mapa_y_forzar():
    filas = [{"pelicula": "z", "pais_real": ""}, {"pelicula": "y_Colombia", "pais_real": "MX"}]
    sal, sin = completar(filas, {"z": "CO"}, forzar=True)
    assert [f["pais_real"] for f in sal] == ["CO", "CO"] and sin == []