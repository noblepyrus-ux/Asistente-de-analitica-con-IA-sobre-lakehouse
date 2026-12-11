"""Generacion automatica de graficas Plotly a partir de resultados SQL."""
from datetime import date, datetime
from decimal import Decimal
import plotly.graph_objects as go

NUMERIC_TYPES = (int, float, Decimal)

PRODUCT_COLS = ("description", "descripcion", "producto", "product_name")
QUANTITY_COLS = (
    "total_quantity", "total_qty", "unidades", "unidades_vendidas",
    "total_unidades", "units_sold", "total_units", "quantity",
)
TIME_COLS = ("mes", "month", "month_start", "fecha", "date", "periodo", "year_month", "year", "anio", "año")
CATEGORY_COLS = (
    "description", "descripcion", "producto", "product_name",
    "country", "pais", "país",
    "weekday", "dia_semana", "dia",
    "customer_id", "cliente", "invoice", "factura",
)
SKIP_METRIC_COLS = {"product_sk", "customer_sk", "date_sk", "customer_id", "year", "month", "day"}

METRIC_LABELS = {
    "unidades": "Unidades", "units": "Unidades", "quantity": "Unidades",
    "total_quantity": "Unidades", "units_sold": "Unidades", "total_units": "Unidades",
    "unidades_vendidas": "Unidades",
    "ventas": "Ventas (total_amount)", "sales": "Ventas (total_amount)",
    "total_amount": "Ventas (total_amount)", "ingreso": "Ingresos",
    "ingresos": "Ingresos", "ingreso_total": "Ingresos", "total_sales": "Ventas",
    "compras": "Compras (total_amount)", "importe": "Importe", "sum": "Total",
    "facturas": "Facturas únicas", "transacciones": "Transacciones (facturas)",
    "transaction_count": "Transacciones", "devoluciones": "Devoluciones",
    "precio": "Precio unitario promedio", "avg": "Promedio",
}

MESES_ES = {
    1: "Ene", 2: "Feb", 3: "Mar", 4: "Abr", 5: "May", 6: "Jun",
    7: "Jul", 8: "Ago", 9: "Sep", 10: "Oct", 11: "Nov", 12: "Dic",
}


def _es_numero(val) -> bool:
    return isinstance(val, NUMERIC_TYPES) and not isinstance(val, bool)


def _etiqueta_metrica(col: str) -> str:
    return METRIC_LABELS.get(col.lower(), col.replace("_", " ").capitalize())


def _detectar_metrica(filas: list[dict], excluir: set[str]) -> str | None:
    columnas = list(filas[0].keys())
    candidatas = [
        c for c in columnas
        if c not in excluir and c.lower() not in SKIP_METRIC_COLS
        and all(_es_numero(f.get(c)) for f in filas)
    ]
    if not candidatas:
        candidatas = [
            c for c in columnas
            if c not in excluir and all(_es_numero(f.get(c)) for f in filas)
        ]
    if not candidatas:
        return None
    for c in candidatas:
        if c.lower() in METRIC_LABELS:
            return c
    return candidatas[0]


def _construir_temporal(filas: list[dict]):
    cols_lower = {c.lower(): c for c in filas[0].keys()}
    if "year" in cols_lower and "month" in cols_lower:
        cy, cm = cols_lower["year"], cols_lower["month"]
        if all(_es_numero(f.get(cy)) and _es_numero(f.get(cm)) for f in filas):
            metrica = _detectar_metrica(filas, {cy, cm})
            if not metrica:
                return None
            ordenadas = sorted(filas, key=lambda r: (int(r[cy]), int(r[cm])))
            x = [f"{int(r[cy])}-{int(r[cm]):02d}" for r in ordenadas]
            y = [float(r[metrica]) for r in ordenadas]
            fig = go.Figure(go.Scatter(x=x, y=y, mode="lines+markers", line=dict(width=3)))
            fig.update_layout(
                title=f"Evolución de {_etiqueta_metrica(metrica).lower()}",
                xaxis_title="Periodo",
                yaxis_title=_etiqueta_metrica(metrica),
                template=None,
                meta={"chart_kind": "timeseries", "metric": metrica, "entity": "periodos"},
            )
            return fig.to_plotly_json()

    col_tiempo = next((cols_lower[k] for k in TIME_COLS if k in cols_lower), None)
    if not col_tiempo:
        col_tiempo = next(
            (c for c in filas[0].keys() if all(isinstance(f.get(c), (date, datetime)) for f in filas)),
            None,
        )
    if not col_tiempo:
        return None
    metrica = _detectar_metrica(filas, {col_tiempo})
    if not metrica:
        return None

    ordenadas = sorted(filas, key=lambda r: str(r[col_tiempo]) if not _es_numero(r[col_tiempo]) else float(r[col_tiempo]))
    valores_x = []
    for r in ordenadas:
        v = r[col_tiempo]
        if col_tiempo.lower() in ("month", "mes") and isinstance(v, int) and v in MESES_ES:
            valores_x.append(MESES_ES[v])
        elif isinstance(v, (date, datetime)):
            valores_x.append(v.strftime("%Y-%m-%d"))
        else:
            valores_x.append(str(v))
    valores_y = [float(r[metrica]) for r in ordenadas]

    es_anual = col_tiempo.lower() in ("year", "anio", "año")
    if es_anual:
        fig = go.Figure(go.Bar(x=valores_x, y=valores_y))
        titulo = f"{_etiqueta_metrica(metrica)} por año"
        eje_x = "Año"
    else:
        fig = go.Figure(go.Scatter(x=valores_x, y=valores_y, mode="lines+markers", line=dict(width=3)))
        titulo = f"Evolución de {_etiqueta_metrica(metrica).lower()}"
        eje_x = "Periodo"

    fig.update_layout(
        title=titulo,
        xaxis_title=eje_x,
        yaxis_title=_etiqueta_metrica(metrica),
        template=None,
        meta={"chart_kind": "timeseries", "metric": metrica, "entity": "años" if es_anual else "periodos"},
    )
    return fig.to_plotly_json()


