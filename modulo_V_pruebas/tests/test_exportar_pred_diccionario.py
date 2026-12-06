from exportar_pred_diccionario import a_variante, convertir, es_verdadero


def test_a_variante_con_distintos_formatos():
    assert a_variante("Argentina") == "AR" and a_variante("AR") == "AR"
    assert a_variante("México") == "MX" and a_variante("mexico") == "MX"
    assert a_variante(" Colombia ") == "CO"
    assert a_variante("Neutro") == "NEUTRO" and a_variante("") == "NEUTRO"


def test_es_verdadero():
    assert es_verdadero("True") and es_verdadero("Sí") and not es_verdadero("False") and not es_verdadero("")


def test_empate_se_cuenta_como_neutro_por_defecto():
    filas = [{"id": "a_0", "clasificacion": "México", "empate": "True"},
             {"id": "a_1", "clasificacion": "Argentina", "empate": "False"}]
    sal, _ = convertir(filas)
    assert [s["variante"] for s in sal] == ["NEUTRO", "AR"]
    sal2, _ = convertir(filas, empate="clasificacion")
    assert [s["variante"] for s in sal2] == ["MX", "AR"]


def test_formato_de_salida():
    sal, mapeo = convertir([{"id": "x_0", "clasificacion": "Colombia", "empate": ""}])
    assert sal == [{"id": "x_0", "variante": "CO"}] and mapeo[("Colombia", "CO")] == 1
