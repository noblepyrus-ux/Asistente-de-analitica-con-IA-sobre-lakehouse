# Asistente de Analítica con IA sobre Lakehouse

Asistente analítico de lenguaje natural sobre un Data Lakehouse (AWS S3 Gold → PostgreSQL en Neon), construido con **FastAPI**, **LangChain** + **Groq**, arquitectura híbrida de contexto **CAG + RAG (`pgvector`)**, validación estricta de SQL mediante AST (**SQLGlot**), generación automática de **gráficas Plotly** y **análisis escrito**, **frontend web completo**, **evaluación automatizada sobre 20 preguntas** y **demo en vivo desplegada**.

---

## Demo y despliegue

- **Instancia local (activa en este equipo):** http://127.0.0.1:8000/
- **Swagger UI (`/docs`):** http://127.0.0.1:8000/docs
- **Healthcheck (`readonly` + `pgvector`):** http://127.0.0.1:8000/health
- **Resumen de evaluación JSON:** http://127.0.0.1:8000/evaluation/summary

> [!NOTE]
> Para una URL pública permanente en la nube, el repositorio incluye [`render.yaml`](render.yaml), [`backend/Dockerfile`](backend/Dockerfile) y [`docker-compose.yml`](docker-compose.yml). También puede exponerse temporalmente una instancia local mediante `cloudflared tunnel --url http://127.0.0.1:8000`.

---

## Arquitectura del Sistema

```mermaid
flowchart TD
    U["Usuario / Navegador"] -->|"UI Web (/ y /consultar)"| FE["Frontend Completo (HTML/JS + Plotly)"]
    U -->|"Try it out (/docs)"| SW["Swagger UI / OpenAPI"]
    FE -->|"POST /ask/"| API["FastAPI Backend (app/main.py)"]
    SW -->|"POST /ask/"| API

    subgraph Contexto["Contexto Hibrido (CAG + RAG)"]
        CAG["CAG: backend/contexto/reglas_negocio.md"]
        RAG["RAG: sentence-transformers + pgvector (rag.fragmentos)"]
    end

    API --> Contexto
    Contexto --> AG["Agente SQL (LangChain create_agent + ChatGroq)"]

    subgraph Tools["Herramientas del Agente"]
        T1["listar_tablas"]
        T2["consultar_esquema (0 filas de ejemplo)"]
        T3["ejecutar_sql"]
    end

    AG --> Tools
    T3 --> SEC["SQLGlot AST Guard (whitelist SELECT)"]
    SEC -->|"SET TRANSACTION READ ONLY + timeout 30s"| NEON[("Neon PostgreSQL (readonly_user)")]

    subgraph Lakehouse["Modelo Gold en Neon"]
        FS["public.fact_sales (10M+ filas)"]
        DP["public.dim_product"]
        DC["public.dim_customer"]
        DD["public.dim_date"]
        VR["rag.fragmentos (vector 384)"]
    end

    NEON --> Lakehouse
    S3["AWS S3 Gold (Parquet)"] -->|"scripts/migrate_to_neon.py (manual)"| Lakehouse

    T3 -->|"Filas SQL acotadas"| POST["Post-procesamiento"]
    POST --> CH["charts.py (Plotly JSON: barras / series temporales)"]
    POST --> AN["analysis.py (Analisis escrito cuantitativo)"]
    CH --> API
    AN --> API
```

### Componentes principales

1. **API FastAPI + Swagger (`backend/app/main.py`, `backend/app/routes/ask.py`)**
   - `POST /ask/`: recibe pregunta libre (`1` a `2000` caracteres), ejecuta el agente y retorna `answer`, `sql`, `results`, `grafica`, `analisis`, `fuentes_contexto`, `truncated`, `status` y `queries`.
   - `GET /health`: verifica conectividad `readonly` y fragmentos `pgvector`.
   - `GET /questions` y `GET /evaluation/summary`: exponen el set de 20 preguntas y las métricas históricas de evaluación para el frontend.
   - `GET /` y `GET /consultar`: sirven el frontend analítico completo.

2. **Seguridad multicapa (`backend/app/sql_security.py`, `backend/app/database.py`)**
   - La API utiliza **exclusivamente** `NEON_READONLY_URL` (`readonly_user`).
   - `validate_sql` parsea el SQL con **SQLGlot** (dialecto `postgres`), permite únicamente `SELECT` analíticos (y CTE no recursivos / `UNION`), bloquea comandos destructivos (`DELETE`, `DROP`, `INSERT`, `UPDATE`, `COPY`, `INTO`, `FOR UPDATE`), funciones peligrosas y tablas o esquemas fuera de `ALLOWED_TABLES`.
   - Cada consulta se ejecuta dentro de `SET TRANSACTION READ ONLY`, con `statement_timeout` configurable (por defecto `30000` ms para consultas sobre 10 millones de filas) y `LIMIT MAX_ROWS + 1`.

