# Asistente de Analitica con IA sobre Lakehouse

API REST que permite realizar preguntas en lenguaje natural sobre un Data Warehouse (modelo estrella) alojado en la nube, utilizando un agente SQL (Text-to-SQL) con arquitectura CAG (Context-Augmented Generation).

## Arquitectura

El sistema traduce preguntas de negocio en consultas SQL reales, las ejecuta de forma segura y devuelve los resultados en formato JSON.

1. **Entrada:** El usuario envia una pregunta en espanol al endpoint `/ask`.
2. **CAG (Contexto):** El agente inyecta en el prompt del LLM el esquema de la base de datos y las reglas de negocio (ej: "excluir devoluciones por defecto").
3. **Generacion:** El modelo (GPT-OSS 120B via Groq) genera la consulta SQL optima.
4. **Ejecucion Segura:** La consulta se ejecuta en Neon (PostgreSQL) utilizando un usuario con permisos de solo lectura.
5. **Respuesta:** Se devuelve el SQL generado y los resultados de la base de datos.

## Tech Stack

- **Backend:** Python 3.14, FastAPI, Uvicorn
- **Base de Datos:** PostgreSQL (Neon)
- **Data Lake:** AWS S3 (Capa Gold en Parquet)
- **IA / LLM:** Groq API (GPT-OSS 120B)
- **ORM:** SQLAlchemy + psycopg2
- **Datos:** Pandas, PyArrow

## Estructura del Proyecto

    lakehouse-ia/
    ├── backend/
    │   ├── app/                  # Codigo de la API FastAPI
    │   │   ├── agent.py          # Cerebro del agente (Prompt + Groq + SQL)
    │   │   ├── config.py         # Gestion de variables de entorno
    │   │   ├── database.py       # Conexiones a Neon (Owner y Readonly)
    │   │   ├── main.py           # Entry point de la API
    │   │   └── routes/ask.py     # Endpoint POST /ask
    │   ├── data/                 # Set de 20 preguntas de prueba
    │   ├── scripts/              # Scripts de migracion (S3 -> Neon)
    │   ├── tests/                # Pruebas de calidad del agente
    │   └── requirements.txt      # Dependencias de Python
    └── README.md

## Instalacion y Uso

### 1. Clonar y Entorno Virtual

    git clone <URL_DEL_REPO>
    cd lakehouse-ia
    python -m venv venv
    source venv/bin/activate

En Windows usa: `venv\Scripts\activate`

### 2. Instalar Dependencias

    pip install -r backend/requirements.txt

### 3. Configurar Variables de Entorno

Crea un archivo `backend/.env` basado en `backend/.env.example`:

    NEON_URL=postgresql://neondb_owner:***@.../neondb?sslmode=require
    NEON_READONLY_URL=postgresql://readonly_user:***@.../neondb?sslmode=require
    GROQ_API_KEY=gsk_***
    GROQ_MODEL=openai/gpt-oss-120b

### 4. Levantar el Servidor

    cd backend
    uvicorn app.main:app --reload

La documentacion interactiva (Swagger) estara disponible en: http://127.0.0.1:8000/docs

## Seguridad

- **Usuario Readonly:** El agente de IA solo tiene permisos SELECT en la base de datos. No puede modificar ni borrar datos.
- **Variables de Entorno:** Las credenciales nunca se suben al repositorio (.env esta en .gitignore).

## Roadmap (Proximos Pasos)

- Implementar RAG con pgvector para recuperar ejemplos de preguntas-SQL validadas (Few-shot prompting).
- Agregar memoria conversacional para permitir preguntas de seguimiento.
- Generacion de graficas interactivas (Plotly) a partir de los resultados.
- Frontend en Next.js con interfaz tipo chat.