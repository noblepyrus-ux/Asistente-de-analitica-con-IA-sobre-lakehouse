# Productos más vendidos por unidades

Para identificar los productos más vendidos, se suman las unidades
de cada producto usando quantity en fact_sales. Se excluyen las
devoluciones con is_return = false.

Cada producto se identifica por product_sk. Su nombre se obtiene de
dim_product.description. Para responder un top 5, se ordenan los
productos de mayor a menor por unidades y se toman los cinco primeros.
