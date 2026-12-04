"""Subconjunto deliberadamente limitado de SQL analitico PostgreSQL."""
import sqlglot
from sqlglot import exp
from sqlglot.optimizer.scope import traverse_scope

class UnsafeSQL(ValueError):
    pass

# Cada nodo no incluido se rechaza: no COPY, INTO, locks, funciones tabla o comandos.
ALLOWED_NODES = set("""
select column identifier table tablealias var from join where and or not eq neq gt gte lt lte
in between is null boolean literal alias group order ordered limit offset distinct like ilike
star count sum avg min max coalesce nullif case if cast datatype datatypeparam
extract timestamptrunc datetrunc dateadd datesub interval currentdate currenttimestamp
lower upper length round abs concat substring trim
with cte subquery union intersect except exists paren neg add sub mul div mod
window rownumber rank denserank lag lead filter having tuple
""".split())

def validate_sql(sql: str, tables: list[str], schema: str = "public") -> str:
    if len(sql) > 12000:
        raise UnsafeSQL("Consulta demasiado larga")
    try:
        statements = sqlglot.parse(sql, read="postgres")
    except sqlglot.errors.ParseError as exc:
        raise UnsafeSQL("SQL no valido") from exc
    if len(statements) != 1 or statements[0] is None:
        raise UnsafeSQL("Solo se permite una consulta")
    tree = statements[0]
    if not isinstance(tree, (exp.Select, exp.Union, exp.Intersect, exp.Except)):
        raise UnsafeSQL("Solo se permiten consultas de lectura")
    for node in tree.walk():
        if node.key not in ALLOWED_NODES:
            raise UnsafeSQL("La consulta utiliza una operacion no autorizada")
        if isinstance(node, exp.DataType) and str(node.this).endswith("USERDEFINED"):
            raise UnsafeSQL("No se permiten conversiones a tipos personalizados")
        if isinstance(node, exp.With) and node.args.get("recursive"):
            raise UnsafeSQL("No se permiten consultas recursivas")
    physical_tables = []
    try:
        for scope in traverse_scope(tree):
            for source in scope.sources.values():
                if isinstance(source, exp.Table):
                    physical_tables.append(source)
    except Exception as exc:
        raise UnsafeSQL("No se pudo verificar el alcance de las tablas") from exc
    if not physical_tables:
        raise UnsafeSQL("La consulta debe leer tablas autorizadas")
    for table in physical_tables:
        if (table.name not in tables or table.catalog or
                (table.db and table.db != schema)):
            raise UnsafeSQL("Tabla o esquema no autorizado")
        # Resolver todas las tablas fisicas al esquema permitido.
        table.set("db", exp.to_identifier(schema))
    return tree.sql(dialect="postgres")
