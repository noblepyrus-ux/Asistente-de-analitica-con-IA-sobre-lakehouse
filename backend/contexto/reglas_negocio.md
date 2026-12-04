# Reglas de negocio de Lakehouse IA

- Ventas sin devoluciones: sumar total_amount de fact_sales tomando
  únicamente las filas donde is_return = false.
- Productos más vendidos: sumar quantity por producto, excluyendo
  devoluciones. Identificar cada producto por product_sk, mostrar su
  descripción y ordenar de mayor a menor por unidades vendidas.
