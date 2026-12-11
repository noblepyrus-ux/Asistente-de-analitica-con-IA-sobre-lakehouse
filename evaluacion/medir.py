"""Ejecutar desde la raíz con PYTHONPATH=backend.
Uso:
  PYTHONPATH=backend python evaluacion/medir.py --corrida corrida_2
  PYTHONPATH=backend python evaluacion/medir.py --corrida corrida_1 --puntaje
"""
import argparse
import csv
import json
import sys
from datetime import date
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from sqlalchemy import text
from app.database import readonly_connection

parser = argparse.ArgumentParser()
parser.add_argument("--corrida", default="corrida_1", help="Subcarpeta dentro de evaluacion/")
parser.add_argument("--puntaje", action="store_true", help="Calcula el puntaje a partir de calificacion.csv")
parser.add_argument("--url", default="http://127.0.0.1:8000/ask/", help="URL del endpoint /ask/")
args = parser.parse_args()

base = Path("evaluacion")
carpeta = base / args.corrida
carpeta.mkdir(parents=True, exist_ok=True)
preguntas = json.loads(Path("backend/data/test_questions.json").read_text(encoding="utf-8"))
referencias = json.loads((base / "referencias.json").read_text(encoding="utf-8"))
hoja = carpeta / "calificacion.csv"
if not hoja.exists():
    with hoja.open("x", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["id", "pregunta", "acierto", "motivo"])
        writer.writerows((p["id"], p["question"], "", "") for p in preguntas)

if args.puntaje:
    with hoja.open(encoding="utf-8-sig", newline="") as f:
        muestra = f.read(4096)
        f.seek(0)
        filas = list(csv.DictReader(f, dialect=csv.Sniffer().sniff(muestra, delimiters=",;")))
    filas = [r for r in filas if (r.get("id") or "").strip().isdigit()]
    assert sorted(int(r["id"]) for r in filas) == list(range(1, 21)), "Revisa los 20 ID"
    notas = [r["acierto"].strip() for r in filas]
    assert all(n in ("0", "1") for n in notas), "Quedan casos sin calificar"
    print(f"{notas.count('1')}/20 = {5 * notas.count('1')}%")
    sys.exit()

for p in preguntas:
    i = p["id"]
    destino = carpeta / f"{i:02}.json"
    if destino.exists():
        continue
    sql = referencias[str(i)]
    esperado = "Pedir el año de enero"
    if sql:
        with readonly_connection() as conn:
            conn.execute(text("SET TRANSACTION READ ONLY"))
            conn.execute(text("SET LOCAL statement_timeout = '60s'"))
            esperado = [dict(r) for r in conn.execute(text(sql)).mappings()]
    datos = json.dumps({"question": p["question"]}).encode()
    peticion = Request(args.url, data=datos, headers={"Content-Type": "application/json"})
    try:
        with urlopen(peticion, timeout=240) as res:
            respuesta, http = json.load(res), res.status
    except HTTPError as exc:
        respuesta, http = {"detail": exc.read().decode()[:500]}, exc.code
    caso = dict(
        id=i,
        fecha=str(date.today()),
        pregunta=p["question"],
        esperado=esperado,
        http=http,
        obtenido=respuesta,
    )
    temporal = destino.with_suffix(".tmp")
    temporal.write_text(json.dumps(caso, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    temporal.replace(destino)
    print(f"{i}/20 guardada: HTTP {http}", flush=True)
