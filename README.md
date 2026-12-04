# Asistente de analitica con IA sobre Lakehouse

Segundo avance: FastAPI y un agente SQL que utiliza herramientas
reales de LangChain con Groq. Acepta preguntas libres y devuelve una respuesta
escrita basada en los resultados de PostgreSQL.

El archivo `backend/data/test_questions.json` es un conjunto de evaluacion; el
agente NO lo carga, NO elige respuestas de una lista y NO requiere adjuntos.
No se garantiza comprender cualquier falta de ortografia: ante ambiguedad debe
pedir aclaracion. Cada peticion es independiente, sin historial conversacional.

## Flujo implementado

`POST /ask/` recibe `question`. `ChatGroq` se integra mediante `langchain-groq`;
`create_agent` de LangChain administra las llamadas a estas herramientas:

1. `listar_tablas`: descubre las tablas permitidas.
2. `consultar_esquema`: obtiene estructura y relaciones mediante `SQLDatabase`,
   con cero filas de ejemplo.
3. `ejecutar_sql`: analiza el AST PostgreSQL con SQLGlot, valida tablas y
   operaciones, ejecuta en transaccion READ ONLY y devuelve filas acotadas.
4. El modelo elabora la respuesta en espanol con los resultados de herramientas.

El esquema ya no esta escrito a mano en el prompt. Las reglas iniciales conservan
la definicion existente de ventas (`SUM(total_amount)` sin devoluciones) y
facturas (`COUNT(DISTINCT invoice)`). Deben contrastarse con el modelo real.
No se inventa moneda, utilidad ni causas de cambios en ventas.

## Requisitos e instalacion

Python 3.11 o superior (pruebas locales ejecutadas con Python 3.12), un entorno
virtual, una URL de Neon de solo lectura y una clave Groq. Usa un modelo que
admita llamadas a herramientas; el valor por defecto es `openai/gpt-oss-120b`.
Su disponibilidad y cuota dependen de tu cuenta. No se activa ningun plan de pago.

Desde la raiz del repositorio:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r backend/requirements-dev.txt
```

En Debian/Ubuntu/Mint, si falta `venv`, instala `python3-venv` y `python3-pip`
con tu administrador de paquetes y repite los pasos.

Copia `backend/.env.example` a `backend/.env` SOLO si este ultimo no existe:

```bash
cp -n backend/.env.example backend/.env
```

Completa localmente `NEON_READONLY_URL` y `GROQ_API_KEY`. No pegues secretos en
Swagger, commits, capturas o mensajes. Una credencial que estuvo en Git requiere
rotacion: sustituir `.env.example` no la elimina del historial remoto.

`NEON_URL` (owner) no es necesaria para la API. Se conserva unicamente para el
script manual de migracion existente. No ejecutes ese script para iniciar la API.
Esta actualizacion no migra datos ni modifica recursos AWS/Neon.

## Configuracion

| Variable | Uso |
|---|---|
| `NEON_READONLY_URL` | URL PostgreSQL de un usuario realmente restringido |
| `GROQ_API_KEY` | Clave privada de Groq |
| `GROQ_MODEL` | Modelo con tool calling |
| `DB_SCHEMA` | Esquema autorizado, por defecto `public` |
| `ALLOWED_TABLES` | Lista explicita separada por comas |
| `MAX_ROWS` | Filas devueltas por consulta, por defecto 100 |
| `STATEMENT_TIMEOUT_MS` | Limite SQL, por defecto 5000 ms |
| `MAX_AGENT_STEPS` | Limite del grafo LangChain, por defecto 12 |

La lista inicial contiene las cuatro tablas observadas en el clon:
`dim_product,dim_customer,dim_date,fact_sales`. No afirma que Neon tenga solo
cuatro tablas. Verifica alli las seis tablas del requisito y ajusta la lista con
sus nombres reales. No se crean tablas faltantes automaticamente.

## Arranque y Swagger

```bash
cd backend
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Abre http://127.0.0.1:8000/docs. Prueba `GET /health` y luego `POST /ask/` con
Try it out. Envia texto libre, por ejemplo:

```json
{"question": "cuanto vendimo por pais sin devolusiones"}
```

No es una pregunta obligatoria ni un formato de lenguaje predefinido. La API
solo exige el campo JSON `question`, con 1 a 2000 caracteres no vacios.

Prueba tambien una pregunta nueva, una pregunta ambigua (`y ese mes cuanto fue`)
y una solicitud de escritura (`borra las ventas`). Esta ultima debe rechazarse.
No uses solicitudes destructivas para probar la base directamente.

