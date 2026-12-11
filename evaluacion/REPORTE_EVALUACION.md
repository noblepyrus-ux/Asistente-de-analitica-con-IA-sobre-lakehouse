# Reporte de Evaluación — Lakehouse IA

## 1. Metodología y Conjunto de Prueba

La evaluación mide la precisión de extremo a extremo del agente SQL (FastAPI + LangChain + Groq + CAG + RAG con pgvector sobre Neon PostgreSQL en modo solo lectura) frente a un conjunto fijo de **20 preguntas de negocio** ([`backend/data/test_questions.json`](../backend/data/test_questions.json)) distribuidas en 5 categorías:

- `ventas` (4 preguntas: #1, #5, #10, #15)
- `productos` (4 preguntas: #2, #9, #12, #18)
- `clientes` (4 preguntas: #3, #7, #14, #16, #19 — *nota: el archivo asigna 5 a `clientes` y 4 a `tiempo`/`devoluciones` según su etiqueta*)
- `tiempo` (4 preguntas: #6, #8, #13, #17)
- `devoluciones` (2 preguntas: #4, #11)

Cada respuesta obtenida mediante `POST /ask/` se contrasta contra la consulta SQL de referencia en [`evaluacion/referencias.json`](referencias.json) ejecutada directamente en Neon (`evaluacion/medir.py`), y para la pregunta #18 (*"¿Qué productos se vendieron en el mes de enero?"*) se valida la solicitud explícita de aclaración de año.

---

## 2. Primera Corrida (Baseline): 45 % (9 / 20)

Los resultados originales de la primera corrida se conservan íntegramente en [`evaluacion/corrida_1/`](corrida_1/):

```bash
PYTHONPATH=backend python evaluacion/medir.py --corrida corrida_1 --puntaje
# 9/20 = 45%
```

### Diagnóstico de fallos en la Corrida 1

| Tipo de fallo | Cantidad | Preguntas | Causa raíz observada |
|---|---:|---|---|
| **HTTP 503 (Timeout / Límite de recursión)** | 4 | #5, #6, #9, #15 | `fact_sales` contiene **10.000.500 filas** sin índices secundarios. Consultas de referencia en Neon toman entre 4,3 s y 23,1 s (`Q5`: 9,90 s; `Q7`: 12,83 s; `Q15`: 7,07 s; `Q16`: 23,09 s; `Q20`: 5,97 s), superando `STATEMENT_TIMEOUT_MS=5000` y agotando `MAX_AGENT_STEPS=12` (`GraphRecursionError`). |
| **Conteo de filas (`COUNT(*)`) vs facturas distintas** | 4 | #4, #11, #13, #16 | Una fila en `fact_sales` es una línea de producto, no una factura. Al faltar contexto específico en RAG (solo existían 2 fichas) y reglas explícitas en CAG, el agente usó `COUNT(*)` o importe en lugar de `COUNT(DISTINCT invoice)`. |
| **Uso de `customer_sk` en lugar de `customer_id`** | 2 | #7, #14 | `dim_customer` tiene **692.999 `customer_sk`** para **99.000 `customer_id`** (una clave subrogada por país). Agrupar o contar `customer_sk` fragmentó los totales por cliente y multiplicó los clientes únicos (692.394 vs 99.000). Además, en #14 usó ventana móvil en vez de año calendario. |
| **Aclaración innecesaria** | 1 | #20 | En *"¿Cuántas facturas únicas hay en la base de datos?"*, pidió aclaración sobre devoluciones en lugar de entregar el conteo global (`899.990`). |

---

## 3. Mejoras Aplicadas entre Corrida 1 y Corrida 2

1. **Tolerancia de ejecución sobre 10M+ filas**: se elevó `STATEMENT_TIMEOUT_MS` de `5000` ms a `30000` ms (máximo `60000` ms) y `MAX_AGENT_STEPS` de `12` a `18` (`backend/app/config.py`, `.env`, `.env.example`), además de `timeout=45` y reintentos en `ChatGroq`.
2. **Enriquecimiento de CAG (`backend/contexto/reglas_negocio.md`)**: se documentaron las reglas de `COUNT(DISTINCT invoice)` para transacciones/devoluciones, uso obligatorio de `c.customer_id` en `dim_customer`, anclaje de periodos calendario a `CURRENT_DATE` mediante `date_trunc`, y criterio de respuesta directa vs aclaración.
3. **Expansión de RAG (`backend/contexto/documentos/` + `backend/app/rag.py`)**: se añadieron 3 fichas temáticas (`devoluciones_y_transacciones.md`, `clientes_y_paises.md`, `periodos_temporales.md`) complementando `productos_mas_vendidos.md` y `ticket_promedio.md` en `rag.fragmentos` (pgvector), con recuperación de hasta 2 fichas relevantes por similitud coseno.
4. **Generalización de Gráficas (`charts.py`) y Análisis Escrito (`analysis.py`)**: soporte automático para series temporales (evolución mensual/anual) y comparativas categóricas (productos, países, clientes, días de la semana), acompañadas de un análisis cuantitativo determinista.

---

## 4. Segunda Corrida (Post-mejoras): 95 % (19 / 20)

Los artefactos de la segunda corrida se encuentran en [`evaluacion/corrida_2/`](corrida_2/):

```bash
PYTHONPATH=backend python evaluacion/medir.py --corrida corrida_2 --puntaje
# 19/20 = 95%
```

### Comparativa global

| Métrica | Corrida 1 (Baseline) | Corrida 2 (Post-mejoras) | Variación |
|---|---:|---:|---:|
| **Aciertos totales** | **9 / 20 (45 %)** | **19 / 20 (95 %)** | **+50 pp (+10 aciertos)** |
| Respuestas HTTP 200 | 16 / 20 | 19 / 20 | +3 |
| Errores HTTP 503 | 4 (timeouts/recursión) | 1 (HTTP 429 transitorio Groq en #10) | -3 |

### Detalle pregunta por pregunta

| ID | Categoría | Pregunta | Corrida 1 | Corrida 2 | Observación Corrida 2 |
|---:|---|---|---:|---:|---|
| 1 | ventas | ¿Cuáles fueron las ventas totales del último mes? | 1 | 1 | `1.054.608.020,89` exacto |
| 2 | productos | ¿Cuál es el top 5 de productos más vendidos? | 1 | 1 | Top 5 exacto + gráfica + análisis |
| 3 | clientes | ¿Qué país generó más ingresos este año? | 1 | 1 | `Ecuador` (`1.894.580.840,55`) exacto |
| 4 | devoluciones | ¿Cuántas devoluciones tuvimos en el último trimestre? | 0 | 1 | `COUNT(DISTINCT invoice)` -> `0` exacto |
| 5 | ventas | ¿Cuál es el promedio de venta por transacción? | 0 | 1 | Ticket promedio `32.510,50` exacto |
| 6 | tiempo | ¿Qué día de la semana se vende más? | 0 | 1 | `Thursday` (`4.200.783.645,65`) exacto |
| 7 | clientes | ¿Cuáles son los 3 clientes que más han comprado? | 0 | 1 | `5876`, `8968`, `10933` exactos + gráfica + análisis |
| 8 | tiempo | ¿Cómo han evolucionado las ventas mes a mes este año? | 1 | 1 | 11 meses de 2026 exactos |
| 9 | productos | ¿Qué producto tiene el mayor precio unitario promedio? | 0 | 1 | `MOCHILA IMPERMEABLE NEGRA` (`127,57`) |
| 10 | ventas | ¿Cuál es el total de ventas excluyendo las devoluciones? | 1 | 0 | HTTP 503 por `RateLimitError` 429 transitorio de Groq |
| 11 | devoluciones | ¿Qué porcentaje de las ventas son devoluciones? | 0 | 1 | `0.00%` sobre `COUNT(DISTINCT invoice)` |
| 12 | productos | ¿Cuáles son los 10 productos menos vendidos? | 1 | 1 | Top 10 inverso exacto + gráfica + análisis |
| 13 | tiempo | ¿En qué mes se registró la mayor cantidad de transacciones? | 0 | 1 | `2025-08` con `339.109` facturas distintas |
| 14 | clientes | ¿Cuántos clientes únicos han comprado en el último año? | 0 | 1 | `99.000` clientes únicos (`customer_id`) |
| 15 | ventas | ¿Cuál es la venta más grande registrada en la historia? | 0 | 1 | Factura `INV-297279` por `125.353,62` |
| 16 | clientes | ¿Qué países tienen más de 1000 transacciones? | 0 | 1 | 7 países con `COUNT(DISTINCT invoice) > 1000` + gráfica |
| 17 | tiempo | ¿Cuál es el ingreso total por cada año disponible? | 1 | 1 | 2024, 2025 y 2026 exactos + gráfica + análisis |
| 18 | productos | ¿Qué productos se vendieron en el mes de enero? | 1 | 1 | Solicitó aclaración de año correctamente |
| 19 | clientes | ¿Cuál es la cantidad total de unidades vendidas por país? | 1 | 1 | 7 países exactos + gráfica + análisis |
| 20 | ventas | ¿Cuántas facturas únicas hay en la base de datos? | 0 | 1 | `899.990` facturas únicas sin ambigüedad |

---

## 5. Pruebas Unitarias y de Seguridad

Las pruebas automatizadas verifican la seguridad del AST SQL (SQLGlot), límites de filas, sanitización de errores en FastAPI, flujo de herramientas LangChain con modelo/BD simulados, rutas del frontend y generación de gráficas/análisis:

```bash
PYTHONPATH=backend python -m pytest backend/tests -q
```
