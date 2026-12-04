# Reglas de negocio de Lakehouse IA

- Ventas sin devoluciones: sumar total_amount de fact_sales tomando
  únicamente las filas donde is_return = false.
- Productos más vendidos: sumar quantity por producto, excluyendo
  devoluciones. Identificar cada producto por product_sk, mostrar su
  descripción y ordenar de mayor a menor por unidades vendidas.
- Una pregunta abreviada sigue siendo una pregunta válida. "Unidades" pide
  SUM(quantity). Para un producto concreto, filtra por su product_sk.
- Si el usuario escribe un nombre parcial o con errores, busca candidatos
  en dim_product por fragmentos distintivos usando ILIKE. Por ejemplo,
  "agend" coincide con "AGENDA" y "RGB" puede identificar un teclado.
  Si quedan varios candidatos plausibles, muestra las opciones y pregunta.
  Nunca inventes claves ni interpretes un nombre no encontrado como cero ventas.
- Para comparar dos productos por unidades, identifica ambos en una sola
  búsqueda del catálogo. Suma quantity por clave en una consulta filtrada
  a ambos productos. Indica cada total, el mayor y la diferencia absoluta.
- "Cuánto paga por factura en promedio" significa ticket promedio. Calcula
  SUM(total_amount)::numeric / NULLIF(COUNT(DISTINCT invoice), 0) sobre
  fact_sales con is_return = false cuando se excluyen devoluciones.
  Redondea el resultado final a dos decimales. El denominador es el número
  de facturas distintas, aunque la pregunta mencione al cliente.
