# Detección de variedades del español (MX · AR · CO) en subtítulos con LLM

Trabajo integrador – Diplomatura Universitaria en IA Generativa, PLN, Análisis de Datos y Python 2026.

El proyecto responde: **¿qué variedad del español (México, Argentina o Colombia) predomina en los subtítulos de una película, y qué tan confiable es esa respuesta?** Para eso combina limpieza de datos con Python, un diccionario de marcadores dialectales, un LLM y métricas (precisión, recall, F1) que miden si cada método funciona.

El repositorio tiene dos carpetas de trabajo:

| Carpeta | Para qué sirve |
|---|---|
| `modulo_V_pruebas/` | Películas de **país conocido** (AR, CO, MX). Funciona como banco de pruebas: acá se calibra y se **valida** el proceso. |
| `modulo_V/` | Películas de **país desconocido**. Se usa el proceso ya validado para obtener un veredicto. No hay gold standard. |

---

## 1. Cómo funciona

```
subtítulos (.txt/.srt)
   │  Paso 1  preprocesar.py        limpieza: minúsculas, sin puntuación, un string por subtítulo
   ▼
output/json/<película>.json
   │  Paso 2  ventanas.py           agrupa 10 subtítulos consecutivos en una "ventana"
   ▼
output/ventanas.json  ==  data/subtitulos.json
   ├──────────────────────────────┬────────────────────────────────┐
   │  Paso 3  main.py             │  Paso 4  clasificador_llm.py   │
   │  diccionario + regex +       │  el LLM recibe el texto de     │
   │  morfología (spaCy)          │  cada ventana y responde       │
   │                              │  {variante, confianza, evidencias}
   ▼                              ▼
resumen_dialectal.csv        resultados_llm_<prompt>_<modelo>.json
   │                              │
   │  exportar_pred_diccionario   │  Paso 5  veredicto.py
   ▼                              ▼
pred_diccionario.json        veredicto_por_pelicula.csv / .png
   └──────────────┬───────────────┘
                  │  Paso 6  evaluar_llm.py  (solo con gold standard)
                  ▼
        comparacion_sistemas.csv, metricas_*.csv, matriz_confusion_*.csv
```

**Ideas clave**

- **Ventana:** Un subtítulo tiene en mediana unas 6 palabras, muy poco para detectar un dialecto. Con 10 subtítulos (~60 palabras) hay contexto suficiente.
- **Clases:** `MX`, `AR`, `CO` y `NEUTRO`. Muchísimos fragmentos no tienen marcas de ningún país (doblaje neutro, diálogos genéricos); forzarlos a un país inflaría los errores.
- **Dos clasificadores comparables:** El diccionario (reglas, rápido, alta precisión pero deja pasar mucho: falsos negativos) y el LLM (reconoce giros que no están en la lista). Se miden con las mismas ventanas y el mismo gold.
- **Veredicto por película:** Se cuentan solo las ventanas **con marcas** (no NEUTRO). Gana una variante si supera un umbral y le saca un margen a la segunda; si no, `INDETERMINADO`.
- **Gold standard:** Muestra de ventanas **anotadas a mano** (con NEUTRO incluido). El país de la película no sirve como etiqueta por ventana, porque un diálogo neutro dentro de una serie argentina seguiría contando como "AR".

---

## 2. Estructura de `modulo_V_pruebas/`

```
modulo_V_pruebas/
├── data/
│   ├── *.txt                     subtítulos originales (SRT o formato "00:00:03 - 00:00:05")
│   ├── diccionario_dialectal.json
│   ├── subtitulos.json           ventanas (lo genera ventanas.py)
│   ├── muestra_para_anotar.csv   lo genera preparar_muestra.py
│   └── gold_anotado.csv          anotado manualmente
├── output/                       todos los resultados
├── src/                          código
├── tests/                        pruebas (pytest)
├── .env.example                  plantilla de configuración (sin datos reales)
├── requirements.txt
└── README.md
```

---

## 3. Descargar e instalar

```bash
git clone https://github.com/ma-ivana/duct-2026-actividades.git
cd duct-2026-actividades/modulo_V_pruebas
python -m venv .venv
```

Activar el entorno virtual:

- Windows (PowerShell): `.venv\Scripts\Activate.ps1`
- Mac / Linux: `source .venv/bin/activate`

