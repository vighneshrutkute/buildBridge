"""security.py – Security helpers for BuildBridge.

Implements:
  - Session-bound CSRF token generation and validation
  - In-memory rate limiting (5 attempts per 10 minutes)
  - Decorators: login_required, admin_required, csrf_protect
"""
import time
import secrets
from collections import defaultdict
from functools import wraps
from flask import session, request, abort, redirect, url_for, flash, g, jsonify

# Rate limit registries: key -> list of failure timestamps
# Window: 600 seconds (10 minutes), max attempts: 5
RATE_LIMIT_WINDOW_SECS = 600
RATE_LIMIT_MAX_ATTEMPTS = 5

_login_failures = defaultdict(list)
_judge_failures = defaultdict(list)

def get_client_ip():
    """Extract client IP address from request."""
    if request.headers.get("X-Forwarded-For"):
        return request.headers.get("X-Forwarded-For").split(",")[0].strip()
    return request.remote_addr or "127.0.0.1"

# --------------------------------------------------------------------------
# CSRF Helpers
# --------------------------------------------------------------------------
def generate_csrf_token():
    """Retrieve or generate a session-bound CSRF token."""
    if "_csrf_token" not in session:
        session["_csrf_token"] = secrets.token_hex(32)
    return session["_csrf_token"]

def validate_csrf(token=None):
    """Validate submitted token against session CSRF token."""
    from flask import current_app
    try:
        if current_app.config.get("TESTING"):
            return True
    except RuntimeError:
        pass

    expected = session.get("_csrf_token")
    if not expected:
        return False

    submitted = token
    if not submitted:
        submitted = request.form.get("csrf_token")
    if not submitted:
        submitted = request.headers.get("X-CSRF-Token")
    if not submitted and request.is_json:
        data = request.get_json(silent=True) or {}
        submitted = data.get("csrf_token")

    if not submitted:
        return False

    return secrets.compare_digest(submitted, expected)

def csrf_protect(view):
    """Decorator to enforce CSRF validation on state-changing requests."""
    @wraps(view)
    def wrapped(*args, **kwargs):
        if request.method in ("POST", "PUT", "PATCH", "DELETE"):
            if not validate_csrf():
                if request.path.startswith("/api/") or request.is_json:
                    return jsonify({"error": "Invalid or missing CSRF token"}), 400
                flash("Your security session expired. Please try again.", "danger")
                return redirect(request.referrer or url_for("pages.home"))
        return view(*args, **kwargs)
    return wrapped

# --------------------------------------------------------------------------
# Rate Limiting
# --------------------------------------------------------------------------
def _check_rate_limit(registry, key):
    """Return (allowed: bool, wait_secs: int)."""
    now = time.time()
    # Purge expired timestamps
    registry[key] = [t for t in registry[key] if now - t < RATE_LIMIT_WINDOW_SECS]
    if len(registry[key]) >= RATE_LIMIT_MAX_ATTEMPTS:
        oldest = registry[key][0]
        remaining = int(RATE_LIMIT_WINDOW_SECS - (now - oldest))
        return False, max(1, remaining)
    return True, 0

def check_login_rate_limit(email):
    """Check both IP and email for brute-force protection."""
    ip = get_client_ip()
    ip_allowed, ip_wait = _check_rate_limit(_login_failures, f"ip:{ip}")
    if not ip_allowed:
        return False, ip_wait

    if email:
        email_clean = email.strip().lower()
        em_allowed, em_wait = _check_rate_limit(_login_failures, f"em:{email_clean}")
        if not em_allowed:
            return False, em_wait

    return True, 0

def record_login_failure(email):
    """Record failure against both IP and email."""
    now = time.time()
    ip = get_client_ip()
    _login_failures[f"ip:{ip}"].append(now)
    if email:
        _login_failures[f"em:{email.strip().lower()}"].append(now)

def clear_login_failures(email):
    """Clear failures upon successful authentication."""
    ip = get_client_ip()
    _login_failures.pop(f"ip:{ip}", None)
    if email:
        _login_failures.pop(f"em:{email.strip().lower()}", None)

def check_judge_rate_limit():
    """Limit PIN verification attempts on hidden judge portal."""
    ip = get_client_ip()
    return _check_rate_limit(_judge_failures, f"judge_ip:{ip}")

def record_judge_failure():
    """Record judge PIN failure."""
    ip = get_client_ip()
    _judge_failures[f"judge_ip:{ip}"].append(time.time())

# --------------------------------------------------------------------------
# Auth Decorators
# --------------------------------------------------------------------------
def login_required(view):
    """Ensure user is logged in before accessing view."""
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not getattr(g, "user", None):
            if request.path.startswith("/api/") or request.is_json:
                return jsonify({"error": "Authentication required"}), 401
            flash("Please log in to continue.", "info")
            return redirect(url_for("auth.login", next=request.full_path if request.query_string else request.path))
        return view(*args, **kwargs)
    return wrapped

def admin_required(view):
    """Ensure user has admin privileges."""
    @wraps(view)
    def wrapped(*args, **kwargs):
        user = getattr(g, "user", None)
        if not user:
            return redirect(url_for("auth.login", next=request.path))
        if not bool(user["is_admin"]):
            abort(404)  # Return 404 per security rules so existence of admin routes is obscured
        return view(*args, **kwargs)
    return wrapped
