from pathlib import Path

PROJECT = Path(__file__).resolve().parents[4]
MIGRATIONS = sorted((PROJECT / "apps/api/migrations/versions").glob("*.sql"))


def test_the_migration_creates_every_table(db):
    query = (
        "select count(*) from information_schema.tables where table_schema = 'public' and table_name <> %s"
    )
    assert db.one(query, "alembic_version") == 24


def test_the_schema_document_matches_the_migrations():
    def lines(*paths):
        text = [line for path in paths for line in path.read_text().splitlines()]
        return [x for x in text if x.strip() and not x.startswith("--") and x not in {"BEGIN;", "COMMIT;"}]

    assert lines(PROJECT / "docs/database/schema.sql") == lines(*MIGRATIONS)
