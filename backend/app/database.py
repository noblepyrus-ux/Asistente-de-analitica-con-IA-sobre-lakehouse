"""La API usa exclusivamente la URL readonly. La migracion conserva su propio script."""
from functools import lru_cache
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from .config import get_settings

@lru_cache
def get_engine():
    settings = get_settings()
    url = make_url(settings.NEON_READONLY_URL.get_secret_value())
    if url.get_backend_name() != "postgresql":
        raise ValueError("Se requiere PostgreSQL")
    return create_engine(
        url.set(drivername="postgresql+psycopg2"),
        pool_pre_ping=True, pool_size=3, max_overflow=2,
        connect_args={"sslmode": "require", "connect_timeout": 10},
    )

def readonly_connection():
    """Context manager de transaccion con limites locales."""
    return get_engine().begin()

def configure_transaction(conn):
    settings = get_settings()
    conn.execute(text("SET TRANSACTION READ ONLY"))
    conn.execute(text("SELECT set_config('statement_timeout', :timeout, true)"),
                 {"timeout": str(settings.STATEMENT_TIMEOUT_MS)})
    conn.execute(text("SELECT set_config('lock_timeout', '1000', true)"))
    conn.execute(text("SELECT set_config('search_path', :schema, true)"),
                 {"schema": settings.DB_SCHEMA + ",pg_catalog"})