```bash
pip install -r requirements.txt
pip install python-dotenv                      # lectura del archivo .env
python -m spacy download es_core_news_sm       # modelo de español para el análisis morfológico
```

### Configurar el LLM (no incluida en proyectos públicos)

1. Copiar la plantilla: `copy .env.example .env` (Windows) o `cp .env.example .env` (Mac/Linux).
2. Abrir `.env` y completar:
   ```
   LLM_API_KEY=clave_propia
   LLM_BASE_URL=la URL que indica el proveedor
   LLM_MODEL=el identificador exacto del modelo en el proveedor
   ```
3. Verificar que Git lo ignora: `git check-ignore -v .env` (debe mostrar la regla) y `git status` (`.env` no debe aparecer).

El `.gitignore` de la raíz del repositorio debe incluir:

```
.env
.env.*
!.env.example
```

---

## 4. Orden de ejecución

Ejecutar desde `modulo_V_pruebas/`. Cada paso usa lo generado por el anterior.

| # | Comando | Qué hace | Genera |
|---|---|---|---|
| 0 | `pytest` | Verifica que el código funciona | – |
| 1 | `python src/preprocesar.py` | Limpia cada `.txt` | `output/json/*.json`, `resumen_preprocesamiento.csv` |
| 2 | `python src/ventanas.py` | Arma las ventanas (`--tam 10 --solape 0` por defecto) | `output/ventanas.json`, `data/subtitulos.json`, `output/ventanas_resumen.csv` |
| 3 | `python src/main.py` | Clasifica con el diccionario | `output/resultados_dialectales.json`, `output/resumen_dialectal.csv`, `output/frecuencias_marcadores.csv`, `output/resumen_por_pelicula.csv` |
| 3a | `python src/agregar_pais_real.py` | Completa la columna `pais_real` de `resumen_dialectal.csv` deduciéndola del nombre de la película (`main.py` la borra en cada ejecución) | `output/resumen_dialectal.csv` actualizado |
| 3b | `python src/evaluar_modelo.py` | Evaluación original del diccionario contra `pais_real` (país de la película) | `output/metricas_evaluacion.csv`, `output/matriz_confusion.csv`|
| 4 | `python src/exportar_pred_diccionario.py` | Convierte el resultado del diccionario al formato común | `output/pred_diccionario.json` |
| 5a | `python src/clasificador_llm.py --prompt v1 --limite 20` | **Prueba piloto** con 20 ventanas (se debe revisar el resultado) | `output/resultados_llm_v1_<modelo>.json/.jsonl`, `prompts_usados.json` |
| 5b | `python src/clasificador_llm.py --prompt v1` | Todas las ventanas (volver a ejecutar reanuda el proceso si se interrumpe) | ídem |
| 6 | `python src/veredicto.py --esperado-del-nombre` | Veredicto del LLM por película y comparación con el país conocido | `output/veredicto_por_pelicula.csv/.png`, `output/veredicto.json` |
| 6b | `python src/veredicto.py --entrada output/pred_diccionario.json --esperado-del-nombre --salida output/veredicto_diccionario` | Lo mismo para el diccionario | `output/veredicto_diccionario/` |
| 7 | `python src/preparar_muestra.py --n 40` | Muestra para anotar (40 por película) | `data/muestra_para_anotar.csv` |
| – | *Anotar la columna `etiqueta` (MX / AR / CO / NEUTRO) y guardar como `data/gold_anotado.csv`* | Gold standard | – |
| 8 | `python src/evaluar_llm.py --gold data/gold_anotado.csv --pred Diccionario=output/pred_diccionario.json --pred LLM=output/resultados_llm_v1_<modelo>.json` | Métricas por ventana, comparando ambos sistemas | `output/comparacion_sistemas.csv`, `output/metricas_<sistema>.csv`, `output/matriz_confusion_<sistema>.csv`, `output/gold_anotado.json` |

**Notas**

