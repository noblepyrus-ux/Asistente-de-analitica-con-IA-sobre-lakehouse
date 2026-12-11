import asyncio
import json
from fastapi.responses import StreamingResponse
from starlette.concurrency import run_in_threadpool
import logging
import traceback
from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, field_validator
from ..agent import ask_question, AgentUnavailable

router = APIRouter(prefix="/ask", tags=["ask"])


class QuestionRequest(BaseModel):
    question: str = Field(
        min_length=1,
        max_length=2000,
        description="Pregunta libre en español sobre el Lakehouse; no requiere archivos ni opciones prefijadas.",
        examples=["¿Cuál es el top 5 de productos más vendidos?"],
    )

    @field_validator("question")
    @classmethod
    def clean_question(cls, value):
        value = value.strip()
        if not value:
            raise ValueError("Escribe una pregunta")
        return value


class QueryExecution(BaseModel):
    sql: str
    results: list[dict[str, Any]] = Field(default_factory=list)
    truncated: bool = False
    status: str
    error: str | None = None


class AskResponse(BaseModel):
    question: str = ""
    fuentes_contexto: list[str] = Field(default_factory=list)
    answer: str
    sql: str | None = None
    results: list[dict[str, Any]] = Field(default_factory=list)
    grafica: dict[str, Any] | None = None
    analisis: str = ""
    truncated: bool = False
    status: str
    queries: list[QueryExecution] = Field(default_factory=list)


def registrar_fallo(error):
    cadena = []
    while error is not None:
        marcos = traceback.extract_tb(error.__traceback__)
        sitio = next((m for m in reversed(marcos) if "/app/" in m.filename), None)
        lugar = f" en {sitio.name}:{sitio.lineno}" if sitio else ""
        codigo = getattr(error, "status_code", None)
        http = f" HTTP {codigo}" if isinstance(codigo, int) else ""
        cadena.append(type(error).__name__ + http + lugar)
        error = error.__cause__
    logging.getLogger("uvicorn.error").warning("Diagnostico /ask/: %s", " -> ".join(cadena))


@router.post("/", response_model=AskResponse, summary="Consultar al agente SQL del Lakehouse")
def ask(req: QuestionRequest):
    """Consulta libre -> CAG + RAG pgvector -> herramientas LangChain -> SQL validado -> gráfica y análisis."""
    try:
        return ask_question(req.question)
    except AgentUnavailable as error:
        registrar_fallo(error)
        raise HTTPException(503, "El agente no pudo completar la consulta. Intenta de nuevo.") from None
    except Exception as error:
        registrar_fallo(error)
        raise HTTPException(503, "Servicio no disponible. Revisa la configuracion local.") from None

@router.post("/stream", response_class=StreamingResponse, summary="Consultar con progreso en vivo")
async def ask_stream(req: QuestionRequest):
    async def events():
        queue = asyncio.Queue()
        loop = asyncio.get_running_loop()

        def send(stage, message):
            loop.call_soon_threadsafe(queue.put_nowait, {"type": "progress", "stage": stage, "message": message})

        async def run():
            try:
                result = await run_in_threadpool(ask_question, req.question, send)
                payload = AskResponse.model_validate(result).model_dump(mode="json")
                await queue.put({"type": "result", "data": payload})
            except Exception as error:
                registrar_fallo(error)
                await queue.put({"type": "error", "message": "El agente no pudo completar la consulta."})

        task = asyncio.create_task(run())
        try:
            while True:
                event = await queue.get()
                yield json.dumps(event, ensure_ascii=False) + "\n"
                if event["type"] != "progress":
                    break
        finally:
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)

    return StreamingResponse(events(), media_type="application/x-ndjson",
                             headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"})
