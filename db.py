"""db.py – SQLite helper for BuildBridge.

Enforces foreign keys and WAL journal mode on all connections.
Provides per-request connection management within Flask request contexts,
and standalone connections for CLI scripts and migration tools.
"""
import sqlite3
from flask import g, current_app
from pathlib import Path
from config import Config

def get_db():
    """Return an active SQLite connection.
    If called within a Flask app context, binds the connection to `g`
    and reuses it for the lifetime of the request.
    """
    try:
        if 'db' not in g:
            db_path = current_app.config.get('DATABASE_PATH', Config.DATABASE_PATH)
            conn = sqlite3.connect(str(db_path), timeout=10.0)
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA foreign_keys = ON;")
            conn.execute("PRAGMA journal_mode = WAL;")
            g.db = conn
        return g.db
    except RuntimeError:
        # Outside Flask application context
        return get_standalone_db()

def get_standalone_db(db_path=None):
    """Return a standalone SQLite connection outside Flask request lifecycle."""
    target_path = Path(db_path) if db_path else Config.DATABASE_PATH
    conn = sqlite3.connect(str(target_path), timeout=10.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA journal_mode = WAL;")
    return conn

def close_db(e=None):
    """Close the active connection for the current Flask request context."""
    db = g.pop('db', None)
    if db is not None:
        db.close()

def init_db(app=None):
    """Initialize database from schema.sql if database file does not exist."""
    db_path = Config.DATABASE_PATH
    if not db_path.exists():
        schema_path = Config.BASE_DIR / "schema.sql"
        conn = get_standalone_db(db_path)
        with open(schema_path, "r", encoding="utf-8") as f:
            conn.executescript(f.read())
        conn.commit()
        conn.close()

def init_app(app):
    """Register teardown handlers with the Flask app."""
    app.teardown_appcontext(close_db)
