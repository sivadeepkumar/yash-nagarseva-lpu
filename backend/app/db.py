from pathlib import Path

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from .config import settings

engine = create_engine(settings.database_url, pool_pre_ping=True, future=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

ALEMBIC_INI = Path(__file__).resolve().parents[1] / "alembic.ini"


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def alembic_config():
    from alembic.config import Config
    return Config(str(ALEMBIC_INI))


def init_db():
    """Bring the database schema up to date with Alembic migrations (idempotent).

    A database created by the first version (tables made with create_all, no alembic_version table)
    is stamped as the baseline first, then upgraded.
    """
    from alembic import command
    from . import models  # noqa: F401  (register tables)

    cfg = alembic_config()
    with engine.begin() as conn:
        conn.execute(text("SELECT pg_advisory_xact_lock(424242)"))  # one migrator at a time
        conn.execute(text("CREATE EXTENSION IF NOT EXISTS postgis"))
        tables = set(inspect(conn).get_table_names())
        cfg.attributes["connection"] = conn
        if "complaints" in tables and "alembic_version" not in tables:
            command.stamp(cfg, "0001_baseline")
        command.upgrade(cfg, "head")
