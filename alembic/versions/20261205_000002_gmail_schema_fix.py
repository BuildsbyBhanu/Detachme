"""Fix gmail_connections schema mismatch and add user privacy settings.

Forward-only-safe migration:
- gmail_connections: the initial migration created (email_address, access_token,
  refresh_token, token_expires_at, scopes) but the SQLAlchemy model uses
  (google_email, encrypted_credentials, connected_at, last_used_at). This
  migration reconciles the table to match the model, preserving any existing
  rows (email_address -> google_email; old tokens are dropped because they were
  stored in plain text and must be re-obtained through OAuth).
- users: add privacy_settings (JSON) for the /privacy/settings contract.
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "20261205_000002"
down_revision = "20241126_000001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    conn = op.get_bind()
    inspector = sa.inspect(conn)
    gmail_cols = {c["name"] for c in inspector.get_columns("gmail_connections")}

    # --- gmail_connections ---
    if "google_email" not in gmail_cols:
        op.add_column(
            "gmail_connections",
            sa.Column("google_email", sa.String(255), nullable=True),
        )
        op.create_index("ix_gmail_connections_google_email", "gmail_connections", ["google_email"])

    if "encrypted_credentials" not in gmail_cols:
        op.add_column(
            "gmail_connections",
            sa.Column("encrypted_credentials", sa.String(2000), nullable=True),
        )

    if "connected_at" not in gmail_cols:
        op.add_column(
            "gmail_connections",
            sa.Column("connected_at", sa.DateTime, nullable=False, server_default=sa.text("NOW()")),
        )

    if "last_used_at" not in gmail_cols:
        op.add_column("gmail_connections", sa.Column("last_used_at", sa.DateTime, nullable=True))

    # Preserve the email address from the old schema, then drop the
    # plain-text token columns.
    if "email_address" in gmail_cols:
        op.execute("UPDATE gmail_connections SET google_email = email_address WHERE google_email IS NULL")
        op.drop_column("gmail_connections", "email_address")

    for col in ("access_token", "refresh_token", "token_expires_at", "scopes"):
        if col in gmail_cols:
            op.drop_column("gmail_connections", col)

    if "created_at" not in gmail_cols:
        op.add_column(
            "gmail_connections",
            sa.Column("created_at", sa.DateTime, nullable=False, server_default=sa.text("NOW()")),
        )
    if "updated_at" not in gmail_cols:
        op.add_column(
            "gmail_connections",
            sa.Column("updated_at", sa.DateTime, nullable=False, server_default=sa.text("NOW()")),
        )

    # --- users ---
    user_cols = {c["name"] for c in inspector.get_columns("users")}
    if "privacy_settings" not in user_cols:
        op.add_column("users", sa.Column("privacy_settings", postgresql.JSONB, nullable=True))


def downgrade() -> None:
    conn = op.get_bind()
    inspector = sa.inspect(conn)
    user_cols = {c["name"] for c in inspector.get_columns("users")}
    if "privacy_settings" in user_cols:
        op.drop_column("users", "privacy_settings")

    gmail_cols = {c["name"] for c in inspector.get_columns("gmail_connections")}
    # Restore the pre-migration shape (tokens are NOT restored - they were
    # dropped for security reasons and cannot be recovered).
    for col, coldef in (
        ("email_address", sa.Column("email_address", sa.String(255), nullable=False, server_default="")),
        ("access_token", sa.Column("access_token", sa.Text, nullable=False, server_default="")),
        ("refresh_token", sa.Column("refresh_token", sa.Text, nullable=False, server_default="")),
        ("token_expires_at", sa.Column("token_expires_at", sa.DateTime, nullable=True)),
        ("scopes", sa.Column("scopes", sa.Text, nullable=True)),
        ("updated_at", sa.Column("updated_at", sa.DateTime, nullable=False, server_default=sa.text("NOW()"))),
    ):
        if col not in gmail_cols:
            op.add_column("gmail_connections", coldef)

    if "email_address" in {c["name"] for c in sa.inspect(conn).get_columns("gmail_connections")}:
        op.execute("UPDATE gmail_connections SET email_address = COALESCE(google_email, email_address)")

    for col in ("google_email", "encrypted_credentials", "connected_at", "last_used_at"):
        if col in {c["name"] for c in sa.inspect(conn).get_columns("gmail_connections")}:
            op.drop_column("gmail_connections", col)
