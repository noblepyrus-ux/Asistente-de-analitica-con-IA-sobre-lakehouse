from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, field_validator
from ..agent import ask_question, AgentUnavailable

router = APIRouter(prefix="/ask", tags=["ask"])

class QuestionRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000,
                          description="Pregunta libre; no requiere archivos ni opciones prefijadas")

    @field_validator("question")
    @classmethod
    def clean_question(cls, value):
        value = value.strip()
        if not value:
            raise ValueError("Escribe una pregunta")
        return value

@router.post("/")
def ask(req: QuestionRequest):
    """Consulta libre -> herramientas LangChain -> SQL validado -> respuesta en espanol."""
    try:
        return ask_question(req.question)
    except AgentUnavailable:
        raise HTTPException(503, "El agente no pudo completar la consulta. Intenta de nuevo.") from None
    except Exception:
        raise HTTPException(503, "Servicio no disponible. Revisa la configuracion local.") from None
