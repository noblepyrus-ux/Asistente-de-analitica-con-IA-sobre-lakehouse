from datetime import date
from decimal import Decimal
from app.charts import generar_grafica, grafica_productos
from app.analysis import analizar_productos, analizar_resultados


def test_grafica_y_analisis_productos_compatibilidad():
    filas = [
        {"description": "SET DE BOLIGRAFOS PREMIUM", "units_sold": 200},
        {"description": "AGENDA PLANIFICADORA 2026", "units_sold": 150},
    ]
    grafica = grafica_productos(filas)
    assert grafica is not None
    assert grafica["data"][0]["type"] == "bar"
    assert grafica["data"][0]["orientation"] == "h"
    texto = analizar_productos(grafica)
    assert "SET DE BOLIGRAFOS PREMIUM" in texto
    assert "50 unidades" in texto


def test_generar_grafica_serie_temporal_meses():
    filas = [
        {"month": 1, "sales": Decimal("1000.50")},
        {"month": 2, "sales": Decimal("1250.50")},
        {"month": 3, "sales": Decimal("1100.00")},
    ]
    grafica = generar_grafica(filas)
    assert grafica is not None
    assert grafica["data"][0]["type"] == "scatter"
    assert grafica["data"][0]["x"] == ["Ene", "Feb", "Mar"]
    analisis = analizar_resultados(grafica)
    assert "3 periodos" in analisis
    assert "Feb" in analisis
    assert "incremento" in analisis


def test_generar_grafica_por_anio():
    filas = [
        {"year": 2024, "ingreso_total": Decimal("1000")},
        {"year": 2025, "ingreso_total": Decimal("2500")},
    ]
    grafica = generar_grafica(filas)
    assert grafica is not None
    assert grafica["data"][0]["type"] == "bar"
    analisis = analizar_resultados(grafica)
    assert "2025" in analisis
    assert "2 años" in analisis


def test_generar_grafica_paises_y_clientes():
    filas_paises = [
        {"country": "Ecuador", "facturas": 716483},
        {"country": "México", "facturas": 716404},
        {"country": "España", "facturas": 715893},
    ]
    grafica = generar_grafica(filas_paises)
    assert grafica is not None
    assert grafica["data"][0]["type"] == "bar"
    analisis = analizar_resultados(grafica)
    assert "Ecuador" in analisis
    assert "países" in analisis

    filas_clientes = [
        {"customer_id": 5876, "compras": Decimal("494619.82")},
        {"customer_id": 8968, "compras": Decimal("488528.78")},
        {"customer_id": 10933, "compras": Decimal("481170.72")},
    ]
    graf_cli = generar_grafica(filas_clientes)
    assert graf_cli is not None
    assert graf_cli["data"][0]["y"] == ["Cliente 5876", "Cliente 8968", "Cliente 10933"]
    analisis_cli = analizar_resultados(graf_cli)
    assert "Cliente 5876" in analisis_cli
    assert "clientes" in analisis_cli


def test_generar_grafica_fechas_date():
    filas = [
        {"mes": date(2026, 1, 1), "sum": Decimal("100")},
        {"mes": date(2026, 2, 1), "sum": Decimal("200")},
    ]
    grafica = generar_grafica(filas)
    assert grafica is not None
    assert grafica["data"][0]["x"] == ["2026-01-01", "2026-02-01"]

    filas_alias = [
        {"inicio_periodo": date(2026, 1, 1), "ventas": Decimal("100")},
        {"inicio_periodo": date(2026, 2, 1), "ventas": Decimal("200")},
    ]
    graf_alias = generar_grafica(filas_alias)
    assert graf_alias is not None
    assert graf_alias["data"][0]["type"] == "scatter"


def test_no_genera_grafica_con_una_sola_fila():
    assert generar_grafica([{"total": 100}]) is None
    assert analizar_resultados(None, "Respuesta unica") == "Respuesta unica"
