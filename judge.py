"""judge.py – Hidden technical console and DSA visualizer for academic judges.

All routes return 404 unless session['judge'] == True.
Authentication via hidden trigger on /about + JUDGE_PIN (rate limited to 5 attempts/10m).
"""
import hmac
import time
from pathlib import Path
from flask import Blueprint, render_template, request, session, redirect, url_for, flash, abort, jsonify
from config import Config
from db import get_db
from security import check_judge_rate_limit, record_judge_failure, csrf_protect
from dsa.matching import find_best_plans

bp = Blueprint('judge', __name__, url_prefix='/judge')

def require_judge_access():
    """Abort with 404 (not 403) if judge session is absent or expired."""
    if not session.get('judge'):
        abort(404)
    judge_ts = session.get('judge_timestamp', 0)
    # 2 hours session expiry (7200 seconds)
    if time.time() - judge_ts > 7200:
        session.pop('judge', None)
        session.pop('judge_timestamp', None)
        abort(404)

@bp.before_request
def check_judge():
    """Enforce 404 restriction on all endpoints except login verification."""
    if request.endpoint != 'judge.verify_pin':
        require_judge_access()

@bp.route('/auth', methods=['POST'])
@csrf_protect
def verify_pin():
    """Verify Judge PIN from hidden modal on /about."""
    allowed, wait_secs = check_judge_rate_limit()
    if not allowed:
        flash(f"Incorrect code. Please wait {wait_secs}s before retrying.", "danger")
        return redirect(url_for('pages.about'))

    submitted_pin = request.form.get('judge_pin', '').strip()
    expected_pin = Config.JUDGE_PIN or "bridge2026"

    # Constant-time comparison
    if hmac.compare_digest(submitted_pin, expected_pin):
        session['judge'] = True
        session['judge_timestamp'] = time.time()
        flash("Academic Judge Mode activated. Welcome to the Technical Console.", "success")
        return redirect(url_for('judge.console'))
    else:
        record_judge_failure()
        flash("Incorrect code", "danger")
        return redirect(url_for('pages.about'))

@bp.route('/exit')
def exit_judge():
    """Deactivate judge session and return to normal public view."""
    session.pop('judge', None)
    session.pop('judge_timestamp', None)
    flash("Exited Judge Mode.", "info")
    return redirect(url_for('pages.about'))

@bp.route('', methods=['GET'])
def console():
    """Main Judge Console dashboard."""
    conn = get_db()

    # Database inspector statistics
    tables = [
        "Users", "Sites", "Categories", "Materials", "ListingImages",
        "Requests", "Transactions", "Inquiries", "Favorites", "Notifications",
        "PasswordResets", "ChangeLog", "schema_version"
    ]
    table_stats = []
    for t in tables:
        try:
            cnt = conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
            table_stats.append({"name": t, "count": cnt})
        except Exception:
            pass

    # Last 20 ChangeLog entries
    cur_log = conn.execute("SELECT * FROM ChangeLog ORDER BY Change_ID DESC LIMIT 20")
    recent_changes = [dict(r) for r in cur_log.fetchall()]

    # Open requirements for live trace selector
    cur_reqs = conn.execute("""
        SELECT r.id, r.material_name, r.required_quantity, r.unit, r.preferred_condition,
               s.name as site_name, s.city as site_city
        FROM Requests r
        JOIN Sites s ON r.site_id = s.id
        WHERE r.status = 'Open'
        ORDER BY r.id ASC
    """)
    open_reqs = cur_reqs.fetchall()
    sites = conn.execute("SELECT id, name, city, latitude, longitude FROM Sites ORDER BY id ASC").fetchall()

    # Read source code of core algorithms for read-only inspection
    dsa_dir = Config.BASE_DIR / "dsa"
    try:
        with open(dsa_dir / "heap.py", "r", encoding="utf-8") as f:
            heap_source = f.read()
    except Exception:
        heap_source = "# Error reading heap.py"

    try:
        with open(dsa_dir / "sorting.py", "r", encoding="utf-8") as f:
            sorting_source = f.read()
    except Exception:
        sorting_source = "# Error reading sorting.py"

    try:
        with open(dsa_dir / "graph.py", "r", encoding="utf-8") as f:
            graph_source = f.read()
    except Exception:
        graph_source = "# Error reading graph.py"

    return render_template(
        'judge/console.html',
        table_stats=table_stats,
        recent_changes=recent_changes,
        open_reqs=open_reqs,
        sites=sites,
        heap_source=heap_source,
        sorting_source=sorting_source,
        graph_source=graph_source,
    )

@bp.route('/trace/<int:request_id>', methods=['GET'])
def trace_requirement(request_id):
    """Run live trace on a real database requirement."""
    conn = get_db()
    cur_req = conn.execute("""
        SELECT r.*, s.name as site_name, s.latitude, s.longitude
        FROM Requests r
        JOIN Sites s ON r.site_id = s.id
        WHERE r.id = ?
    """, (request_id,))
    req_row = cur_req.fetchone()

    if not req_row:
        abort(404)

    cur_mat = conn.execute("""
        SELECT m.id, m.site_id, s.name as site_name, s.latitude, s.longitude,
               m.material_name, m.quantity, m.price_per_unit, m.condition, m.allow_partial
        FROM Materials m
        JOIN Sites s ON m.site_id = s.id
        WHERE m.material_name LIKE ? AND m.status = 'Active'
    """, (f"%{req_row['material_name']}%",))
    candidates = [dict(r) for r in cur_mat.fetchall()]

    req_spec = {
        "material_name": req_row['material_name'],
        "condition": req_row['preferred_condition'],
        "quantity": req_row['required_quantity'],
        "requester_lat": req_row['latitude'],
        "requester_lon": req_row['longitude'],
    }
    result = find_best_plans(req_spec, candidates)

    return jsonify({
        "requirement": dict(req_row),
        "steps": result["steps"],
        "plans": result["plans"],
        "single_fit": result["single_fit"],
    })
