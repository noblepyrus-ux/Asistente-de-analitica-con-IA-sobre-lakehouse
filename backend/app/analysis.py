"""Analisis escrito determinista basado en los datos devueltos por SQL."""


def formato_unidades(valor):
    return format(valor, ",.0f").replace(",", ".")


def formato_valor(valor, es_entero=False):
    if es_entero or abs(valor - round(valor)) < 1e-6:
        return format(round(valor), ",d").replace(",", ".")
    texto = f"{valor:,.2f}"
    return texto.replace(",", "X").replace(".", ",").replace("X", ".")


def _unidad_metrica(metric_name: str) -> str:
    m = (metric_name or "").lower()
    if m in ("unidades", "units", "quantity", "total_quantity", "units_sold", "total_units", "unidades_vendidas"):
        return "unidades"
    if m in ("facturas", "transacciones", "transaction_count", "devoluciones"):
        return "facturas"
    if m in ("ventas", "sales", "total_amount", "ingreso", "ingresos", "ingreso_total", "total_sales", "compras", "importe", "sum"):
        return "de importe total"
    if "precio" in m or "avg" in m:
        return "de precio promedio"
    return ""


def analizar_productos(grafica):
    """Mantiene compatibilidad para el analisis de barras de productos."""
    serie = grafica["data"][0]
    orden = sorted(zip(serie["x"], serie["y"]), key=lambda par: par[0], reverse=True)
    mayor, primero = orden[0]
    segundo_valor, segundo = orden[1]
    inicio = f"Entre los {len(orden)} productos mostrados, "
    if mayor == segundo_valor:
        lideres = ", ".join(nombre for valor, nombre in orden if valor == mayor)
        return inicio + f"{lideres} comparten el primer lugar con {formato_unidades(mayor)} unidades cada uno."
    return (
        inicio
        + f"{primero} encabeza la lista con {formato_unidades(mayor)} unidades. "
        + f"Supera a {segundo} por {formato_unidades(mayor - segundo_valor)} unidades."
    )


def analizar_resultados(grafica, fallback_answer=""):
    """Genera un analisis escrito coherente con la grafica generada."""
    if not grafica or not grafica.get("data"):
        return fallback_answer

    layout = grafica.get("layout") or {}
    meta = layout.get("meta") or {}
    kind = meta.get("chart_kind", "ranking")
    metric = meta.get("metric", "")
    entity = meta.get("entity", "elementos")
    unidad = _unidad_metrica(metric)

    serie = grafica["data"][0]
    if kind == "ranking" and serie.get("orientation") == "h" and entity == "productos" and unidad == "unidades":
        return analizar_productos(grafica)

    if serie.get("orientation") == "h":
        valores = [float(v) for v in serie.get("x", [])]
        etiquetas = [str(e) for e in serie.get("y", [])]
    else:
        etiquetas = [str(e) for e in serie.get("x", [])]
        valores = [float(v) for v in serie.get("y", [])]

    if len(valores) < 2 or len(valores) != len(etiquetas):
        return fallback_answer

    sufijo = f" {unidad}" if unidad else ""

    if kind == "timeseries":
        pares = list(zip(etiquetas, valores))
        max_etq, max_val = max(pares, key=lambda p: p[1])
        min_etq, min_val = min(pares, key=lambda p: p[1])
        primero_etq, primero_val = pares[0]
        ultimo_etq, ultimo_val = pares[-1]
        promedio = sum(valores) / len(valores)
        total = sum(valores)
        var_pct = ((ultimo_val - primero_val) / primero_val * 100.0) if primero_val else 0.0
        tendencia = "un incremento" if var_pct > 0 else ("una disminución" if var_pct < 0 else "estabilidad")
        return (
            f"En los {len(pares)} {entity} analizados, el total acumulado asciende a "
            f"{formato_valor(total)}{sufijo} (promedio de {formato_valor(promedio)} por periodo). "
            f"El punto máximo se registró en {max_etq} ({formato_valor(max_val)}{sufijo}) y el mínimo en "
            f"{min_etq} ({formato_valor(min_val)}{sufijo}). Entre {primero_etq} y {ultimo_etq} se observa "
            f"{tendencia} de {abs(var_pct):.2f}%."
        )

    orden = sorted(zip(valores, etiquetas), key=lambda par: par[0], reverse=True)
    mayor, primero = orden[0]
    segundo_val, segundo = orden[1]
    menor_val, ultimo = orden[-1]
    total = sum(v for v in valores if v > 0)
    inicio = f"Entre los {len(orden)} {entity} mostrados, "
    if mayor == segundo_val:
        lideres = ", ".join(nombre for val, nombre in orden if val == mayor)
        return inicio + f"{lideres} comparten el primer lugar con {formato_valor(mayor)}{sufijo} cada uno."

    diff = mayor - segundo_val
    participacion = f" ({mayor / total * 100:.1f}% del total mostrado)" if total > 0 else ""
    detalle_cierre = (
        f" El menor registro corresponde a {ultimo} con {formato_valor(menor_val)}{sufijo}."
        if len(orden) > 2
        else ""
    )
    return (
        inicio
        + f"{primero} encabeza la lista con {formato_valor(mayor)}{sufijo}{participacion}. "
        + f"Supera a {segundo} por {formato_valor(diff)}{sufijo}."
        + detalle_cierre
    )
