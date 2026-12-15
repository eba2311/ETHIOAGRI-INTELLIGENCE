"""Initial schema

Creates the complete ETHIOAGRI INTELLIGENCE schema from the SQLAlchemy
metadata. This pragmatic baseline is intentionally generated from the models
(as opposed to hand-written DDL) so the migration always matches the ORM;
subsequent revisions should use ``alembic revision --autogenerate``.

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-01-01 00:00:00
"""

from alembic import op

revision = "0001_initial_schema"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    from app.database.base import Base
    import app.models  # noqa: F401  (ensure every model is registered)

    bind = op.get_bind()
    Base.metadata.create_all(bind=bind)


def downgrade() -> None:
    from app.database.base import Base
    import app.models  # noqa: F401

    bind = op.get_bind()
    Base.metadata.drop_all(bind=bind)
