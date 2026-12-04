# Validacion de la base FastAPI + LangChain

Resultado observado: **42 pruebas aprobadas, 1 advertencia**, con Python 3.12.
Comando estandar: `PYTHONPATH=backend python -m pytest backend/tests -q`.
En este entorno las dependencias se instalaron en un directorio temporal y se
agrego ese directorio a PYTHONPATH; no se modifico el Python del sistema.
Las versiones principales estan en `backend/tested-versions.txt`.

Se comprobaron:

- SELECT con agregaciones, JOIN, CTE de lectura y agrupaciones temporales.
- Rechazo de escrituras, sentencias multiples, INTO, locks, funciones peligrosas,
  tipos personalizados, acceso a otros esquemas/catalogos y recursividad.
- Swagger/OpenAPI y validacion de preguntas libres en FastAPI.
- Flujo real de create_agent y herramientas, con modelo y conexion simulados.
- Rechazo de escritura antes de ejecutar contra la conexion simulada.
- Respuestas de aclaracion sin consulta, limites de filas y errores sanitizados.

La advertencia corresponde a la deprecacion de `langchain-community`, del cual
se utiliza SQLDatabase conforme al tutorial consultado. No impidio las pruebas.
No se deben actualizar dependencias sin repetirlas.

No se verificaron Neon, permisos efectivos, resultados Gold, capacidad semantica
real de Groq, facturacion, UI manual de Swagger ni el porcentaje de las 20
preguntas. No hay credenciales configuradas para esas pruebas. Ninguna llamada
real a AWS, Neon o Groq fue necesaria para estas pruebas.

El contexto local de negocio sigue las reglas del clon. Confirmar su correspondencia
con Neon y las tablas reales antes de evaluar la segunda entrega.

El repositorio original estaba montado en solo lectura; los cambios se prepararon
en una copia temporal. El paquete adjunto incluye un aplicador que verifica hashes
antes de escribir, permite revision en seco y no toca `.env`, `.git`, datos ni
servicios externos. El parche excluye la version antigua de `.env.example` para
no reproducir su credencial. El aplicador si instala su reemplazo saneado.
