"""Paso 4 - Clasificación de ventanas con un LLM.

Lee data/subtitulos.json (salida del Paso 2), le pide al LLM una variante por ventana
(MX / AR / CO / NEUTRO) y guarda:
  output/resultados_llm_<prompt>_<modelo>.jsonl   (progreso; permite reanudar)
  output/resultados_llm_<prompt>_<modelo>.json    (resultado final ordenado)
  output/prompts_usados.json                      (registro de cada corrida)

La clave y el endpoint se leen de variables de entorno / archivo .env (NUNCA del código).

Uso:
    python src/clasificador_llm.py --prompt v1 --limite 20     # prueba piloto
    python src/clasificador_llm.py --prompt v1                 # todas las ventanas
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from prompts import ESQUEMA, PROMPTS  # noqa: E402

RAIZ = Path(__file__).resolve().parents[1]
ENTRADA = RAIZ / "data" / "subtitulos.json"
DIR_OUT = RAIZ / "output"
VARIANTES = ("MX", "AR", "CO", "NEUTRO")
ALIAS = {"NEUTRAL": "NEUTRO", "OTRO": "NEUTRO", "NINGUNO": "NEUTRO",
         "MEXICO": "MX", "MÉXICO": "MX", "ARGENTINA": "AR", "COLOMBIA": "CO"}


# ---------- conexión ----------
def crear_cliente():
    """Crea el cliente leyendo LLM_API_KEY, LLM_BASE_URL y LLM_MODEL del entorno o de .env."""
    try:
        from dotenv import load_dotenv
        load_dotenv(RAIZ / ".env")
    except ImportError:
        pass
    faltan = [v for v in ("LLM_API_KEY", "LLM_BASE_URL", "LLM_MODEL") if not os.environ.get(v)]
    if faltan:
        raise SystemExit("Faltan variables: " + ", ".join(faltan) +
                         ". Copiá .env.example a .env y completalo.")
    from openai import OpenAI
    return OpenAI(base_url=os.environ["LLM_BASE_URL"], api_key=os.environ["LLM_API_KEY"]), \
        os.environ["LLM_MODEL"]


# ---------- respuesta del modelo ----------
def extraer_json(texto: str) -> dict:
    """Saca el JSON de la respuesta aunque venga con ```json ... ``` o texto alrededor."""
    t = re.sub(r"^```(?:json)?\s*|\s*```$", "", texto.strip(), flags=re.I)
    try:
        return json.loads(t)
    except json.JSONDecodeError:
        m = re.search(r"\{.*\}", t, re.S)
        if not m:
            raise ValueError("la respuesta no contiene JSON")
        return json.loads(m.group(0))


def validar(d: dict) -> dict:
    v = str(d.get("variante", "")).strip().upper()
    v = ALIAS.get(v, v)
    if v not in VARIANTES:
        raise ValueError(f"variante inválida: {v!r}")
    try:
        conf = min(1.0, max(0.0, float(d.get("confianza", 0.0))))
    except (TypeError, ValueError):
        conf = 0.0
    ev = d.get("evidencias") or []
    ev = [str(x) for x in ev][:8] if isinstance(ev, list) else []
    return {"variante": v, "confianza": conf, "evidencias": ev}


def clasificar_ventana(cliente, modelo: str, prompt: str, texto: str,
                       modo_json: str = "ninguno", reintentos: int = 3, espera: float = 2.0) -> dict:
    kw = {}
    if modo_json == "json_object":
        kw["response_format"] = {"type": "json_object"}
    elif modo_json == "json_schema":
        kw["response_format"] = {"type": "json_schema",
                                 "json_schema": {"name": "clasificacion", "schema": ESQUEMA}}
    elif modo_json == "vllm":
        kw["extra_body"] = {"guided_json": ESQUEMA}
    ultimo = None
    for i in range(reintentos):
        try:
            r = cliente.chat.completions.create(
                model=modelo, temperature=0, max_tokens=300,
                messages=[{"role": "system", "content": prompt},
                          {"role": "user", "content": texto}], **kw)
            return validar(extraer_json(r.choices[0].message.content))
        except Exception as e:  # noqa: BLE001
            ultimo = e
            time.sleep(espera * (2 ** i))
    # Solo se guarda el tipo de error (los mensajes de la API podrían incluir datos sensibles)
    if isinstance(ultimo, ValueError):
        raise RuntimeError(f"ValueError: {str(ultimo)[:120]}")
    raise RuntimeError(type(ultimo).__name__)


# ---------- ejecución con reanudación ----------
def cargar_registros(ruta: Path) -> dict:
    """Último registro por id (si el id se reintentó, gana el más reciente)."""
    reg = {}
    if ruta.exists():
        for linea in ruta.read_text(encoding="utf-8").splitlines():
            if linea.strip():
                r = json.loads(linea)
                reg[r["id"]] = r
    return reg


def elegir_pendientes(ventanas, hechos: set, limite: int | None):
    pend = [v for v in ventanas if v["id"] not in hechos]
    if limite and limite < len(pend):          # muestra repartida en todo el conjunto
        paso = len(pend) / limite
        pend = [pend[int(i * paso)] for i in range(limite)]
    return pend


def ejecutar(ventanas, clasificar, ruta_jsonl: Path, meta: dict,
             workers: int = 4, limite: int | None = None) -> dict:
    ruta_jsonl.parent.mkdir(parents=True, exist_ok=True)
    reg = cargar_registros(ruta_jsonl)
    hechos = {i for i, r in reg.items() if "error" not in r}
    pend = elegir_pendientes(ventanas, hechos, limite)
    print(f"{len(hechos)} ya hechas, {len(pend)} por procesar")
    errores = 0
    with ruta_jsonl.open("a", encoding="utf-8") as f, ThreadPoolExecutor(workers) as ex:
        futs = {ex.submit(clasificar, v["texto"]): v["id"] for v in pend}
        for n, fut in enumerate(as_completed(futs), 1):
            try:
                r = {"id": futs[fut], **fut.result(), **meta}
            except Exception as e:  # noqa: BLE001
                r = {"id": futs[fut], "error": str(e), **meta}
                errores += 1
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
            f.flush()
            if n % 10 == 0 or n == len(pend):
                print(f"  {n}/{len(pend)}")
    return {"procesadas": len(pend), "errores": errores}


def consolidar(ventanas, ruta_jsonl: Path, ruta_json: Path) -> int:
    reg = cargar_registros(ruta_jsonl)
    final = [reg[v["id"]] for v in ventanas if v["id"] in reg]
    ruta_json.write_text(json.dumps(final, ensure_ascii=False, indent=2), encoding="utf-8")
    return len(final)


def registrar_corrida(ruta: Path, entrada: dict) -> None:
    """Agrega la corrida (con el texto del prompt) a output/prompts_usados.json."""
    lista = json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else []
    lista.append(entrada)
    ruta.write_text(json.dumps(lista, ensure_ascii=False, indent=2), encoding="utf-8")


def rutas_resultados(prompt_id: str, modelo: str) -> tuple[Path, Path]:
    slug = re.sub(r"[^\w.-]+", "_", modelo)
    nombre = f"resultados_llm_{prompt_id}_{slug}"
    return DIR_OUT / f"{nombre}.jsonl", DIR_OUT / f"{nombre}.json"


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--prompt", default="v1", choices=sorted(PROMPTS))
    ap.add_argument("--limite", type=int, help="procesar solo N ventanas (prueba piloto)")
    ap.add_argument("--workers", type=int, default=4, help="peticiones en paralelo")
    ap.add_argument("--modo-json", default="ninguno",
                    choices=["ninguno", "json_object", "json_schema", "vllm"],
                    help="cómo pedirle JSON al servidor (depende del proveedor)")
    ap.add_argument("--entrada", type=Path, default=ENTRADA)
    args = ap.parse_args()

    ventanas = json.loads(args.entrada.read_text(encoding="utf-8"))
    cliente, modelo = crear_cliente()
    prompt = PROMPTS[args.prompt]
    ruta_jsonl, ruta_json = rutas_resultados(args.prompt, modelo)
    meta = {"modelo": modelo, "prompt_id": args.prompt}

    resumen = ejecutar(
        ventanas,
        lambda texto: clasificar_ventana(cliente, modelo, prompt, texto, args.modo_json),
        ruta_jsonl, meta, args.workers, args.limite)
    total = consolidar(ventanas, ruta_jsonl, ruta_json)
    registrar_corrida(DIR_OUT / "prompts_usados.json", {
        "fecha": datetime.now().isoformat(timespec="seconds"), "prompt_id": args.prompt,
        "modelo": modelo, "temperatura": 0, "modo_json": args.modo_json,
        "ventanas_en_esta_corrida": resumen["procesadas"], "errores": resumen["errores"],
        "texto_prompt": prompt})
    print(f"\nListo: {total} ventanas en {ruta_json} "
          f"({resumen['errores']} errores en esta corrida; volvé a ejecutar para reintentarlos)")


if __name__ == "__main__":
    main()
