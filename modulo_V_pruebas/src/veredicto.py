"""Paso 6 - Veredicto por película.

Toma la clasificación por ventana del LLM (output/resultados_llm_*.json) y, para cada
película, calcula cuántas ventanas son MX / AR / CO / NEUTRO y decide qué variante
del español predomina. Sirve igual en modulo_V (películas de origen desconocido) y en
modulo_V_pruebas (origen conocido, donde además compara el veredicto con lo esperado).

Regla del veredicto (solo se cuentan las ventanas con marcas, es decir, no NEUTRO):
  1. Si hay menos de --min-marcadas ventanas con marcas        -> INDETERMINADO
  2. Si la variante líder tiene >= --umbral del total de marcadas
     y le saca >= --margen a la segunda                        -> esa variante
  3. En cualquier otro caso                                    -> INDETERMINADO
Los valores por defecto son un punto de partida: calibralos en modulo_V_pruebas y
después usalos SIN cambios en modulo_V.

Uso:
    python src/veredicto.py                                  # usa el resultado LLM más reciente
    python src/veredicto.py --entrada output/resultados_llm_v1_x.json --esperado-del-nombre
    python src/veredicto.py --esperado "The Eternaut S01E01_Argentina=AR"
"""
from __future__ import annotations

import argparse
import csv
import json
import unicodedata
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
DIR_OUT = RAIZ / "output"
VARIANTES = ["MX", "AR", "CO"]
K = VARIANTES + ["NEUTRO"]
COLORES = {"MX": "#14b8a6", "AR": "#38bdf8", "CO": "#f4b740", "NEUTRO": "#9db8b5"}
INDET = "INDETERMINADO"


def pelicula_de_id(id_: str) -> str:
    """'The Eternaut_Argentina_0007' -> 'The Eternaut_Argentina'."""
    return id_.rsplit("_", 1)[0]


