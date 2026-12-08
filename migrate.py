"""migrate.py – Lightweight SQLite migration runner for BuildBridge."""
import sqlite3
from config import Config
from db import get_standalone_db


def migration_v2(conn):
    """Apply version 2 schema columns (account deletion, phone privacy, guest inquiries)."""
    cur = conn.cursor()
    alterations = [
        ("Users", "deleted_at", "DATETIME DEFAULT NULL"),
        ("Materials", "show_phone_publicly", "INTEGER NOT NULL DEFAULT 0"),
        ("Inquiries", "guest_name", "TEXT"),
        ("Inquiries", "guest_phone", "TEXT"),
        ("Inquiries", "guest_email", "TEXT"),
        ("Inquiries", "quantity_needed", "INTEGER"),
        ("Inquiries", "status", "TEXT NOT NULL DEFAULT 'New'"),
    ]
    for table, col, col_def in alterations:
        try:
            cur.execute(f"ALTER TABLE {table} ADD COLUMN {col} {col_def};")
        except sqlite3.OperationalError:
            pass
    cur.execute("INSERT OR IGNORE INTO schema_version (version) VALUES (2)")
    conn.commit()


def migration_v3(conn):
    """Apply version 3 schema column: Sites.pincode."""
    cur = conn.cursor()
    try:
        cur.execute("ALTER TABLE Sites ADD COLUMN pincode TEXT DEFAULT '';")
    except sqlite3.OperationalError:
        pass
    cur.execute("INSERT OR IGNORE INTO schema_version (version) VALUES (3)")
    conn.commit()


def apply_migrations(db_path=None):
    """Ensure database schema is initialized and up-to-date."""
    conn = get_standalone_db(db_path)
    cur = conn.cursor()

    cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='schema_version'")
    if not cur.fetchone():
        schema_file = Config.BASE_DIR / "schema.sql"
        with open(schema_file, "r", encoding="utf-8") as f:
            conn.executescript(f.read())
        conn.execute("INSERT OR IGNORE INTO schema_version (version) VALUES (3)")
        conn.commit()
        print("Initialized database schema (version 3).")
        conn.close()
        return

    ver_row = cur.execute("SELECT MAX(version) FROM schema_version").fetchone()
    current_version = ver_row[0] if ver_row and ver_row[0] is not None else 1

    if current_version < 2:
        migration_v2(conn)
        current_version = 2

    if current_version < 3:
        migration_v3(conn)
        current_version = 3

    print(f"Database schema is at version {current_version}.")
    conn.close()


if __name__ == "__main__":
    apply_migrations()
