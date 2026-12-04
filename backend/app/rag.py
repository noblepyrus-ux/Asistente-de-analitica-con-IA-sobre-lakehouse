import json
from functools import lru_cache

from sentence_transformers import SentenceTransformer
from sqlalchemy import text

from .database import readonly_connection


@lru_cache(maxsize=1)
def obtener_modelo():
    return SentenceTransformer(
        "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
        local_files_only=True,
    )


def buscar_contexto(pregunta: str):
    vector = obtener_modelo().encode(pregunta, normalize_embeddings=True)

    consulta = text("""
        SELECT id, fuente, contenido
        FROM rag.fragmentos
        ORDER BY embedding <=> CAST(:vector AS vector), id
        LIMIT 1
    """)

    with readonly_connection() as conexion:
        fila = conexion.execute(
            consulta, {"vector": json.dumps(vector.tolist())}
        ).mappings().first()

    return dict(fila) if fila else None
