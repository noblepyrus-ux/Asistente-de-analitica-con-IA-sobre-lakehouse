import csv
import json
from pathlib import Path
from fastapi import FastAPI, HTTPException, Response
from fastapi.responses import FileResponse
from plotly.offline import get_plotlyjs
from sqlalchemy import text
from .config import get_settings
from .database import readonly_connection, configure_transaction
from .routes.ask import router

BASE_DIR = Path(__file__).resolve().parents[1]
REPO_DIR = BASE_DIR.parent

app = FastAPI(
    title="Lakehouse AI Assistant",
    version="0.3.0",
    description="Asistente analítico con FastAPI, LangChain, Groq, CAG + RAG (pgvector), gráficas Plotly y PostgreSQL Neon en solo lectura.",
)
app.include_router(router)


@app.get("/", include_in_schema=False)
def root():
    return FileResponse(REPO_DIR / "frontend" / "index.html")


@app.get("/api/info", tags=["system"])
def api_info():
    return {
        "message": "Lakehouse AI Assistant API is running",
        "version": app.version,
        "frontend": "/consultar",
        "docs": "/docs",
    }


@app.get("/health", tags=["system"])
def health_check():
    """Comprueba la conexion readonly; no valida el proveedor de IA ni todos los permisos."""
    try:
        with readonly_connection() as conn:
            configure_transaction(conn)
            conn.execute(text("SELECT 1"))
            rag_count = conn.execute(text("SELECT COUNT(*) FROM rag.fragmentos")).scalar()
        settings = get_settings()
        return {
            "status": "ok",
            "database": "connected",
            "connection": "readonly",
            "schema": settings.DB_SCHEMA,
            "tables": settings.tables,
            "model": settings.GROQ_MODEL,
            "rag_pgvector_fragments": int(rag_count or 0),
        }
    except Exception:
        raise HTTPException(503, "Base de datos no disponible o configuracion incompleta") from None


@app.get("/questions", tags=["evaluation"])
def list_test_questions():
    """Devuelve el set de 20 preguntas de evaluacion con sus categorias."""
    ruta = BASE_DIR / "data" / "test_questions.json"
    if not ruta.exists():
        raise HTTPException(404, "Set de preguntas no encontrado")
    return json.loads(ruta.read_text(encoding="utf-8"))


def _leer_corrida(carpeta: Path, categorias: dict[int, str]):
    hoja = carpeta / "calificacion.csv"
    if not hoja.exists():
        return None
    with hoja.open(encoding="utf-8-sig", newline="") as f:
        muestra = f.read(4096)
        f.seek(0)
        filas = list(csv.DictReader(f, dialect=csv.Sniffer().sniff(muestra, delimiters=",;")))
    items = []
    for r in filas:
        rid = (r.get("id") or "").strip()
        if not rid.isdigit():
            continue
        qid = int(rid)
        acierto = (r.get("acierto") or "").strip()
        items.append({
            "id": qid,
            "pregunta": (r.get("pregunta") or "").strip(),
            "categoria": categorias.get(qid, "general"),
            "acierto": int(acierto) if acierto in ("0", "1") else None,
            "motivo": (r.get("motivo") or "").strip(),
        })
    if not items:
        return None
    calificados = [i for i in items if i["acierto"] is not None]
    aciertos = sum(1 for i in calificados if i["acierto"] == 1)
    total = len(calificados) or len(items)
    por_cat = {}
    for i in items:
        cat = i["categoria"]
        bucket = por_cat.setdefault(cat, {"total": 0, "aciertos": 0})
        bucket["total"] += 1
        if i["acierto"] == 1:
            bucket["aciertos"] += 1
    for bucket in por_cat.values():
        bucket["porcentaje"] = round(100.0 * bucket["aciertos"] / bucket["total"], 1) if bucket["total"] else 0.0
    return {
        "nombre": carpeta.name,
        "total": len(items),
        "aciertos": aciertos,
        "porcentaje": round(100.0 * aciertos / total, 1) if total else 0.0,
        "categorias": por_cat,
        "items": items,
    }


@app.get("/evaluation/summary", tags=["evaluation"])
def evaluation_summary():
    """Devuelve el resumen y detalle de las corridas de evaluacion registradas."""
    ruta_preguntas = BASE_DIR / "data" / "test_questions.json"
    preguntas = json.loads(ruta_preguntas.read_text(encoding="utf-8")) if ruta_preguntas.exists() else []
    categorias = {p["id"]: p.get("category", "general") for p in preguntas}
    eval_dir = REPO_DIR / "evaluacion"
    corridas = []
    if eval_dir.exists():
        for carpeta in sorted(eval_dir.glob("corrida_*")):
            if carpeta.is_dir():
                resumen = _leer_corrida(carpeta, categorias)
                if resumen:
                    corridas.append(resumen)
    return {"total_preguntas": len(preguntas), "corridas": corridas}


@app.get("/consultar", include_in_schema=False)
def pagina_consultas():
    return FileResponse(REPO_DIR / "frontend" / "index.html")


@app.get("/consultar/plotly.js", include_in_schema=False)
def plotly_local():
    return Response(
        get_plotlyjs(),
        media_type="application/javascript",
        headers={"Cache-Control": "private, max-age=3600"},
    )
