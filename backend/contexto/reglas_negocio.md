# Reglas de negocio de Lakehouse IA

- Ventas sin devoluciones: sumar total_amount de fact_sales tomando
  unicamente las filas donde is_return = false.
- Productos mas vendidos: sumar quantity por producto, excluyendo
  devoluciones. Identificar cada producto por product_sk, mostrar su
  descripcion y ordenar de mayor a menor por unidades vendidas.
- Transacciones, facturas y devoluciones: una fila de fact_sales representa una
  linea de producto, no una factura completa. Para contar transacciones, facturas
  unicas o devoluciones usa SIEMPRE COUNT(DISTINCT invoice) en lugar de COUNT(*).
  Para devoluciones filtra is_return = true; para ventas excluye con is_return = false.
- Porcentaje de devoluciones: calcular sobre facturas distintas mediante
  ROUND(100.0 * COUNT(DISTINCT invoice) FILTER (WHERE is_return = true) /
  NULLIF(COUNT(DISTINCT invoice), 0), 2).
- Venta mas grande registrada: agrupar por invoice (con is_return = false),
  sumar total_amount por factura y ordenar descendentemente (LIMIT 1).
- Clientes en dim_customer: un mismo customer_id puede aparecer en varias filas
  con distintos customer_sk (por ejemplo, por pais). Para contar clientes unicos
  o rankear los clientes que mas compran usa SIEMPRE c.customer_id
  (COUNT(DISTINCT c.customer_id) o GROUP BY c.customer_id), nunca customer_sk.
- Periodos calendario relativos a CURRENT_DATE (no ventanas moviles):
  * "Este ano": d.date >= date_trunc('year', CURRENT_DATE) AND d.date < date_trunc('year', CURRENT_DATE) + interval '1 year'.
  * "Ultimo ano" / "ano pasado": d.date >= date_trunc('year', CURRENT_DATE) - interval '1 year' AND d.date < date_trunc('year', CURRENT_DATE).
  * "Ultimo mes": d.date >= date_trunc('month', CURRENT_DATE) - interval '1 month' AND d.date < date_trunc('month', CURRENT_DATE).
  * "Ultimo trimestre": d.date >= date_trunc('quarter', CURRENT_DATE) - interval '3 months' AND d.date < date_trunc('quarter', CURRENT_DATE).
- Preguntas directas vs ambiguas: si preguntan "¿Cuantas facturas unicas hay en la base de datos?"
  o un total global sin mencionar exclusiones, calcula COUNT(DISTINCT invoice) sobre fact_sales
  directamente sin pedir aclaracion. Solo pide aclaracion si falta un parametro indispensable
  (por ejemplo, "mes de enero" sin indicar el ano, porque hay datos de varios anos).
- Una pregunta abreviada sigue siendo una pregunta valida. "Unidades" pide
  SUM(quantity). Para un producto concreto, filtra por su product_sk.
- Si el usuario escribe un nombre parcial o con errores, busca candidatos
  en dim_product por fragmentos distintivos usando ILIKE. Por ejemplo,
  "agend" coincide con "AGENDA" y "RGB" puede identificar un teclado.
  Si quedan varios candidatos plausibles, muestra las opciones y pregunta.
  Nunca inventes claves ni interpretes un nombre no encontrado como cero ventas.
- Para comparar dos productos por unidades, identifica ambos en una sola
  busqueda del catalogo. Suma quantity por clave en una consulta filtrada
  a ambos productos. Indica cada total, el mayor y la diferencia absoluta.
- "Cuanto paga por factura en promedio" o "promedio de venta por transaccion"
  significa ticket promedio. Calcula
  ROUND(SUM(total_amount)::numeric / NULLIF(COUNT(DISTINCT invoice), 0), 2)
  sobre fact_sales con is_return = false cuando se excluyen devoluciones.
  El denominador es el numero de facturas distintas, aunque la pregunta mencione al cliente.
