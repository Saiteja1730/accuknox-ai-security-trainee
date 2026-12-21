"""Task 3: read a CSV of users and insert them into a SQLite database.

Assumptions:
  * The CSV has a header row with at least `name` and `email` columns. Extra
    columns are ignored.
  * A row with no name, no email, or an email that is not local@domain is
    rejected and reported, not inserted.
  * Email is unique, so importing the same file twice updates the name instead
    of creating a duplicate. That makes the script safe to re-run.

Run:
    python import_users.py --csv users.csv --db users.db --show
"""

import argparse
import csv
import re
import sqlite3
import sys

EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT NOT NULL,
    email       TEXT NOT NULL UNIQUE,
    imported_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
)
"""


def read_rows(csv_path):
    """Return (accepted, rejected); accepted holds (name, email) pairs."""
    accepted, rejected = [], []
    with open(csv_path, newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        fields = reader.fieldnames or []
        if "name" not in fields or "email" not in fields:
            raise ValueError("CSV must have 'name' and 'email' columns in the header row")

        for line_number, row in enumerate(reader, start=2):
            name = (row.get("name") or "").strip()
            email = (row.get("email") or "").strip().lower()
            if not name:
                rejected.append((line_number, dict(row), "missing name"))
                continue
            if not EMAIL_PATTERN.match(email):
                rejected.append((line_number, dict(row), f"invalid email: {email!r}"))
                continue
            accepted.append((name, email))
    return accepted, rejected


def insert_users(users, db_path):
    """Insert new users and update the name of existing ones. Returns counts."""
    inserted = updated = 0
    with sqlite3.connect(db_path) as connection:
        connection.execute(SCHEMA)
        for name, email in users:
            existing = connection.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()
            if existing:
                connection.execute("UPDATE users SET name = ? WHERE email = ?", (name, email))
                updated += 1
            else:
                connection.execute("INSERT INTO users (name, email) VALUES (?, ?)", (name, email))
                inserted += 1
    return inserted, updated


def show_users(db_path):
    with sqlite3.connect(db_path) as connection:
        rows = connection.execute("SELECT id, name, email FROM users ORDER BY id").fetchall()
    print(f"{'id':>3}  {'name':<24} email")
    print("-" * 70)
    for row in rows:
        print(f"{row[0]:>3}  {row[1][:24]:<24} {row[2]}")
    print("-" * 70)
    print(f"{len(rows)} user(s) in {db_path}")


def main(argv=None):
    parser = argparse.ArgumentParser(description="Import a users CSV into SQLite.")
    parser.add_argument("--csv", default="users.csv", help="CSV file to import (default: users.csv)")
    parser.add_argument("--db", default="users.db", help="SQLite file (default: users.db)")
    parser.add_argument("--show", action="store_true", help="print the table after importing")
    args = parser.parse_args(argv)

    try:
        accepted, rejected = read_rows(args.csv)
    except FileNotFoundError:
        print(f"no such file: {args.csv}", file=sys.stderr)
        return 1
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 1

    inserted, updated = insert_users(accepted, args.db)
    print(f"read {len(accepted) + len(rejected)} row(s) from {args.csv}")
    print(f"inserted {inserted}, updated {updated}, rejected {len(rejected)}")
    for line_number, row, reason in rejected:
        print(f"  line {line_number}: skipped ({reason}) -> {row}")

    if args.show:
        print()
        show_users(args.db)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
