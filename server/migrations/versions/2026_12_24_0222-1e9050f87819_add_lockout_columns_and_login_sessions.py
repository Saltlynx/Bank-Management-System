"""add lockout columns and login sessions

Revision ID: 1e9050f87819
Revises: e4390d33d70b
Create Date: 2026-12-24 02:22:23.867957

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "1e9050f87819"
down_revision: Union[str, Sequence[str], None] = "e4390d33d70b"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""

    # Create login sessions table.
    op.create_table(
        "login_sessions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("refresh_jti", sa.String(length=32), nullable=False),
        sa.Column("user_agent", sa.String(length=255), nullable=False),
        sa.Column("ip_address", sa.String(length=45), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("clock_timestamp()"),
            nullable=False,
        ),
        sa.Column(
            "last_used_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("clock_timestamp()"),
            nullable=False,
        ),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
    )

    # Create index on user_id.
    op.create_index(
        op.f("ix_login_sessions_user_id"),
        "login_sessions",
        ["user_id"],
        unique=False,
    )

    # Add account lockout columns to users.
    op.add_column(
        "users",
        sa.Column(
            "failed_login_count",
            sa.Integer(),
            server_default="0",
            nullable=False,
        ),
    )

    op.add_column(
        "users",
        sa.Column(
            "locked_until",
            sa.DateTime(timezone=True),
            nullable=True,
        ),
    )


def downgrade() -> None:
    """Downgrade schema."""

    # Remove account lockout columns.
    op.drop_column("users", "locked_until")
    op.drop_column("users", "failed_login_count")

    # Remove login sessions table and index.
    op.drop_index(
        op.f("ix_login_sessions_user_id"),
        table_name="login_sessions",
    )
    op.drop_table("login_sessions")

