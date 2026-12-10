"""compra: colunas de tickets e fila de cobranças

Revision ID: 0003
Revises: 0002
"""

import sqlalchemy as sa
from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Ingressos inseridos antes desta migração (só em testes da F02) não têm compra: removidos.
    op.execute("delete from tickets")
    op.add_column("tickets", sa.Column("code", sa.String(8), nullable=False))
    op.add_column("tickets", sa.Column("price_cents", sa.Integer, nullable=False))
    op.add_column("tickets", sa.Column("buyer_email", sa.String(254), nullable=False))
    op.add_column("tickets", sa.Column("user_id", sa.String(32), sa.ForeignKey("users.id"), nullable=True))
    op.add_column("tickets", sa.Column("channel", sa.String(20), nullable=False))
    op.add_column("tickets", sa.Column("checked_in", sa.Boolean, nullable=False, server_default=sa.false()))
    op.add_column("tickets", sa.Column("checked_in_at", sa.DateTime(timezone=True)))
    op.create_index("ix_tickets_code", "tickets", ["code"], unique=True)
    op.create_index("ix_tickets_user_id", "tickets", ["user_id"])
    op.create_check_constraint("ck_tickets_price", "tickets", "price_cents > 0")
    op.create_check_constraint("ck_tickets_channel", "tickets", "channel in ('storefront', 'partner')")

    op.create_table(
        "charges",
        sa.Column("id", sa.String(32), primary_key=True),
        sa.Column("ticket_id", sa.String(32), sa.ForeignKey("tickets.id"), nullable=False, unique=True),
        sa.Column("card_last4", sa.String(4), nullable=False),
        sa.Column("status", sa.String(20), nullable=False, server_default="queued"),
        sa.Column("outcome", sa.String(20)),
        sa.Column("respond_at", sa.DateTime(timezone=True)),
        sa.Column("processed_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint(
            "status in ('queued', 'scheduled', 'applied', 'ignored')", name="ck_charges_status"
        ),
        sa.CheckConstraint(
            "outcome is null or outcome in ('approved', 'declined')", name="ck_charges_outcome"
        ),
    )
    op.create_index("ix_charges_status_respond_at", "charges", ["status", "respond_at"])


def downgrade() -> None:
    op.drop_table("charges")
    op.drop_constraint("ck_tickets_channel", "tickets")
    op.drop_constraint("ck_tickets_price", "tickets")
    op.drop_index("ix_tickets_user_id", "tickets")
    op.drop_index("ix_tickets_code", "tickets")
    for col in ("checked_in_at", "checked_in", "channel", "user_id", "buyer_email", "price_cents", "code"):
        op.drop_column("tickets", col)
