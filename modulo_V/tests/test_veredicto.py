from veredicto import INDET, decidir, esperado_del_nombre, pelicula_de_id, resumir


def res(peli, variantes, conf=0.9):
    return [{"id": f"{peli}_{i:04d}", "variante": v, "confianza": conf} for i, v in enumerate(variantes)]


def test_pelicula_de_id():
    assert pelicula_de_id("The Eternaut S01E01_Argentina_0007") == "The Eternaut S01E01_Argentina"


def test_esperado_del_nombre():
    assert esperado_del_nombre("The Eternaut S01E01_Argentina") == "AR"
    assert esperado_del_nombre("Uno Más_Colombia") == "CO"
    assert esperado_del_nombre("Cazados por la Ley_mexicano") == "MX"
    assert esperado_del_nombre("Peli_chilena") is None


def test_gana_la_variante_dominante():
    filas = resumir(res("a_Argentina", ["AR"] * 8 + ["MX"] + ["NEUTRO"] * 5), esperado_del_nombre_activo=True)
    f = filas[0]
    assert f["veredicto"] == "AR" and f["acierta"] == "si" and f["ventanas"] == 14
    assert f["pct_con_marcas"] == 64.3


def test_indeterminado_si_hay_empate_o_poca_diferencia():
    f = resumir(res("b", ["AR"] * 5 + ["MX"] * 5))[0]
    assert f["veredicto"] == INDET and "umbral/margen" in f["motivo"]


def test_indeterminado_si_hay_pocas_marcas():
    f = resumir(res("c", ["AR"] * 3 + ["NEUTRO"] * 50), min_marcadas=5)[0]
    assert f["veredicto"] == INDET and "mínimo 5" in f["motivo"]


def test_neutro_no_cuenta_para_el_porcentaje_del_lider():
    # 6 AR y 1 MX con muchas neutras: igual gana AR (86 % de las marcadas)
    assert resumir(res("d", ["AR"] * 6 + ["MX"] + ["NEUTRO"] * 100))[0]["veredicto"] == "AR"


def test_conf_min_baja_ventanas_dudosas_a_neutro():
    r = res("e", ["AR"] * 6, conf=0.4) + res("f", ["AR"] * 6, conf=0.9)
    filas = {f["pelicula"]: f for f in resumir(r, conf_min=0.6)}
    assert filas["e"]["veredicto"] == INDET and filas["e"]["bajadas_a_neutro_por_confianza"] == 6
    assert filas["f"]["veredicto"] == "AR"


def test_errores_se_excluyen_de_los_porcentajes():
    r = res("g", ["CO"] * 6) + [{"id": "g_0099", "error": "ConnectionError"}]
    f = resumir(r)[0]
    assert f["ventanas"] == 6 and f["errores"] == 1 and f["veredicto"] == "CO"


def test_esperado_explicito_y_error_de_acierto():
    f = resumir(res("h", ["MX"] * 6), esperados={"h": "AR"})[0]
    assert f["esperado"] == "AR" and f["acierta"] == "no"


def test_decidir_directo():
    assert decidir({"MX": 0, "AR": 0, "CO": 0, "NEUTRO": 9}, 0.5, 0.15, 5)[0] == INDET
