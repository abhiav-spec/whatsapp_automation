from pathlib import Path

PROJECT = Path(__file__).resolve().parents[4]
MIGRATION = PROJECT / "apps/api/migrations/versions/0001_initial_schema.sql"


def test_the_migration_creates_every_table(db):
    query = (
        "select count(*) from information_schema.tables where table_schema = 'public' and table_name <> %s"
    )
    assert db.one(query, "alembic_version") == 24


def test_the_schema_document_matches_the_migration():
    def lines(path):
        text = path.read_text().splitlines()
        return [x for x in text if x.strip() and not x.startswith("--") and x not in {"BEGIN;", "COMMIT;"}]

    assert lines(PROJECT / "docs/database/schema.sql") == lines(MIGRATION)
