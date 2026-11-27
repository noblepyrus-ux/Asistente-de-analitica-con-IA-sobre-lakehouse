from groq import Groq
from sqlalchemy import text
from .config import settings
from .database import engine_readonly

# Cliente de Groq
client = Groq(api_key=settings.GROQ_API_KEY)

# Esquema de la base de datos (CAG: siempre en el prompt)
SCHEMA = """
TABLE fact_sales (
    invoice VARCHAR,
    product_sk BIGINT,
    customer_sk BIGINT,
    date_sk BIGINT,
    quantity BIGINT,
    unit_price DECIMAL,
    total_amount DECIMAL,
    is_return BOOLEAN
)

TABLE dim_product (
    product_sk BIGINT,
    stock_code VARCHAR,
    description VARCHAR
)

TABLE dim_customer (
    customer_sk BIGINT,
    customer_id BIGINT,
    country VARCHAR
)

TABLE dim_date (
    date_sk BIGINT,
    date DATE,
    year INT,
    month INT,
    day INT,
    weekday VARCHAR
)
"""

# Reglas de negocio (CAG: siempre en el prompt)
BUSINESS_RULES = """
REGLAS DE NEGOCIO:
- Las devoluciones tienen is_return = true. Excluirlas por defecto en cálculos de ventas.
- Las ventas totales = SUM(total_amount) WHERE is_return = false.
- Usar JOINs entre fact_sales y dimensiones por sus surrogate keys (product_sk, customer_sk, date_sk).
- Responde SOLO con el SQL, sin explicaciones.
- Usa sintaxis PostgreSQL.
"""

SYSTEM_PROMPT = f"""Eres un experto en SQL y análisis de datos.
Tienes acceso a una base de datos PostgreSQL con el siguiente esquema:

{SCHEMA}

{BUSINESS_RULES}

Ejemplos:
- "¿Cuáles fueron las ventas totales?" → SELECT SUM(total_amount) FROM fact_sales WHERE is_return = false
- "¿Top 5 productos más vendidos?" → SELECT p.description, SUM(f.quantity) as total_qty FROM fact_sales f JOIN dim_product p ON f.product_sk = p.product_sk WHERE f.is_return = false GROUP BY p.description ORDER BY total_qty DESC LIMIT 5
"""


def generate_sql(question: str) -> str:
    """Genera SQL a partir de una pregunta en español usando Groq."""
    response = client.chat.completions.create(
        model=settings.GROQ_MODEL,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": question}
        ],
        temperature=0.1,
        max_tokens=500
    )
    
    sql = response.choices[0].message.content.strip()
    
    # Limpiar el SQL (quitar markdown si viene con ```sql ... ```)
    if sql.startswith("```"):
        sql = sql.split("\n")[1:-1]  # Quitar primera y última línea
        sql = "\n".join(sql)
    
    return sql


def execute_sql(sql: str) -> list[dict]:
    """Ejecuta el SQL en Neon con el usuario readonly."""
    with engine_readonly.connect() as conn:
        result = conn.execute(text(sql))
        # Convertir a lista de diccionarios
        columns = result.keys()
        rows = [dict(zip(columns, row)) for row in result.fetchall()]
        return rows


def ask_question(question: str) -> dict:
    """Flujo completo: pregunta → SQL → resultado."""
    try:
        sql = generate_sql(question)
        results = execute_sql(sql)
        return {
            "question": question,
            "sql": sql,
            "results": results,
            "status": "success"
        }
    except Exception as e:
        return {
            "question": question,
            "sql": None,
            "results": None,
            "error": str(e),
            "status": "error"
        }