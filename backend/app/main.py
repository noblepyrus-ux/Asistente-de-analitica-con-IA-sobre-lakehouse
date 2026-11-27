from fastapi import FastAPI
from .database import engine
from sqlalchemy import text

app = FastAPI(title="Lakehouse AI Assistant")

@app.get("/health")
def health_check():
    """Verifica que la API y la base de datos estén conectadas."""
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return {"status": "ok", "database": "connected"}
    except Exception as e:
        return {"status": "error", "database": str(e)}

@app.get("/")
def root():
    return {"message": "Lakehouse AI Assistant API is running"}


# Agrega esto al final:
from .routes import ask
app.include_router(ask.router)