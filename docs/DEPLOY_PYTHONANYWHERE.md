# PythonAnywhere Free Tier Deployment Guide

This guide describes the complete, step-by-step procedure for deploying **BuildBridge** on PythonAnywhere's free tier.

---

## 1. Prerequisites & Account Setup

1. Sign up for a free account at [pythonanywhere.com](https://www.pythonanywhere.com).
2. Note your username (e.g. `yourusername`). Your application will be accessible at:
   `https://yourusername.pythonanywhere.com`

> [!NOTE]
> On PythonAnywhere's free "Beginner" plan, external outbound internet access is restricted to an allowlist of public sites. BuildBridge is 100% self-contained and uses local SQLite with WAL mode, requiring zero paid external database or background worker services. Leaflet and Google Fonts load on the client browser.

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
# Reset and populate schema with realistic datasets
python seed.py --reset
```

Verify that the CLI demo outputs the optimal plan:

```bash
python demo_matching.py
```

---

## 5. Configure Web App & WSGI File

1. Navigate to the **Web** tab on the PythonAnywhere dashboard.
2. Click **Add a new web app**, choose **Manual configuration**, and select **Python 3.11**.
3. Under the **Virtualenv** section, set the path:
   `/home/yourusername/.virtualenvs/buildbridge-venv`
4. Under the **Code** section, set:
   - **Source code**: `/home/yourusername/buildbridge`
   - **Working directory**: `/home/yourusername/buildbridge`
5. Click on the **WSGI configuration file** link (e.g. `/var/www/yourusername_pythonanywhere_com_wsgi.py`), clear all default contents, and paste:

```python
import sys
import os

# Project root directory
project_home = '/home/yourusername/buildbridge'
if project_home not in sys.path:
    sys.path.insert(0, project_home)

# Load environment variables
from dotenv import load_dotenv
load_dotenv(os.path.join(project_home, '.env'))

# Set explicit paths
os.environ['DATABASE_PATH'] = os.path.join(project_home, 'buildbridge.db')
os.environ['UPLOAD_FOLDER'] = os.path.join(project_home, 'static', 'uploads')
os.environ['JUDGE_PIN'] = 'bridge2026'

# Import WSGI application factory
from wsgi import application
```

Click **Save**.

---

## 6. Static File Mappings

In the **Web** tab under **Static files**, configure static routing to let the PythonAnywhere web server serve CSS, JS, icons, and uploads directly:

| URL | Directory |
|---|---|
| `/static/` | `/home/yourusername/buildbridge/static` |
| `/static/uploads/` | `/home/yourusername/buildbridge/static/uploads` |

---

## 7. Enable HTTPS & Reload

1. Under the **Security** section on the Web tab, toggle **Force HTTPS** to `ON`.
2. Scroll to the top and click the green **Reload yourusername.pythonanywhere.com** button.
3. Open `https://yourusername.pythonanywhere.com` in your browser.

> [!IMPORTANT]
> **Monthly Free Tier Extension**: Free PythonAnywhere web apps run for 3 months at a time. Click the **Run until 3 months from today** button on the Web tab once per month to keep the app active.