- `resumen_dialectal.csv` necesita la columna `pais_real` (país conocido de cada película) para el paso 9. `main.py` no la genera: el paso 3b la completa a partir del nombre de la película (Argentina, Colombia, México). Si algún nombre no lo permite, usar `--mapa "Nombre exacto=AR"`. Repetir el paso 3b cada vez que se ejecute `main.py`.
- Después de regenerar las ventanas (paso 2), **volver a ejecutar 3 y 5**, porque los `id` de ventana tienen que coincidir entre gold, diccionario y LLM.
- Probar primero `v1` y luego `v2` (con ejemplos) sobre el mismo gold para ver cuál rinde mejor. Anotar cada ejecución en la tabla de prompts (sección 8).
- Cada ejecución del LLM queda registrada con el prompt completo en `output/prompts_usados.json`.

---

## 5. La interfaz (`index.html`)

Es una página estática, que se puede probar acá [https://ma-ivana.github.io/duct-2026-actividades/](https://ma-ivana.github.io/duct-2026-actividades/). **Todo se calcula en el navegador** (no se suben archivos a ningún servidor) y **no se llama al LLM**. La llamada al LLM se ejecuta solo desde Python.

### Pestañas

**Resultados del proyecto** (pantalla inicial). Muestra los resultados que generó Python.
1. Si los CSV están en el repositorio, la página los carga automáticamente. Si no, usar el selector de archivos y subir los CSV de `output/` (es posible elegir varios juntos).
2. Muestra distribución de ventanas por película, precisión/recall/F1 del diccionario, matriz de confusión, marcadores más frecuentes, y (después de que se suben) veredicto del LLM y comparación **Diccionario vs LLM**.

**1 · Datos y ventanas.** Sirve para probar el preprocesamiento.
1. Subir `.srt`, `.txt` o los `.json` del paso 1 (o hacer clic en *Cargar ejemplo*).
2. Se ve una tabla por película (subtítulos, palabras, vocabulario, mediana) y un histograma de palabras por ventana.
3. Cambiar *Subtítulos por ventana* y *Solape* para ver cómo varía; *Descargar ventanas.json* lo exporta.

**2 · Léxico.** Clasifica **cualquier película que se suba, aunque no se conozca su país**.
1. Cargar subtítulos en la pestaña 1.
2. Editar, si se desea, las listas de marcadores (`término ; peso`, de 1 débil a 3 fuerte).
3. Ajustar *Umbral mínimo* y *Margen* (por ventana) y los tres parámetros de *Veredicto* (por película).
4. *Clasificar ventanas* muestra: distribución por película, columna **Veredicto**, marcadores más frecuentes y las ventanas donde se encontraron marcas.

**3 · Evaluación.** Mide un clasificador contra un gold.
1. Subir un gold en JSON `[{"id","texto","etiqueta"}]` (el paso 8 lo genera como `output/gold_anotado.json`) y, opcional, las predicciones del LLM `[{"id","variante"}]`.
2. *Evaluar* calcula las métricas del léxico de la página y, si se subieron predicciones, también las del LLM. *Usar demo* carga 8 ejemplos inventados para mostrar cómo se ve.

**Probar texto.** Escribir o pegar oraciones o subtítulos (una por línea) y apretar *Clasificar texto*: devuelve la variante del texto completo, los puntos de cada país y la clasificación línea por línea con los marcadores resaltados. Usa el léxico y los parámetros de la pestaña 2.

> La página usa un léxico **simplificado y editable**, distinto del `diccionario_dialectal.json` de Python (que tiene regex y morfología). Para resultados más precisos y detallados, usar los scripts; la página sirve para explorar y probar.

---

## 6. Qué significa cada métrica

| Métrica | Qué responde | Cómo se calcula |
|---|---|---|
| **Precisión** (de una clase) | De las ventanas que el sistema marcó como *AR*, ¿cuántas realmente lo eran? | TP / (TP + FP) |
| **Recall** (sensibilidad) | De las ventanas que realmente eran *AR*, ¿cuántas encontró? Un recall bajo = **falsos negativos** (no detectados). | TP / (TP + FN) |
| **F1** | Equilibrio entre precisión y recall (el promedio armónico castiga que uno de los dos sea bajo). | 2·P·R / (P + R) |
| **Soporte** | Cantidad de ventanas reales de esa clase en el gold. Un soporte muy reducido hace que el F1 de esa clase sea poco confiable. | – |
| **Macro-F1** | Promedio simple del F1 de las clases con soporte. Trata igual a las clases chicas y a las grandes. | Σ F1 / n.º de clases |
| **Weighted-F1** | Igual, pero cada clase pesa según su soporte. | Σ F1·soporte / total |
| **Accuracy** | Proporción total de aciertos. Engaña cuando una clase domina (si el 70 % es NEUTRO, "decir siempre NEUTRO" ya da 70 %). | aciertos / total |
| **Kappa de Cohen** | Acuerdo con el gold **descontando el azar**. Orientativo: < 0,2 pobre · 0,2–0,4 débil · 0,4–0,6 moderado · 0,6–0,8 bueno · > 0,8 muy bueno. | (acc − azar) / (1 − azar) |
| **IC 95 % (bootstrap)** | Rango plausible del macro-F1: se remuestrea el gold 1000 veces. Un intervalo ancho avisa que la muestra es chica. | percentiles 2,5 y 97,5 |
| **Matriz de confusión** | Filas = etiqueta real, columnas = predicción. La diagonal son aciertos; fuera de ella ves **qué confunde con qué** (por ejemplo, MX con NEUTRO). | – |
| **% con marcas** | Porcentaje de ventanas de la película que no son NEUTRO. | (MX + AR + CO) / total |
| **Marcadores / 1000 palabras** | Densidad de marcadores, normaliza por largo de película. | – |
| **Puntos (diccionario)** | Suma de los pesos de los marcadores hallados para cada país en una ventana. | – |
| **Veredicto** | Variante de la película, o `INDETERMINADO`. Se decide solo con ventanas con marcas: líder ≥ umbral (50 %) y ventaja ≥ margen (15 puntos) sobre la segunda, con al menos 5 ventanas con marcas. | – |
| **Sin predicción** | Ventanas del gold para las que el sistema no devolvió resultado (cuentan como NEUTRO). | – |

**TP / FP / FN** = verdaderos positivos (acierto de la clase), falsos positivos (marcó la clase y no era) y falsos negativos (era la clase y no la marcó).

**Cómo leerlas juntas:** un accuracy alto con macro-F1 bajo suele significar que el sistema acierta solo la clase mayoritaria. Comparar Diccionario y LLM sobre el **mismo gold** (macro-F1 con su IC, recall por clase y matriz) es lo que demuestra si el LLM reduce los falsos negativos.

---

## 7. **Flujo en `modulo_V`:**

1. El sistema solo conoce **MX, AR, CO y NEUTRO**: una película chilena o española saldrá `NEUTRO` o `INDETERMINADO`, o se atribuirá mal a un país por pocas marcas ambiguas. Mirar siempre `% con marcas` y el motivo del veredicto.
2. No hay F1 en `modulo_V` (no existe un gold): la confianza en el resultado viene de la validación hecha en `modulo_V_pruebas`.

Para explorar películas o frases desconocidas sin ejecutar Python, usar `index.html`: pestaña **1** (subir subtítulos) → pestaña **2** (clasificar y ver el veredicto) o **Probar texto**.

---

## 8. Registro de prompts

El texto completo de cada ejecución se guarda automáticamente en `output/prompts_usados.json`. Resumen:

| ID | Fecha | Modelo | Temp. | Tipo | Observaciones |
|---|---|---|---|---|---|
| v1 | | | 0 | zero-shot | |
| v2 | | | 0 | few-shot (4 ejemplos inventados) | |

Los prompts viven en `src/prompts.py`. Cuando hay cambios, cada versión nueva se marca con `v3`, `v4`…

---

## 9. Limitaciones

- Con pocas películas de país conocido, la validación a nivel de película es débil (3 casos); por eso se evalúa también por ventana con un gold anotado.
- Que una película sea de un país no garantiza que sus ventanas tengan marcas de ese país.
- El LLM puede variar entre modelos y versiones, por eso se registra modelo y prompt.
- Los subtítulos suelen estar en español neutro o ser traducciones: una alta proporción de `NEUTRO` es un hallazgo esperable, no un error.

## 10. Seguridad y uso de IA

- La clave de API vive solo en `.env` (ignorado por Git); la página `index.html` es pública y nunca contiene claves.
- Se usó un asistente de IA para planificar el proyecto y generar código base, revisado, ejecutado y probado por la autora.

## 11. Configuración

- Configuración validada en modulo_V_pruebas y aplicada sin cambios en modulo_V: prompt v1, modelo gemini-3.5-flash, umbral 50 %, margen 15, mínimo 5