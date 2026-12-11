# Devoluciones, facturas y transacciones

Una fila en `fact_sales` corresponde a una línea de detalle de una factura, no a una transacción independiente.
Por ello, el número de transacciones, facturas únicas o devoluciones debe calcularse con `COUNT(DISTINCT invoice)`.

- Total de devoluciones: `COUNT(DISTINCT invoice)` filtrando `is_return = true`.
- Porcentaje de devoluciones sobre ventas/transacciones:
  `ROUND(100.0 * COUNT(DISTINCT invoice) FILTER (WHERE is_return = true) / NULLIF(COUNT(DISTINCT invoice), 0), 2)`.
- Total de facturas únicas en la base de datos: `COUNT(DISTINCT invoice)` sobre `fact_sales` (sin pedir aclaración).
- Venta o factura más grande registrada: agrupar por `invoice` con `is_return = false`, calcular `SUM(total_amount) AS importe` y ordenar descendentemente con `LIMIT 1`.
