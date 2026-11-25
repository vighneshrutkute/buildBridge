"""migrate.py – Lightweight SQLite migration runner for BuildBridge."""
import sqlite3
import sys
from pathlib import Path
from config import Config
from db import get_standalone_db

def apply_migrations(db_path=None):
    """Ensure database schema is up-to-date."""
    conn = get_standalone_db(db_path)
    cur = conn.cursor()

    # Check if schema_version table exists
    cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='schema_version'")
    row = cur.fetchone()
    current_version = 0

    if not row:
        # Fresh setup or unversioned database: execute schema.sql
        schema_file = Config.BASE_DIR / "schema.sql"
        with open(schema_file, "r", encoding="utf-8") as f:
            conn.executescript(f.read())
        conn.commit()
        print("Initialized database schema (version 1).")
        conn.close()
        return

    cur.execute("SELECT MAX(version) FROM schema_version")
    ver_row = cur.fetchone()
    if ver_row and ver_row[0] is not None:
        current_version = ver_row[0]

    # Future incremental migrations can be registered here:
    # migrations = {2: migration_v2, 3: migration_v3}
    print(f"Database schema is at version {current_version}.")
    conn.close()

if __name__ == "__main__":
    apply_migrations()
