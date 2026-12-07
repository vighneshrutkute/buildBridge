# PythonAnywhere Free Tier Deployment Guide

This guide describes the complete, step-by-step procedure for deploying **BuildBridge** on PythonAnywhere's free tier.

---

## 1. Prerequisites & Account Setup

1. Sign up for a free account at [pythonanywhere.com](https://www.pythonanywhere.com).
2. Note your username (e.g. `yourusername`). Your application will be accessible at:
   `https://yourusername.pythonanywhere.com`

> [!NOTE]
> On PythonAnywhere's free "Beginner" plan, external outbound internet access is restricted to an allowlist of public sites. BuildBridge is 100% self-contained and uses local SQLite with WAL mode, requiring zero paid external database or background worker services. Leaflet and Google Fonts load directly in the client browser.

---

## 2. Open Bash Console & Clone Codebase

In the PythonAnywhere dashboard, open a new **Bash console**:

```bash
# Navigate to home directory
cd ~

# Clone the repository
git clone https://github.com/yourusername/buildbridge.git
cd buildbridge
```

---

## 3. Create Virtualenv & Install Dependencies

```bash
# Create Python 3.11 virtual environment
mkvirtualenv --python=/usr/bin/python3.11 buildbridge-venv

# Activate virtual environment
workon buildbridge-venv

# Install exact pinned requirements
pip install -r requirements.txt
```

---

## 4. Environment Configuration & Database Initialization

Create a `.env` file in the project root (`~/buildbridge/.env`):

```bash
cat << 'EOF' > .env
FLASK_APP=app:create_app
FLASK_ENV=production
FLASK_DEBUG=0

# Production secret key (generate with python -c "import secrets; print(secrets.token_hex(32))")
SECRET_KEY=bb_prod_sec_99a8b12c7890ef01d456789abc

# Hidden academic evaluation PIN
JUDGE_PIN=bridge2026

# SQLite database and upload directories
DATABASE_PATH=/home/yourusername/buildbridge/buildbridge.db
UPLOAD_FOLDER=/home/yourusername/buildbridge/static/uploads
EOF
```

Initialize the database schema and load realistic Indian construction surplus data:

```bash
# Ensure upload folder exists
mkdir -p static/uploads

# Seed database with nationwide surplus listings and sites across India
python seed.py --reset
```

Verify that `buildbridge.db` has been created with WAL mode active:
```bash
sqlite3 buildbridge.db "PRAGMA journal_mode;"
# Expected output: wal
```

---

## 5. Configure WSGI Application in PythonAnywhere Web Tab

1. Go to the **Web** tab in the PythonAnywhere dashboard.
2. Click **Add a new web app**, choose **Manual configuration**, and select **Python 3.11**.
3. Under **Virtualenv**, set the path to your virtual environment:
   `/home/yourusername/.virtualenvs/buildbridge-venv`
4. Under **Code**, set:
   - **Source code**: `/home/yourusername/buildbridge`
   - **Working directory**: `/home/yourusername/buildbridge`
5. Click on the **WSGI configuration file** link (`/var/www/yourusername_pythonanywhere_com_wsgi.py`). Delete everything in that file and paste:

```python
import sys
import os

# Define project home
project_home = '/home/yourusername/buildbridge'
if project_home not in sys.path:
    sys.path.insert(0, project_home)

# Load environment variables
from dotenv import load_dotenv
load_dotenv(os.path.join(project_home, '.env'))

# Import application factory
from app import create_app
application = create_app()
```

6. Click **Save** in the top-right corner.

---

## 6. Configure Static Files Mappings

In the **Web** tab, scroll down to the **Static files** section and add the following two URL mappings:

| URL | Directory Path |
|---|---|
| `/static/` | `/home/yourusername/buildbridge/static` |
| `/static/uploads/` | `/home/yourusername/buildbridge/static/uploads` |

*PythonAnywhere's Nginx web server will now serve all static CSS, JS, category photography WebP images, and PWA icons directly with zero Python overhead.*

---

## 7. Reload and Test the Live Site

1. Scroll to the top of the **Web** tab and click the green **Reload yourusername.pythonanywhere.com** button.
2. Open your live site: `https://yourusername.pythonanywhere.com`
3. Verify the features:
   - Cold-start arch animation displays on first visit.
   - Nationwide India Leaflet map renders at `[22.5, 79.0]`.
   - Browse listings displays authentic category photos.
   - PWA manifest loads at `/manifest.webmanifest`.
   - About page has the hidden dot button (`.`) that opens the Judge modal with PIN `bridge2026`.
