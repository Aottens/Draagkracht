"""
JSON backup export en import.
Import vervangt alle data in één SQLite-transactie.
"""
import sqlite3
from datetime import datetime, timezone
from typing import Any

from app.schemas import BackupData

SUPPORTED_SCHEMA_VERSIONS = {1}


def export_data(db) -> dict:
    from app.models import Category, Period, PeriodLine, Person, Template

    persons = db.query(Person).all()
    categories = db.query(Category).all()
    templates = db.query(Template).all()
    periods = db.query(Period).all()

    return {
        "schema_version": 1,
        "exported_at": datetime.now(timezone.utc).isoformat(),
        "persons": [{"id": p.id, "name": p.name} for p in persons],
        "categories": [{"id": c.id, "name": c.name} for c in categories],
        "templates": [
            {
                "id": t.id,
                "description": t.description,
                "amount": t.amount,
                "category_id": t.category_id,
                "notes": t.notes,
                "split_mode": t.split_mode,
                "override_share_a": t.override_share_a,
                "override_share_b": t.override_share_b,
                "active": bool(t.active),
                "line_type": t.line_type,
            }
            for t in templates
        ],
        "periods": [
            {
                "id": p.id,
                "start_datetime": p.start_datetime,
                "end_datetime": p.end_datetime,
                "salary_a": p.salary_a,
                "salary_b": p.salary_b,
                "share_a": p.share_a,
                "share_b": p.share_b,
                "lines": [
                    {
                        "id": line.id,
                        "template_id": line.template_id,
                        "description": line.description,
                        "amount": line.amount,
                        "category_id": line.category_id,
                        "notes": line.notes,
                        "split_mode": line.split_mode,
                        "override_share_a": line.override_share_a,
                        "override_share_b": line.override_share_b,
                        "payer_person_id": line.payer_person_id,
                        "paid_status": bool(line.paid_status),
                        "line_type": line.line_type,
                    }
                    for line in p.lines
                ],
            }
            for p in periods
        ],
    }


def import_data(backup: BackupData, db_path: str) -> None:
    """Vervangt alle data volledig in één transactie."""
    if backup.schema_version not in SUPPORTED_SCHEMA_VERSIONS:
        raise ValueError(f"Onbekende schema_version: {backup.schema_version}. Ondersteund: {SUPPORTED_SCHEMA_VERSIONS}")

    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys=OFF")
    try:
        with conn:
            # Verwijder in FK-veilige volgorde
            conn.execute("DELETE FROM period_line")
            conn.execute("DELETE FROM period")
            conn.execute("DELETE FROM template")
            conn.execute("DELETE FROM category")
            conn.execute("DELETE FROM person")

            # Herstel SQLite autoincrement teller
            for tbl in ("period_line", "period", "template", "category", "person"):
                conn.execute(f"DELETE FROM sqlite_sequence WHERE name='{tbl}'")

            # Personen
            for p in backup.persons:
                conn.execute("INSERT INTO person (id, name) VALUES (?, ?)", (p.id, p.name))

            # Categorieën
            for c in backup.categories:
                conn.execute("INSERT INTO category (id, name) VALUES (?, ?)", (c.id, c.name))

            # Templates
            for t in backup.templates:
                conn.execute(
                    "INSERT INTO template (id, description, amount, category_id, notes, split_mode, override_share_a, override_share_b, active, line_type) VALUES (?,?,?,?,?,?,?,?,?,?)",
                    (t.id, t.description, t.amount, t.category_id, t.notes, t.split_mode, t.override_share_a, t.override_share_b, 1 if t.active else 0, t.line_type),
                )

            # Perioden + regels
            for period in backup.periods:
                conn.execute(
                    "INSERT INTO period (id, start_datetime, end_datetime, salary_a, salary_b, share_a, share_b) VALUES (?,?,?,?,?,?,?)",
                    (period.id, period.start_datetime, period.end_datetime, period.salary_a, period.salary_b, period.share_a, period.share_b),
                )
                for line in period.lines:
                    conn.execute(
                        "INSERT INTO period_line (id, period_id, template_id, description, amount, category_id, notes, split_mode, override_share_a, override_share_b, payer_person_id, paid_status, line_type) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                        (line.id, period.id, line.template_id, line.description, line.amount, line.category_id, line.notes, line.split_mode, line.override_share_a, line.override_share_b, line.payer_person_id, 1 if line.paid_status else 0, line.line_type),
                    )
    finally:
        conn.execute("PRAGMA foreign_keys=ON")
        conn.close()
