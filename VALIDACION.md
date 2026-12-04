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

## Segunda entrega

La primera corrida obtuvo **9 aciertos de 20 (45 %)**. Consulta la [calificación por pregunta](evaluacion/corrida_1/calificacion.csv) y las [respuestas guardadas](evaluacion/corrida_1/). Las capturas siguientes documentan pruebas manuales adicionales.

Las [reglas CAG](backend/contexto/reglas_negocio.md) definen las métricas. El [agente](backend/app/agent.py) incorpora las fichas seleccionadas mediante [búsqueda vectorial](backend/app/rag.py). El equipo confirmó en Neon el total de ventas sin devoluciones de 29.259.123.973,82. En el ranking por unidades, el set de bolígrafos superó a la agenda por 12.309 unidades. [Abrir la gráfica HTML](evaluacion/graficas/top_5_productos.html).

### Ranking de productos en Swagger

![Ranking de productos en Swagger](docs/evidencias/Captura%20de%20pantalla%20de%202026-12-03%2018-23-17.png)

### Consulta informal sobre unidades del teclado

![Consulta informal sobre unidades del teclado](docs/evidencias/Captura%20de%20pantalla%20de%202026-12-03%2020-06-18.png)

### Gráfica de los cinco productos más vendidos

![Gráfica de los cinco productos más vendidos](docs/evidencias/Captura%20de%20pantalla%20de%202026-12-03%2020-14-43.png)

### Consulta sobre tazas sin devoluciones

![Consulta sobre tazas sin devoluciones](docs/evidencias/Captura%20de%20pantalla%20de%202026-12-03%2023-25-51.png)

### Ranking con una pregunta abreviada

![Ranking con una pregunta abreviada](docs/evidencias/Captura%20de%20pantalla%20de%202026-12-03%2023-37-54.png)

### Consulta de ventas sin devoluciones

![Consulta de ventas sin devoluciones](docs/evidencias/Captura%20de%20pantalla%20de%202026-12-03%2023-40-11.png)

### Error de validación del cuerpo de la solicitud (HTTP 422)

![Error de validación del cuerpo de la solicitud (HTTP 422)](docs/evidencias/Captura%20de%20pantalla%20de%202026-12-03%2023-41-37.png)
