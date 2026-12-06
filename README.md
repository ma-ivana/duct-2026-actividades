# **Diplomatura Universitaria en IA Generativa, PLN, Análisis de Datos y Python 2026**


#### Universidad de Córdoba (Argentina) 
***
### **ACTIVIDADES PRÁCTICAS**


#### Módulos I y II: Inteligencia Artificial Generativa  

#### Módulo III: Análisis de datos  

#### Módulo IV: Python
 - Analizador de frecuencias: [código e informe](modulo_IV/clase2/Actividad_2/README.md)
 - Analizador gráfico de frecuencias: [código e informe](modulo_IV/clase3/Actividad_3/README.md)
 - Pruebas con Pytest: [código e informe](modulo_IV/clase4/Actividad_4/README.md)
 - Actividad Integradora: [README](modulo_IV/Actividad_Integradora/README.md)

#### Módulo V: Proyecto integrador
 - El proyecto responde: **¿qué variedad del español (México, Argentina o Colombia) predomina en los subtítulos de una película, y qué tan confiable es esa respuesta?** Para eso combina limpieza de datos con Python, un diccionario de marcadores dialectales, un LLM y métricas (precisión, recall, F1) que miden si cada método funciona.
 - Se compone de dos módulos:

| Módulo | Para qué sirve |
|---|---|
| [modulo_V_pruebas](modulo_V_pruebas) | Películas de **país conocido** (AR, CO, MX). Funciona como banco de pruebas: acá se calibra y se **valida** el proceso. |
| [modulo_V](modulo_V) | Películas de **país desconocido**. Se usa el proceso ya validado para obtener un veredicto. No hay gold standard. | 

- En la [versión live](https://ma-ivana.github.io/duct-2026-actividades/) de la página `index.html`, se puede probar el proceso y ver los resultados. **Todo se calcula en el navegador** (no se suben archivos a ningún servidor) y **no se llama al LLM**. La llamada al LLM se ejecuta solo desde Python.

- Para detalles sobre el proyecto, conocer su funcionamiento y ver cómo implementarlo, consultar el [README.md](modulo_V_pruebas/README.md) del Módulo V.

---