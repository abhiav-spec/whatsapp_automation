"""The 24 tables and their rules.

The SQL is in 0001_initial_schema.sql. Never edit either file after it has run on a real
database. Add a new migration instead.
"""

from pathlib import Path

from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    sql = Path(__file__).with_suffix(".sql").read_text(encoding="utf-8")
    # The driver runs the file as it is, inside the migration's transaction.
    op.get_bind().connection.driver_connection.execute(sql)


def downgrade() -> None:
    raise NotImplementedError("Going back would delete all data. Restore a backup instead.")
