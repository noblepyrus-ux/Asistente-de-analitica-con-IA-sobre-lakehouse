"""Desde la raíz, redirigir stdout a un archivo SQL y ejecutar con un rol de carga."""
import json
from pathlib import Path
from sentence_transformers import SentenceTransformer

modelo = SentenceTransformer("sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2")
def literal(valor):
    return "'" + valor.replace("'", "''") + "'"

print("BEGIN;")
for ruta in sorted(Path("backend/contexto/documentos").glob("*.md")):
    contenido = ruta.read_text(encoding="utf-8")
    vector = modelo.encode(contenido, normalize_embeddings=True)
    assert len(vector) == 384
    valores = [ruta.stem, str(ruta), contenido, json.dumps(vector.tolist())]
    print("INSERT INTO rag.fragmentos (id, fuente, contenido, embedding) VALUES ("
          + ", ".join(map(literal, valores)) + ") ON CONFLICT (id) DO UPDATE SET "
          "fuente=excluded.fuente, contenido=excluded.contenido, embedding=excluded.embedding;")
print("COMMIT;")