def _construir_categorica(filas: list[dict]):
    cols_lower = {c.lower(): c for c in filas[0].keys()}
    col_cat = next((cols_lower[k] for k in CATEGORY_COLS if k in cols_lower), None)
    if not col_cat:
        col_cat = next(
            (c for c in filas[0].keys() if all(isinstance(f.get(c), str) for f in filas)),
            None,
        )
    if not col_cat:
        return None

    metrica = _detectar_metrica(filas, {col_cat})
    if not metrica:
        return None

    if col_cat.lower() in ("customer_id", "cliente"):
        etiquetas = [f"Cliente {f[col_cat]}" for f in filas]
        entidad = "clientes"
    elif col_cat.lower() in ("country", "pais", "país"):
        etiquetas = [str(f[col_cat]) for f in filas]
        entidad = "países"
    elif col_cat.lower() in ("weekday", "dia_semana", "dia"):
        etiquetas = [str(f[col_cat]) for f in filas]
        entidad = "días"
    elif col_cat.lower() in PRODUCT_COLS:
        etiquetas = [str(f[col_cat]) for f in filas]
        entidad = "productos"
    else:
        etiquetas = [str(f[col_cat]) for f in filas]
        entidad = "elementos"

    valores = [float(f[metrica]) for f in filas]
    etiqueta_metrica = _etiqueta_metrica(metrica)

    horizontal = len(filas) >= 4 or max(len(e) for e in etiquetas) > 12 or entidad == "productos"
    if horizontal:
        fig = go.Figure(go.Bar(x=valores, y=etiquetas, orientation="h"))
        fig.update_layout(
            title=f"{etiqueta_metrica} por {entidad[:-1] if entidad.endswith('s') and entidad != 'países' else ('país' if entidad == 'países' else col_cat)}",
            xaxis_title=etiqueta_metrica,
            yaxis=dict(autorange="reversed", automargin=True),
            template=None,
            meta={"chart_kind": "ranking", "metric": metrica, "entity": entidad},
        )
    else:
        fig = go.Figure(go.Bar(x=etiquetas, y=valores))
        fig.update_layout(
            title=f"{etiqueta_metrica} por {entidad}",
            xaxis_title=col_cat.replace("_", " ").capitalize(),
            yaxis_title=etiqueta_metrica,
            template=None,
            meta={"chart_kind": "ranking", "metric": metrica, "entity": entidad},
        )
    return fig.to_plotly_json()


def grafica_productos(filas):
    """Genera barras para resultados con nombres de productos y unidades."""
    if len(filas) < 2:
        return None
    nombre = next((campo for campo in PRODUCT_COLS if campo in filas[0]), None)
    cantidad = next((campo for campo in QUANTITY_COLS if campo in filas[0]), None)
    if not nombre or not cantidad:
        return None
    if not all(isinstance(f.get(nombre), str) and _es_numero(f.get(cantidad)) for f in filas):
        return None

    barras = go.Bar(
        x=[float(f[cantidad]) for f in filas],
        y=[f[nombre] for f in filas],
        orientation="h",
    )
    figura = go.Figure(barras)
    figura.update_layout(
        title="Unidades por producto",
        xaxis_title="Unidades",
        yaxis=dict(autorange="reversed", automargin=True),
        template=None,
        meta={"chart_kind": "ranking", "metric": cantidad, "entity": "productos"},
    )
    return figura.to_plotly_json()


def generar_grafica(filas):
    """Genera una grafica Plotly adecuada para series temporales o comparaciones categoricas."""
    if not filas or len(filas) < 2:
        return None
    graf_prod = grafica_productos(filas)
    if graf_prod is not None:
        return graf_prod
    graf_tiempo = _construir_temporal(filas)
    if graf_tiempo is not None:
        return graf_tiempo
    return _construir_categorica(filas)
