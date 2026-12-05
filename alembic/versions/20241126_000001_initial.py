"""Initial migration - create all core tables."""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
import uuid

# Revision identifiers, used by Alembic.
revision = "20241126_000001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Users table
    op.create_table(
        "users",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, default=uuid.uuid4),
        sa.Column("email", sa.String(255), nullable=False, unique=True),
        sa.Column("hashed_password", sa.String(255), nullable=False),
        sa.Column("is_active", sa.Boolean, nullable=False, server_default="true"),
        sa.Column("is_verified", sa.Boolean, nullable=False, server_default="false"),
        sa.Column("created_at", sa.DateTime, nullable=False, server_default=sa.text("NOW()")),
        sa.Column("updated_at", sa.DateTime, nullable=False, server_default=sa.text("NOW()")),
        sa.UniqueConstraint("email"),
    )

    # Services table
    op.create_table(
        "services",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, default=uuid.uuid4),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("domain", sa.String(255), nullable=False, unique=True),
        sa.Column("alternative_domains", sa.Text, nullable=True),
        sa.Column("category", sa.String(100), nullable=True),
        sa.Column("official_url", sa.String(500), nullable=True),
        sa.Column("deletion_url", sa.String(500), nullable=True),
        sa.Column("privacy_url", sa.String(500), nullable=True),
        sa.Column("unsubscribe_url", sa.String(500), nullable=True),
        sa.Column("created_at", sa.DateTime, nullable=False, server_default=sa.text("NOW()")),
        sa.Index("ix_services_domain", "domain"),
        sa.Index("ix_services_category", "category"),
    )

    # Gmail connections table
    op.create_table(
        "gmail_connections",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, default=uuid.uuid4),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("email_address", sa.String(255), nullable=False),
        sa.Column("access_token", sa.Text, nullable=False),
        sa.Column("refresh_token", sa.Text, nullable=False),
        sa.Column("token_expires_at", sa.DateTime, nullable=True),
        sa.Column("scopes", sa.Text, nullable=True),
        sa.Column("created_at", sa.DateTime, nullable=False, server_default=sa.text("NOW()")),
        sa.Column("updated_at", sa.DateTime, nullable=False, server_default=sa.text("NOW()")),
        sa.Index("ix_gmail_connections_user_id", "user_id"),
    )

    # Scans table
    op.create_table(
        "scans",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, default=uuid.uuid4),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("scan_type", sa.String(50), nullable=False, default="full_scan"),
        sa.Column("status", sa.String(20), nullable=False, default="pending", index=True),
        sa.Column("started_at", sa.DateTime, nullable=True),
        sa.Column("completed_at", sa.DateTime, nullable=True),
        sa.Column("results", postgresql.JSONB, nullable=True),
        sa.Column("error_message", sa.Text, nullable=True),
        sa.Index("ix_scans_user_id_status", "user_id", "status"),
    )

    # Discovered accounts table
    op.create_table(
        "discovered_accounts",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, default=uuid.uuid4),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("scan_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("scans.id", ondelete="CASCADE"), nullable=False),
        sa.Column("service_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("services.id", ondelete="SET NULL"), nullable=True),
        sa.Column("email", sa.String(255), nullable=False, index=True),
        sa.Column("domain", sa.String(255), nullable=True, index=True),
        sa.Column("category", sa.String(100), nullable=True, index=True),
        sa.Column("confidence", sa.Float, nullable=False, default=0.0),
        sa.Column("evidence_type", sa.String(100), nullable=True),
        sa.Column("account_status", sa.String(20), nullable=False, default="unknown"),
        sa.Column("cleanup_status", sa.String(20), nullable=False, default="not_started", index=True),
        sa.Column("detected_at", sa.DateTime, nullable=False, server_default=sa.text("NOW()")),
        sa.Index("ix_discovered_accounts_user_id_cleanup_status", "user_id", "cleanup_status"),
        sa.Index("ix_discovered_accounts_scan_id", "scan_id"),
        sa.Index("ix_discovered_accounts_confidence", "confidence"),
    )

    # Email senders table
    op.create_table(
        "email_senders",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, default=uuid.uuid4),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("scan_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("scans.id", ondelete="CASCADE"), nullable=True),
        sa.Column("sender_email", sa.String(255), nullable=False),
        sa.Column("sender_domain", sa.String(255), nullable=True),
        sa.Column("display_name", sa.String(255), nullable=True),
        sa.Column("category", sa.String(100), nullable=True),
        sa.Column("classification_confidence", sa.Float, nullable=False, default=0.0),
        sa.Column("first_detected_at", sa.DateTime, nullable=False, server_default=sa.text("NOW()")),
        sa.Column("last_detected_at", sa.DateTime, nullable=False, server_default=sa.text("NOW()")),
        sa.Column("message_count", sa.Integer, nullable=False, default=0),
        sa.Index("ix_email_senders_user_id", "user_id"),
        sa.Index("ix_email_senders_sender_domain", "sender_domain"),
    )

    # Cleanup activities table
    op.create_table(
        "cleanup_activities",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, default=uuid.uuid4),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("discovered_account_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("discovered_accounts.id", ondelete="CASCADE"), nullable=False),
        sa.Column("action", sa.String(50), nullable=False),
        sa.Column("status", sa.String(20), nullable=False, default="pending", index=True),
        sa.Column("notes", sa.Text, nullable=True),
        sa.Column("created_at", sa.DateTime, nullable=False, server_default=sa.text("NOW()")),
        sa.Column("updated_at", sa.DateTime, nullable=False, server_default=sa.text("NOW()")),
        sa.Index("ix_cleanup_activities_user_id_status", "user_id", "status"),
        sa.Index("ix_cleanup_activities_created_at", "created_at"),
    )


def downgrade() -> None:
    op.drop_table("cleanup_activities")
    op.drop_table("email_senders")
    op.drop_table("discovered_accounts")
    op.drop_table("scans")
    op.drop_table("gmail_connections")
    op.drop_table("services")
    op.drop_table("users")