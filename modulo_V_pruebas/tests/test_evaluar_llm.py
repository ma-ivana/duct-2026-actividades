from evaluar_llm import bootstrap_macro_f1, leer_gold, metricas

GOLD = ["AR", "AR", "MX", "NEUTRO"]
PRED = ["AR", "MX", "MX", "NEUTRO"]


def cerca(a, b):
    return abs(a - b) < 1e-9


def test_metricas_calculadas_a_mano():
    m = metricas(GOLD, PRED)
    por = {c["clase"]: c for c in m["clases"]}
    assert cerca(por["MX"]["precision"], 0.5) and cerca(por["MX"]["recall"], 1.0)
    assert cerca(por["AR"]["precision"], 1.0) and cerca(por["AR"]["recall"], 0.5)
    assert cerca(por["AR"]["f1"], 2 / 3)
    assert por["CO"]["soporte"] == 0
    assert cerca(m["macro_f1"], 7 / 9)          # CO no cuenta: no tiene soporte
    assert cerca(m["accuracy"], 0.75)
    assert cerca(m["kappa"], 0.4375 / 0.6875)
    assert m["M"][1] == [1, 1, 0, 0]            # fila AR: 1 acierto, 1 confundido con MX


def test_bootstrap_dentro_de_rango():
    lo, hi = bootstrap_macro_f1(GOLD * 10, PRED * 10, b=200)
    assert 0 <= lo <= hi <= 1


def test_leer_gold_ignora_filas_sin_etiqueta(tmp_path):
    ruta = tmp_path / "g.csv"
    ruta.write_text("id,texto,etiqueta\na,hola,AR\nb,chau,\nc,x, mx \n", encoding="utf-8")
    assert [g["etiqueta"] for g in leer_gold(ruta)] == ["AR", "MX"]