3. **Contexto CAG + RAG con `pgvector` (`backend/contexto/`, `backend/app/rag.py`)**
   - **CAG (Context-Augmented Generation):** [`backend/contexto/reglas_negocio.md`](backend/contexto/reglas_negocio.md) inyecta en el *system prompt* las definiciones de ventas (`is_return = false`), conteo de transacciones/devoluciones (`COUNT(DISTINCT invoice)`), agrupación de clientes (`customer_id`), anclaje de periodos calendario y manejo de ambigüedades.
   - **RAG vectorial:** [`backend/app/rag.py`](backend/app/rag.py) genera embeddings multilingües de 384 dimensiones (`paraphrase-multilingual-MiniLM-L12-v2`) y consulta `rag.fragmentos` en Neon mediante distancia coseno (`<=>`), complementado con respaldo local sobre las 5 fichas temáticas de [`backend/contexto/documentos/`](backend/contexto/documentos/).

4. **Gráficas y Análisis Escrito (`backend/app/charts.py`, `backend/app/analysis.py`)**
   - `generar_grafica` detecta automáticamente series temporales (`mes`, `month_start`, `date`, `year`) y comparativas categóricas (productos, países, clientes, días de la semana) para construir gráficas interactivas Plotly.
   - `analizar_resultados` redacta un análisis determinista con totales, promedios, líderes, brechas absolutas/porcentuales y variaciones temporales basadas estrictamente en los datos SQL.

5. **Frontend Completo (`frontend/index.html`)**
   - **Consultas IA:** compositor con filtros por categoría, historial local (`localStorage`), renderizado Markdown, gráficas interactivas Plotly, análisis escrito, tabla de datos con **exportación CSV** e inspector SQL auditable.
   - **Evaluación:** tablero comparativo de las 20 preguntas (Corrida 1 vs Corrida 2), gráfica de precisión por categoría y botón para probar cualquier pregunta en vivo.
   - **Arquitectura y API:** diagrama visual, estado en tiempo real desde `/health` y accesos directos a `/docs`, `/redoc` y `/openapi.json`.

---

## Evaluación (Set de 20 Preguntas)

El benchmark completo está documentado en [`evaluacion/REPORTE_EVALUACION.md`](evaluacion/REPORTE_EVALUACION.md).

| Corrida | Resultado | Detalle | Artefactos |
|---|---:|---|---|
| **Primera corrida (Baseline)** | **9 / 20 (45 %)** | 4 errores HTTP 503 por timeout SQL de 5s / límite de recursión, 4 errores de `COUNT(*)` vs `COUNT(DISTINCT invoice)`, 2 de `customer_sk` vs `customer_id` y 1 aclaración innecesaria. | [`evaluacion/corrida_1/calificacion.csv`](evaluacion/corrida_1/calificacion.csv) |
| **Segunda corrida (Post-mejoras)** | **19 / 20 (95 %)** | Resueltos todos los timeouts SQL y errores semánticos mediante CAG + RAG ampliado; único fallo en #10 por `RateLimitError` 429 transitorio de Groq. | [`evaluacion/corrida_2/calificacion.csv`](evaluacion/corrida_2/calificacion.csv) |

Comandos de verificación:

```bash
PYTHONPATH=backend python evaluacion/medir.py --corrida corrida_1 --puntaje
PYTHONPATH=backend python evaluacion/medir.py --corrida corrida_2 --puntaje
```

---

## Instalación, Ejecución Local y Pruebas

### 1. Entorno local

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r backend/requirements-dev.txt
cp -n backend/.env.example backend/.env
```

Completa `NEON_READONLY_URL` y `GROQ_API_KEY` en `backend/.env` y levanta la API + Frontend:

```bash
PYTHONPATH=backend uvicorn app.main:app --host 0.0.0.0 --port 8000
```

### 2. Docker / Render

```bash
docker compose up --build
```

Para Render, el repositorio incluye [`render.yaml`](render.yaml) apuntando a [`backend/Dockerfile`](backend/Dockerfile); solo requiere configurar los secretos `NEON_READONLY_URL` y `GROQ_API_KEY`.

### 3. Pruebas unitarias y de seguridad

```bash
PYTHONPATH=backend python -m pytest backend/tests -q
```

Las pruebas unitarias (`49 passed`) cubren el validador AST SQLGlot, límites de filas, sanitización de errores en FastAPI, flujo de herramientas LangChain con modelo/BD simulados, endpoints del frontend/evaluación y generación de gráficas y análisis.
