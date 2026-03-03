"""
Lichtgewicht migration runner. Wordt aangeroepen vanuit database.py bij startup.
Past SQL-bestanden toe in alfabetische volgorde die nog niet zijn geregistreerd.
"""
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

MIGRATIONS_DIR = Path(__file__).parent


def apply_migrations(db_path: str) -> None:
    conn = sqlite3.connect(db_path)
    try:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS schema_migration (
                id         INTEGER PRIMARY KEY AUTOINCREMENT,
                filename   TEXT NOT NULL UNIQUE,
                applied_at TEXT NOT NULL
            )
        """)
        conn.commit()

        applied = {row[0] for row in conn.execute("SELECT filename FROM schema_migration")}

        sql_files = sorted(MIGRATIONS_DIR.glob("*.sql"))
        for sql_file in sql_files:
            if sql_file.name in applied:
                continue
            sql = sql_file.read_text(encoding="utf-8")
            conn.executescript(sql)
            conn.execute(
                "INSERT INTO schema_migration (filename, applied_at) VALUES (?, ?)",
                (sql_file.name, datetime.now(timezone.utc).isoformat()),
            )
            conn.commit()
            print(f"Migration toegepast: {sql_file.name}")
    finally:
        conn.close()
