"""WSGI entry point for BuildBridge (PythonAnywhere and production WSGI servers)."""
import os
import sys
from pathlib import Path

# Add project root to sys.path
PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app import create_app

application = create_app()

if __name__ == "__main__":
    application.run()
