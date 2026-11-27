"""migrate_v2.py – Applies version 2 database migrations for Round 2 features:
  - Users: adds deleted_at DATETIME
  - Materials: adds show_phone_publicly INTEGER DEFAULT 0
  - Inquiries: adds guest_name, guest_phone, guest_email, quantity_needed, status
"""
import sqlite3
from db import get_standalone_db

def apply_migrations(conn):
    cur = conn.cursor()

    # 1. Users.deleted_at
    try:
        cur.execute("ALTER TABLE Users ADD COLUMN deleted_at DATETIME DEFAULT NULL;")
        print("Added Users.deleted_at")
    except sqlite3.OperationalError:
        pass

    # 2. Materials.show_phone_publicly
    try:
        cur.execute("ALTER TABLE Materials ADD COLUMN show_phone_publicly INTEGER NOT NULL DEFAULT 0;")
        print("Added Materials.show_phone_publicly")
    except sqlite3.OperationalError:
        pass

    # 3. Inquiries columns for guest inquiries
    for col, col_type in [
        ("guest_name", "TEXT"),
        ("guest_phone", "TEXT"),
        ("guest_email", "TEXT"),
        ("quantity_needed", "INTEGER"),
        ("status", "TEXT NOT NULL DEFAULT 'New'"),
    ]:
        try:
            cur.execute(f"ALTER TABLE Inquiries ADD COLUMN {col} {col_type};")
            print(f"Added Inquiries.{col}")
        except sqlite3.OperationalError:
            pass

    conn.commit()
    print("Migration to schema v2 complete.")

if __name__ == "__main__":
    conn = get_standalone_db()
    apply_migrations(conn)
    conn.close()
