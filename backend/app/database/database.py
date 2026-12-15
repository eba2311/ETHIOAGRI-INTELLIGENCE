"""
Database Connection and Session Management

Handles PostgreSQL connection, session creation, and dependency injection.
"""

from typing import Generator
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import NullPool, QueuePool

from app.config import settings
from app.logging_config import get_logger

logger = get_logger(__name__)


# ==================== DATABASE ENGINE ====================

# Create database engine with appropriate pool configuration
_db_url = settings.database_url
_is_sqlite = "sqlite" in _db_url.lower()

if _is_sqlite:
    # SQLite — simple setup, no pool config needed
    engine = create_engine(
        _db_url,
        echo=settings.database_echo,
        connect_args={"check_same_thread": False},
    )
elif settings.is_testing:
    # Use NullPool for testing to avoid connection pool issues
    database_url = settings.test_database_url or _db_url
    engine = create_engine(
        database_url,
        echo=settings.database_echo,
        poolclass=NullPool,
    )
else:
    # Use QueuePool for production/development with connection pooling
    engine = create_engine(
        _db_url,
        echo=settings.database_echo,
        poolclass=QueuePool,
        pool_size=settings.database_pool_size,
        max_overflow=settings.database_max_overflow,
        pool_pre_ping=settings.database_pool_pre_ping,
        pool_recycle=3600,
        connect_args={
            "connect_timeout": 10,
            "options": "-c statement_timeout=30000",
        },
    )


# ==================== SESSION FACTORY ====================

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
    expire_on_commit=False,
)


# ==================== DATABASE EVENTS ====================

@event.listens_for(engine, "connect")
def set_sqlite_pragma(dbapi_connection, connection_record):
    """Set SQLite pragmas for better performance (if using SQLite)."""
    if "sqlite" in settings.database_url.lower():
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


@event.listens_for(engine, "engine_disposed")
def receive_engine_disposed(engine):
    """Log when engine is disposed."""
    logger.warning("Database engine disposed")


# ==================== DEPENDENCY INJECTION ====================

def get_db() -> Generator[Session, None, None]:
    """
    Get database session for dependency injection.

    Yields:
        Session: Database session instance

    Raises:
        Exception: If database connection fails
    """
    db = SessionLocal()
    try:
        yield db
    except Exception as e:
        logger.error(f"Database session error: {e}", exc_info=True)
        raise
    finally:
        db.close()


# ==================== DATABASE INITIALIZATION ====================

async def init_db():
    """
    Initialize database tables.

    This function should be called during application startup
    to ensure all tables are created.
    """
    try:
        from app.database.base import Base
        import app.models  # noqa: F401 — imports all models via __init__

        Base.metadata.create_all(bind=engine)
        if _is_sqlite:
            from sqlalchemy import inspect, text

            inspector = inspect(engine)
            existing_tables = set(inspector.get_table_names())
            for table_name, table in Base.metadata.tables.items():
                if table_name not in existing_tables:
                    continue
                existing_columns = {
                    column["name"]
                    for column in inspector.get_columns(table_name)
                }
                with engine.begin() as connection:
                    for column in table.columns:
                        if column.name in existing_columns:
                            continue
                        try:
                            dialect_type = column.type.compile(dialect=engine.dialect)
                            connection.execute(text(
                                f'ALTER TABLE "{table_name}" '
                                f'ADD COLUMN "{column.name}" {dialect_type}'
                            ))
                            logger.info(
                                "Added SQLite column %s.%s",
                                table_name,
                                column.name,
                            )
                        except Exception as column_error:
                            logger.warning(
                                "Could not add SQLite column %s.%s: %s",
                                table_name,
                                column.name,
                                column_error,
                            )
        logger.info("✅ Database tables initialized successfully")
    except Exception as e:
        logger.error(f"❌ Failed to initialize database: {e}", exc_info=True)
        raise


async def drop_db():
    """
    Drop all database tables.

    WARNING: This will delete all data! Only use in development/testing.
    """
    if settings.is_production:
        logger.error("❌ Cannot drop database in production!")
        raise PermissionError("Cannot drop database in production environment")

    try:
        from app.database.base import Base

        Base.metadata.drop_all(bind=engine)
        logger.warning("⚠️  All database tables dropped!")
    except Exception as e:
        logger.error(f"❌ Failed to drop database: {e}", exc_info=True)
        raise
