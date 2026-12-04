
import app.database as database

from app.database import get_db


def test_existing_period_version_migration(
    tmp_path,
    monkeypatch
):
    monkeypatch.setattr(
        database,
        "DATABASE_PATH",
        str(tmp_path / "legacy.db")
    )

    # Simulate the old database schema.
    with get_db() as conn:
        conn.execute("""
            CREATE TABLE clearance_periods (
                period_id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT UNIQUE NOT NULL,
                start_date TEXT NOT NULL,
                deadline TEXT NOT NULL
            )
        """)

        conn.execute("""
            INSERT INTO clearance_periods (
                name,
                start_date,
                deadline
            )
            VALUES (?, ?, ?)
        """, (
            "Legacy Semester",
            "2026-11-24",
            "2026-12-10"
        ))

    # Apply the new initialization and migration.
    database.init_db()

    with get_db() as conn:
        row = conn.execute("""
            SELECT *
            FROM clearance_periods
            WHERE period_id = 1
        """).fetchone()

        assert row["period_id"] == 1
        assert row["name"] == "Legacy Semester"
        assert row["start_date"] == "2026-11-24"
        assert row["deadline"] == "2026-12-10"
        assert row["version"] == 1

        # Simulate a successful version increment.
        conn.execute("""
            UPDATE clearance_periods
            SET version = 2
            WHERE period_id = 1
        """)

    # Running the migration again must be safe.
    database.init_db()

    with get_db() as conn:
        row = conn.execute("""
            SELECT *
            FROM clearance_periods
            WHERE period_id = 1
        """).fetchone()

        columns = [
            column["name"]
            for column in conn.execute(
                "PRAGMA table_info(clearance_periods)"
            )
        ]

        assert columns.count("version") == 1

        assert row["version"] == 2
        assert row["name"] == "Legacy Semester"
        assert row["deadline"] == "2026-12-10"
