"""Configuration loader for BuildBridge."""
import os
import secrets
from pathlib import Path
from dotenv import load_dotenv

# Load .env if present
BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

class Config:
    """Base application configuration."""
    BASE_DIR = BASE_DIR
    SECRET_KEY = os.getenv("SECRET_KEY") or os.getenv("AGY_SECRET_KEY")
    if not SECRET_KEY:
        # Generate a cryptographically secure random key for local development
        SECRET_KEY = secrets.token_hex(32)

    DATABASE_PATH = Path(os.getenv("DATABASE_PATH", str(BASE_DIR / "buildbridge.db"))).resolve()
    UPLOAD_FOLDER = Path(os.getenv("UPLOAD_FOLDER", str(BASE_DIR / "static" / "uploads"))).resolve()
    MAX_CONTENT_LENGTH = 10 * 1024 * 1024  # Max 10 MB total request payload
    MAX_IMAGE_SIZE_BYTES = 3 * 1024 * 1024  # 3 MB per image
    ALLOWED_IMAGE_EXTENSIONS = {"jpg", "jpeg", "png", "webp"}

    JUDGE_PIN = os.getenv("JUDGE_PIN", "bridge2026")

    # Session cookie hardening
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_NAME = "buildbridge_session"
    PERMANENT_SESSION_LIFETIME = 86400 * 7  # 7 days
