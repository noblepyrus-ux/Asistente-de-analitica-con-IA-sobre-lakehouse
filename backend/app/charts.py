from decimal import Decimal

import plotly.graph_objects as go


def grafica_productos(filas):
    """Genera barras para resultados con nombres de productos y unidades."""
    if len(filas) < 2:
        return None
    nombres = ("description", "descripcion", "producto", "product_name")
    cantidades = ("total_quantity", "total_qty", "unidades", "unidades_vendidas",
                  "total_unidades", "units_sold", "total_units", "quantity")
    nombre = next((campo for campo in nombres if campo in filas[0]), None)
    cantidad = next((campo for campo in cantidades if campo in filas[0]), None)
    if not nombre or not cantidad:
        return None
    if not all(isinstance(f.get(nombre), str) and
               isinstance(f.get(cantidad), (int, float, Decimal)) for f in filas):
        return None

    barras = go.Bar(x=[float(f[cantidad]) for f in filas],
                    y=[f[nombre] for f in filas], orientation="h")
    figura = go.Figure(barras)
    figura.update_layout(title="Unidades por producto", xaxis_title="Unidades",
                         yaxis=dict(autorange="reversed", automargin=True),
                         template=None)
    return figura.to_plotly_json()
