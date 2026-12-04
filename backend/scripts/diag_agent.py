"""Diagnostico: ejecuta el agente sin el envoltorio que oculta el error."""
import sys
import traceback

sys.path.insert(0, ".")  # para que "app" sea importable desde backend/

from app.agent import ask_question

try:
    resultado = ask_question("que tablas tenemos?")
    print("OK:", resultado)
except Exception:
    traceback.print_exc()