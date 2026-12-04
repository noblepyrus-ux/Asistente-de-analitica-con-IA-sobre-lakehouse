import pytest
from app.sql_security import validate_sql, UnsafeSQL

TABLES = ["fact_sales", "dim_product", "dim_customer", "dim_date"]

@pytest.mark.parametrize("sql", [
    "SELECT SUM(total_amount) FROM fact_sales WHERE is_return = false",
    "SELECT p.description, SUM(f.quantity) FROM fact_sales f JOIN dim_product p ON p.product_sk=f.product_sk GROUP BY p.description ORDER BY SUM(f.quantity) DESC LIMIT 5",
    "WITH totals AS (SELECT product_sk, SUM(quantity) AS qty FROM fact_sales GROUP BY product_sk) SELECT * FROM totals",
    "SELECT EXTRACT(YEAR FROM d.date), SUM(f.total_amount) FROM fact_sales f JOIN dim_date d ON f.date_sk=d.date_sk GROUP BY EXTRACT(YEAR FROM d.date)",
    "SELECT DATE_TRUNC('month', d.date), COUNT(DISTINCT f.invoice) FROM fact_sales f JOIN dim_date d ON f.date_sk=d.date_sk GROUP BY DATE_TRUNC('month', d.date)",
    "SELECT * FROM fact_sales WHERE total_amount > (SELECT AVG(total_amount) FROM fact_sales)",
    "SELECT SUM(total_amount) FROM public.fact_sales;",
    "SELECT COUNT(*) FROM fact_sales WHERE invoice='DELETE is only text'",
])
def test_allows_analytics(sql):
    assert "public." in validate_sql(sql, TABLES)

@pytest.mark.parametrize("sql", [
    "DELETE FROM fact_sales", "DROP TABLE fact_sales",
    "SELECT * FROM fact_sales; DELETE FROM fact_sales",
    "WITH changed AS (DELETE FROM fact_sales RETURNING *) SELECT * FROM changed",
    "SELECT * INTO backup FROM fact_sales", "SELECT * FROM fact_sales FOR UPDATE",
    "SELECT pg_sleep(10) FROM fact_sales", "SELECT pg_read_file('/etc/passwd') FROM fact_sales",
    "SELECT set_config('transaction_read_only','off',false) FROM fact_sales",
    "SELECT * FROM pg_catalog.pg_authid", "SELECT * FROM other.fact_sales",
    "SELECT * FROM otherdb.public.fact_sales", "SELECT * FROM generate_series(1,100)",
    "WITH fact_sales AS (SELECT * FROM secret) SELECT * FROM fact_sales",
    "SELECT * FROM fact_sales f JOIN secret s ON true",
    "WITH RECURSIVE t AS (SELECT * FROM fact_sales UNION ALL SELECT * FROM t) SELECT * FROM t",
    "COPY fact_sales TO PROGRAM 'id'", "SELECT 1", "", "SELECT * FROM fact_sales; SELECT 2",
    "SELECT invoice::custom_type FROM fact_sales",
    "SELECT dblink('secret', 'SELECT 1') FROM fact_sales",
])
def test_rejects_unapproved_sql(sql):
    with pytest.raises(UnsafeSQL):
        validate_sql(sql, TABLES)
