"""SQLAlchemy ORM database engine, session factory, and base model."""

from collections.abc import Generator

from sqlalchemy import create_engine, event, inspect, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import settings


def _build_engine() -> Engine:
    url = settings.DATABASE_URL
    connect_args = {"check_same_thread": False} if url.startswith("sqlite") else {}
    return create_engine(
        url,
        connect_args=connect_args,
        pool_pre_ping=True,
        future=True,
    )


engine = _build_engine()


@event.listens_for(Engine, "connect")
def _enable_sqlite_foreign_keys(dbapi_connection, _connection_record) -> None:
    """Ensure SQLite enforces foreign key constraints and ON DELETE CASCADE."""
    if settings.DATABASE_URL.startswith("sqlite"):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
    class_=Session,
)


class Base(DeclarativeBase):
    """Declarative base for all ORM models."""


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency yielding a database session per request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def _ensure_sqlite_columns() -> None:
    """Safely add new columns to existing SQLite tables without dropping data."""
    if not settings.DATABASE_URL.startswith("sqlite"):
        return
    inspector = inspect(engine)
    if "users" not in inspector.get_table_names():
        return
    existing = {col["name"] for col in inspector.get_columns("users")}
    alter_statements = []
    if "purchased_input_tokens" not in existing:
        alter_statements.append(
            "ALTER TABLE users ADD COLUMN purchased_input_tokens INTEGER NOT NULL DEFAULT 0"
        )
    if "purchased_output_tokens" not in existing:
        alter_statements.append(
            "ALTER TABLE users ADD COLUMN purchased_output_tokens INTEGER NOT NULL DEFAULT 0"
        )
    if alter_statements:
        with engine.begin() as conn:
            for stmt in alter_statements:
                conn.execute(text(stmt))


def init_db() -> None:
    """Create all registered database tables and apply lightweight schema upgrades."""
    import app.models.entities  # noqa: F401

    Base.metadata.create_all(bind=engine)
    _ensure_sqlite_columns()
