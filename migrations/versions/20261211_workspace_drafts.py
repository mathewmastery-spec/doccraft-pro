"""Add account-owned persistent workspace drafts.

Revision ID: 20261211_workspace_drafts
Revises: 20261116_secure_account_auth
"""
from alembic import op
import sqlalchemy as sa

revision = "20261211_workspace_drafts"
down_revision = "20261116_secure_account_auth"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "workspace_drafts",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("workspace_key", sa.String(length=80), nullable=False, server_default="primary"),
        sa.Column("payload", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("user_id", "workspace_key", name="uq_workspace_draft_user_key"),
    )
    op.create_index("ix_workspace_drafts_user_id", "workspace_drafts", ["user_id"])


def downgrade():
    op.drop_index("ix_workspace_drafts_user_id", table_name="workspace_drafts")
    op.drop_table("workspace_drafts")
