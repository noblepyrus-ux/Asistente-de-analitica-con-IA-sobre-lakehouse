import json
import logging
from functools import lru_cache
from pathlib import Path
from sentence_transformers import SentenceTransformer
from sqlalchemy import text
from .database import readonly_connection

logger = logging.getLogger(__name__)
MODELO_EMBEDDINGS = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
DIR_DOCUMENTOS = Path(__file__).resolve().parents[1] / "contexto" / "documentos"


@lru_cache(maxsize=1)
def obtener_modelo():
    try:
        return SentenceTransformer(MODELO_EMBEDDINGS, local_files_only=True)
    except Exception:
        return SentenceTransformer(MODELO_EMBEDDINGS)


@lru_cache(maxsize=1)
def _documentos_locales():
    """Carga y vectoriza fichas locales como respaldo si faltan en rag.fragmentos."""
    if not DIR_DOCUMENTOS.exists():
        return []
    modelo = obtener_modelo()
    docs = []
    for ruta in sorted(DIR_DOCUMENTOS.glob("*.md")):
        contenido = ruta.read_text(encoding="utf-8")
        vector = modelo.encode(contenido, normalize_embeddings=True)
        docs.append({
            "id": ruta.stem,
            "fuente": f"local:{ruta.name}",
            "contenido": contenido,
            "vector": vector,
        })
    return docs


def buscar_contexto(pregunta: str, limite: int = 2, umbral_distancia: float = 0.72):
    try:
        vector = obtener_modelo().encode(pregunta, normalize_embeddings=True)
    except Exception as exc:
        logger.warning("No se pudo generar embedding para RAG: %s", type(exc).__name__)
        return None

    candidatos = []
    ids_pgvector = set()
    try:
        consulta = text("""
            SELECT id, fuente, contenido, (embedding <=> CAST(:vector AS vector)) AS distancia
            FROM rag.fragmentos
            ORDER BY distancia ASC, id ASC
            LIMIT 5
        """)
        with readonly_connection() as conexion:
            filas = conexion.execute(
                consulta,
                {"vector": json.dumps(vector.tolist())},
            ).mappings().all()
        for fila in filas:
            item = dict(fila)
            item["distancia"] = float(item["distancia"]) if item["distancia"] is not None else 1.0
            candidatos.append(item)
            ids_pgvector.add(item["id"])
    except Exception as exc:
        logger.warning("No se pudo consultar rag.fragmentos en pgvector: %s", type(exc).__name__)

    for doc in _documentos_locales():
        if doc["id"] in ids_pgvector:
            continue
        similitud = float(vector @ doc["vector"])
        candidatos.append({
            "id": doc["id"],
            "fuente": doc["fuente"],
            "contenido": doc["contenido"],
            "distancia": 1.0 - similitud,
        })

    if not candidatos:
        return None

    candidatos.sort(key=lambda c: (c["distancia"], c["id"]))
    relevantes = [c for c in candidatos if c["distancia"] <= umbral_distancia][:limite]
    if not relevantes:
        relevantes = [candidatos[0]]

    if len(relevantes) == 1:
        item = relevantes[0]
        item["fuentes"] = [item["id"]]
        return item

    return {
        "id": relevantes[0]["id"],
        "fuente": ", ".join(r["fuente"] for r in relevantes),
        "fuentes": [r["id"] for r in relevantes],
        "contenido": "\n\n---\n\n".join(r["contenido"] for r in relevantes),
        "distancia": relevantes[0]["distancia"],
    }
