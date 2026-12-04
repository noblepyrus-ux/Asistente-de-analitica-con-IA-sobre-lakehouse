from fastapi import FastAPI, HTTPException
from sqlalchemy import text
from .database import readonly_connection, configure_transaction
from .routes.ask import router

app = FastAPI(title="Lakehouse AI Assistant", version="0.2.0",
              description="Consultas libres con FastAPI y herramientas SQL de LangChain.")
app.include_router(router)

@app.get("/")
def root():
    return {"message": "Lakehouse AI Assistant API is running"}

@app.get("/health")
def health_check():
    """Comprueba la conexion readonly; no valida el proveedor de IA ni todos los permisos."""
    try:
        with readonly_connection() as conn:
            configure_transaction(conn)
            conn.execute(text("SELECT 1"))
        return {"status": "ok", "database": "connected", "connection": "readonly"}
    except Exception:
        raise HTTPException(503, "Base de datos no disponible o configuracion incompleta") from None
