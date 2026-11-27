from sqlalchemy import create_engine
from .config import settings

# Motor para el owner (migración, escritura)
engine = create_engine(
    settings.NEON_URL.replace("postgresql://", "postgresql+psycopg2://"),
    pool_pre_ping=True,
    connect_args={"sslmode": "require"}
)

# Motor para el agente SQL (solo lectura)
engine_readonly = create_engine(
    settings.NEON_READONLY_URL.replace("postgresql://", "postgresql+psycopg2://"),
    pool_pre_ping=True,
    connect_args={"sslmode": "require"}
)