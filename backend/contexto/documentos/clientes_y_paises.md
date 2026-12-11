# Clientes y análisis por país

En la dimensión `dim_customer`, un mismo cliente (`customer_id`) puede estar asociado a múltiples claves subrogadas (`customer_sk`), una por cada país donde ha comprado.

- Para contar clientes únicos, usar siempre `COUNT(DISTINCT c.customer_id)` uniendo `fact_sales` con `dim_customer` por `customer_sk`, nunca `COUNT(DISTINCT f.customer_sk)`.
- Para identificar los clientes que más han comprado, agrupar por `c.customer_id`, sumar `f.total_amount` excluyendo devoluciones (`f.is_return = false`) y ordenar de mayor a menor.
- Para consultas por país (ingresos, unidades o países con más de N transacciones), agrupar por `c.country` y usar `COUNT(DISTINCT f.invoice)` para transacciones junto con `HAVING COUNT(DISTINCT f.invoice) > N`.
