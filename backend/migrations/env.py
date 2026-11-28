from alembic import context

from app.config import settings
from app.db import Base, engine
from app import models  # noqa: F401  (register tables for autogenerate)

target_metadata = Base.metadata


def run_migrations_online():
    connectable = context.config.attributes.get("connection") or engine
    if hasattr(connectable, "connect") and not hasattr(connectable, "execute"):
        with connectable.connect() as conn:
            _run(conn)
            conn.commit()
    else:
        _run(connectable)


def _run(conn):
    context.configure(connection=conn, target_metadata=target_metadata, compare_type=True,
                      include_object=lambda obj, name, type_, *a: not (type_ == "table" and name == "spatial_ref_sys"))
    with context.begin_transaction():
        context.run_migrations()


if context.is_offline_mode():
    context.configure(url=settings.database_url, target_metadata=target_metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()
else:
    run_migrations_online()
