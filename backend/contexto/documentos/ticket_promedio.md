# Ticket promedio por factura

El ticket promedio indica cuánto se vende, en promedio, por factura.
Una factura puede tener varias líneas de productos.

Para calcularlo, se toman las filas de fact_sales donde is_return = false.
Se suma total_amount y se divide entre la cantidad de facturas distintas
identificadas por invoice. Si no hay facturas elegibles, el promedio
no se puede calcular.