def _sin_tildes(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", s.lower()) if unicodedata.category(c) != "Mn")


def esperado_del_nombre(nombre: str) -> str | None:
    n = _sin_tildes(nombre)
    for clave, pais in (("argentin", "AR"), ("colombi", "CO"), ("mexic", "MX")):
        if clave in n:
            return pais
    return None


def decidir(conteo: dict, umbral: float, margen: float, min_marcadas: int) -> tuple[str, float, str]:
    """Devuelve (veredicto, proporción de la líder, motivo)."""
    marcadas = sum(conteo[v] for v in VARIANTES)
    if marcadas < min_marcadas:
        return INDET, 0.0, f"solo {marcadas} ventanas con marcas (mínimo {min_marcadas})"
    orden = sorted(VARIANTES, key=lambda v: conteo[v], reverse=True)
    p1, p2 = conteo[orden[0]] / marcadas, conteo[orden[1]] / marcadas
    if p1 >= umbral and p1 - p2 >= margen:
        return orden[0], p1, "ok"
    return INDET, p1, f"líder {orden[0]} con {p1:.0%}, segunda {p2:.0%}: no cumple umbral/margen"


def resumir(resultados: list[dict], umbral=0.5, margen=0.15, min_marcadas=5, conf_min=0.0,
            esperados: dict | None = None, esperado_del_nombre_activo: bool = False) -> list[dict]:
    esperados = esperados or {}
    por_peli: dict[str, dict] = {}
    for r in resultados:
        peli = pelicula_de_id(r["id"])
        c = por_peli.setdefault(peli, {**{k: 0 for k in K}, "errores": 0, "bajo_conf": 0})
        v = r.get("variante")
        if "error" in r or v not in K:
            c["errores"] += 1
            continue
        if v != "NEUTRO" and (r.get("confianza") or 0) < conf_min:
            v = "NEUTRO"
            c["bajo_conf"] += 1
        c[v] += 1
    filas = []
    for peli in sorted(por_peli):
        c = por_peli[peli]
        total = sum(c[k] for k in K)
        ver, prop, motivo = decidir(c, umbral, margen, min_marcadas)
        esp = esperados.get(peli) or (esperado_del_nombre(peli) if esperado_del_nombre_activo else None)
        fila = {"pelicula": peli, "ventanas": total, **{k: c[k] for k in K},
                **{f"pct_{k}": round(100 * c[k] / total, 1) if total else 0.0 for k in K},
                "pct_con_marcas": round(100 * sum(c[v] for v in VARIANTES) / total, 1) if total else 0.0,
                "errores": c["errores"], "bajadas_a_neutro_por_confianza": c["bajo_conf"],
                "veredicto": ver, "proporcion_lider": round(prop, 3), "motivo": motivo,
                "esperado": esp or "", "acierta": ("" if not esp else ("si" if ver == esp else "no"))}
        filas.append(fila)
    return filas


def grafico(filas: list[dict], ruta: Path) -> bool:
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("matplotlib no está instalado: se omite el gráfico (pip install matplotlib)")
        return False
    fig, ax = plt.subplots(figsize=(9, 1.2 + 0.8 * len(filas)))
    for i, f in enumerate(filas):
        izq = 0
        for k in K:
            ancho = f[f"pct_{k}"]
            ax.barh(i, ancho, left=izq, color=COLORES[k], label=k if i == 0 else None)
            if ancho >= 6:
                ax.text(izq + ancho / 2, i, f"{ancho:.0f}%", ha="center", va="center", fontsize=8)
            izq += ancho
    ax.set_yticks(range(len(filas)))
    ax.set_yticklabels([f"{f['pelicula'][:30]}\n→ {f['veredicto']}" for f in filas], fontsize=8)
    ax.invert_yaxis()
    ax.set_xlim(0, 100)
    ax.set_xlabel("% de ventanas")
    ax.set_title("Variedad de español detectada por película")
    ax.legend(ncol=4, loc="upper center", bbox_to_anchor=(0.5, -0.25), frameon=False)
    fig.tight_layout()
    fig.savefig(ruta, dpi=150)
    plt.close(fig)
    return True


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--entrada", type=Path, help="JSON del LLM (por defecto, el más reciente en output/)")
    ap.add_argument("--umbral", type=float, default=0.5)
    ap.add_argument("--margen", type=float, default=0.15)
    ap.add_argument("--min-marcadas", type=int, default=5)
    ap.add_argument("--conf-min", type=float, default=0.0,
                    help="ventanas con confianza menor cuentan como NEUTRO")
    ap.add_argument("--esperado", action="append", default=[], metavar="PELICULA=PAIS")
    ap.add_argument("--esperado-del-nombre", action="store_true",
                    help="deduce el país esperado del nombre del archivo (solo modulo_V_pruebas)")
    ap.add_argument("--salida", type=Path, default=DIR_OUT)
    a = ap.parse_args()

    entrada = a.entrada
    if not entrada:
        candidatos = sorted(DIR_OUT.glob("resultados_llm_*.json"), key=lambda p: p.stat().st_mtime)
        if not candidatos:
            raise SystemExit("No encontré output/resultados_llm_*.json. Corré primero clasificador_llm.py")
        entrada = candidatos[-1]
    print(f"Entrada: {entrada}")
    resultados = json.loads(entrada.read_text(encoding="utf-8"))
    esperados = dict(e.split("=", 1) for e in a.esperado)
    filas = resumir(resultados, a.umbral, a.margen, a.min_marcadas, a.conf_min,
                    esperados, a.esperado_del_nombre)

    a.salida.mkdir(parents=True, exist_ok=True)
    with (a.salida / "veredicto_por_pelicula.csv").open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=filas[0].keys())
        w.writeheader()
        w.writerows(filas)
    (a.salida / "veredicto.json").write_text(json.dumps(
        {"parametros": {"umbral": a.umbral, "margen": a.margen, "min_marcadas": a.min_marcadas,
                        "conf_min": a.conf_min, "entrada": entrada.name}, "peliculas": filas},
        ensure_ascii=False, indent=2), encoding="utf-8")
    hay_grafico = grafico(filas, a.salida / "veredicto_por_pelicula.png")

    for f in filas:
        marca = {"si": " ✔", "no": " ✘"}.get(f["acierta"], "")
        print(f"{f['pelicula'][:40]:40} -> {f['veredicto']:13} (marcadas {f['pct_con_marcas']}%; "
              f"MX {f['pct_MX']}% AR {f['pct_AR']}% CO {f['pct_CO']}%; errores {f['errores']}){marca}")
        if f["veredicto"] == INDET:
            print(f"    motivo: {f['motivo']}")
    con_esp = [f for f in filas if f["esperado"]]
    if con_esp:
        ok = sum(f["acierta"] == "si" for f in con_esp)
        ind = sum(f["veredicto"] == INDET for f in con_esp)
        print(f"\nAciertos: {ok}/{len(con_esp)} películas ({ind} indeterminadas)")
    print(f"Archivos en {a.salida}" + ("" if hay_grafico else " (sin gráfico)"))


if __name__ == "__main__":
    main()
