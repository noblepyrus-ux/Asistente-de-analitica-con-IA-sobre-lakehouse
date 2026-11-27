from fastapi import APIRouter
from pydantic import BaseModel
from ..agent import ask_question

router = APIRouter(prefix="/ask", tags=["ask"])

class QuestionRequest(BaseModel):
    question: str

@router.post("/")
def ask(req: QuestionRequest):
    """Endpoint del agente SQL: traduce pregunta → SQL → resultado."""
    return ask_question(req.question)