import json
from types import SimpleNamespace

import pytest

from clasificador_llm import (clasificar_ventana, consolidar, ejecutar, elegir_pendientes,
                              extraer_json, rutas_resultados, validar)


def falso_cliente(respuestas):
    """Cliente simulado: devuelve o lanza cada elemento de `respuestas`, en orden (sin red)."""
    cola = list(respuestas)

    def create(**kw):
        r = cola.pop(0) if len(cola) > 1 else cola[0]
        if isinstance(r, Exception):
            raise r
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=r))])
    return SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create)))


OK_AR = '{"variante": "AR", "confianza": 0.9, "evidencias": ["che"]}'


def test_extraer_json_con_markdown_y_texto():
    assert extraer_json('```json\n' + OK_AR + '\n```')["variante"] == "AR"
    assert extraer_json('Claro: ' + OK_AR + ' listo')["variante"] == "AR"


def test_validar_alias_y_limites():
    r = validar({"variante": "méxico", "confianza": 7, "evidencias": ["güey"]})
    assert r == {"variante": "MX", "confianza": 1.0, "evidencias": ["güey"]}
    assert validar({"variante": "neutral"})["variante"] == "NEUTRO"
    with pytest.raises(ValueError):
        validar({"variante": "España"})


def test_clasificar_ventana_ok():
    c = falso_cliente([OK_AR])
    assert clasificar_ventana(c, "m", "p", "che vení", espera=0)["variante"] == "AR"


def test_reintenta_tras_un_fallo():
    c = falso_cliente([ConnectionError("x"), OK_AR])
    assert clasificar_ventana(c, "m", "p", "t", espera=0)["variante"] == "AR"


def test_error_no_guarda_mensaje_con_datos_sensibles():
    c = falso_cliente([RuntimeError("clave SECRETO123 inválida")])
    with pytest.raises(RuntimeError) as e:
        clasificar_ventana(c, "m", "p", "t", reintentos=2, espera=0)
    assert "SECRETO123" not in str(e.value)


def test_ejecutar_reanuda_y_reintenta_errores(tmp_path):
    ventanas = [{"id": f"p_{i}", "texto": f"t{i}"} for i in range(4)]
    jsonl = tmp_path / "r.jsonl"
    previos = [{"id": "p_0", "variante": "AR", "confianza": 1, "evidencias": []},
               {"id": "p_1", "error": "ConnectionError"}]
    jsonl.write_text("\n".join(json.dumps(r) for r in previos) + "\n", encoding="utf-8")
    llamadas = []

    def clasificar(texto):
        llamadas.append(texto)
        return {"variante": "NEUTRO", "confianza": 0.5, "evidencias": []}

    res = ejecutar(ventanas, clasificar, jsonl, {"modelo": "m", "prompt_id": "v1"}, workers=1)
    assert sorted(llamadas) == ["t1", "t2", "t3"]      # p_0 no se repite; p_1 (error) se reintenta
    assert res["errores"] == 0
    assert consolidar(ventanas, jsonl, tmp_path / "r.json") == 4
    final = json.loads((tmp_path / "r.json").read_text(encoding="utf-8"))
    assert [r["id"] for r in final] == ["p_0", "p_1", "p_2", "p_3"]
    assert "error" not in final[1]


def test_limite_reparte_la_muestra():
    ventanas = [{"id": str(i), "texto": ""} for i in range(100)]
    ids = [v["id"] for v in elegir_pendientes(ventanas, set(), 4)]
    assert ids == ["0", "25", "50", "75"]


def test_rutas_resultados_conservan_puntos_del_modelo():
    jsonl, resultado = rutas_resultados("v1", "gemini-3.5-flash-lite")
    assert jsonl.name == "resultados_llm_v1_gemini-3.5-flash-lite.jsonl"
    assert resultado.name == "resultados_llm_v1_gemini-3.5-flash-lite.json"