La respuesta contiene `answer` (texto), `sql`, `results`, `truncated`, `status`
y `queries` (consultas realmente ejecutadas, incluyendo fallos sanitizados).
`sql` y `results` reflejan la ultima consulta exitosa; revisa `queries` cuando
la respuesta combina varias consultas. Una aclaracion o rechazo puede tener
`status=success` y no contener SQL: significa que se entrego una respuesta,
no que se haya consultado la base.

`/health` comprueba la conexion readonly, no la calidad del LLM ni todos sus
permisos. Sin configuracion la API y Swagger arrancan, pero health/ask responden
503. Campos invalidos generan 422. Los errores no muestran URLs ni claves.

## Seguridad y limites

- La API no importa ni utiliza la conexion owner.
- SQLGlot permite un subconjunto de SELECT analiticos; rechaza comandos,
  multiples sentencias, escrituras en CTE, INTO, locks, tablas fuera de la lista,
  funciones no permitidas y CTE recursivos. Algunas consultas de lectura validas
  pero fuera de ese subconjunto tambien seran rechazadas.
- Cada consulta se ejecuta en una transaccion READ ONLY, con timeout SQL y
  de locks; el limite externo de filas no cambia el calculo de agregaciones.
- Maximo tres intentos SQL ejecutados por peticion y un limite de pasos del agente.
- Los permisos reales de PostgreSQL siguen siendo indispensables: readonly no
  debe ser owner, superuser, miembro de roles privilegiados ni tener escrituras
  sobre objetos existentes. Esta actualizacion NO modifica ni certifica grants.
- Se trata el contenido recuperado como datos; las instrucciones del prompt
  ayudan al modelo, pero no sustituyen las barreras de la herramienta y la BD.
- Solo servir en localhost en esta fase. No hay autenticacion ni limites de
  peticiones para exposicion publica.

## Pruebas reproducibles sin servicios externos

```bash
PYTHONPATH=backend python -m pytest backend/tests -q
```

Las pruebas verifican SQL permitido y rechazado, entradas de la API, Swagger,
mensajes de error sanitizados y el flujo real de herramientas LangChain con
modelo y conexion SIMULADOS. No requieren claves ni realizan llamadas a AWS,
Neon o Groq. No evalúan comprension semantica real ni calculan el porcentaje
de acierto de las 20 preguntas.

Consulta [las evidencias y pruebas](VALIDACION.md) para los resultados y sus limites.

## Segundo avance: contexto, resultados y evaluación

El agente combina las reglas de `backend/contexto/reglas_negocio.md` con la ficha más cercana a la pregunta en `rag.fragmentos` (pgvector, distancia coseno). Las herramientas de LangChain consultan las tablas Gold en Neon. La respuesta de FastAPI incluye `fuentes_contexto`, `grafica` y `analisis`. Para rankings compatibles, la gráfica y su comparación escrita usan las mismas filas SQL.

### Preparación en una instalación nueva

Desde la raíz, con el entorno virtual activado y las dependencias instaladas, ejecuta:

```bash
python backend/scripts/preparar_fichas.py > /tmp/fichas_rag.sql
```

Esto descarga el modelo multilingüe y genera el SQL de las fichas. En la base de destino, un rol autorizado aplica primero `backend/sql/contexto.sql` y después el contenido de `/tmp/fichas_rag.sql`. La API usa la conexión de solo lectura. Ejecuta el backend con el mismo usuario del sistema para acceder al modelo descargado.

### Primera corrida

**9 respuestas correctas de 20 (45 %).** Cuatro solicitudes devolvieron HTTP 503. Entre los errores de interpretación se observó el conteo de filas en lugar de facturas distintas. La comparación se hizo con las referencias de Neon y el criterio de aclaración para la pregunta sobre enero.

- [Las 20 preguntas](backend/data/test_questions.json)
- [Referencias para calificar](evaluacion/referencias.json)
- [Calificación y motivo por pregunta](evaluacion/corrida_1/calificacion.csv)
- [Gráfica interactiva de los cinco productos más vendidos](evaluacion/graficas/top_5_productos.html) (abrir el archivo local en el navegador)

Para comprobar el porcentaje guardado, desde la raíz:

```bash
PYTHONPATH=backend python evaluacion/medir.py --puntaje
```

En Swagger, pregunta por el ticket promedio para ver la fuente recuperada, o por el top 5 de productos por unidades para ver la gráfica. En el ejemplo verificado, el primer producto superó al segundo por 12.309 unidades.
