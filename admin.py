"""admin.py – Administrative management console for BuildBridge."""
from datetime import datetime, timedelta
import secrets
from flask import Blueprint, render_template, request, redirect, url_for, flash, g, abort
from db import get_db
from security import admin_required, csrf_protect

bp = Blueprint('admin', __name__, url_prefix='/admin')

@bp.before_request
def check_admin():
    """Verify administrator permissions on all routes."""
    user = getattr(g, "user", None)
    if not user or not bool(user["is_admin"]):
        abort(404)

@bp.route('', methods=['GET'])
def dashboard():
    """Admin summary metrics, user list, and listing moderation."""
    conn = get_db()

    # Aggregate counts
    user_count = conn.execute("SELECT COUNT(*) FROM Users").fetchone()[0]
    site_count = conn.execute("SELECT COUNT(*) FROM Sites").fetchone()[0]
    active_mat_count = conn.execute("SELECT COUNT(*) FROM Materials WHERE status = 'Active'").fetchone()[0]
    total_tx_count = conn.execute("SELECT COUNT(*) FROM Transactions").fetchone()[0]
    completed_tx_count = conn.execute("SELECT COUNT(*) FROM Transactions WHERE status = 'Completed'").fetchone()[0]

    # Reused materials metric
    cur_reused = conn.execute("SELECT IFNULL(SUM(allocated_quantity), 0) FROM Transactions WHERE status = 'Completed'")
    reused_qty = cur_reused.fetchone()[0]

    # Recent users
    cur_users = conn.execute("""
        SELECT u.*, (SELECT COUNT(*) FROM Sites WHERE user_id = u.id) as site_count,
               (SELECT COUNT(*) FROM Materials m JOIN Sites s ON m.site_id = s.id WHERE s.user_id = u.id) as listing_count
        FROM Users u
        ORDER BY u.id DESC
        LIMIT 20
    """)
    users = cur_users.fetchall()

    # Recent listings
    cur_listings = conn.execute("""
        SELECT m.*, s.name as site_name, s.city as site_city, u.name as seller_name
        FROM Materials m
        JOIN Sites s ON m.site_id = s.id
        JOIN Users u ON s.user_id = u.id
        ORDER BY m.id DESC
        LIMIT 25
    """)
    listings = cur_listings.fetchall()

    # Active reset codes
    cur_resets = conn.execute("""
        SELECT pr.*, u.email as user_email, u.name as user_name
        FROM PasswordResets pr
        JOIN Users u ON pr.user_id = u.id
        ORDER BY pr.id DESC
        LIMIT 10
    """)
    resets = cur_resets.fetchall()

    return render_template(
        'admin/dashboard.html',
        user_count=user_count,
        site_count=site_count,
        active_mat_count=active_mat_count,
        total_tx_count=total_tx_count,
        completed_tx_count=completed_tx_count,
        reused_qty=reused_qty,
        users=users,
        listings=listings,
        resets=resets,
    )

@bp.route('/listings/<int:listing_id>/delete', methods=['POST'])
@csrf_protect
def delete_listing(listing_id):
    """Admin moderation: delete any listing."""
    conn = get_db()
    conn.execute("UPDATE Materials SET status = 'Deleted', updated_at = CURRENT_TIMESTAMP WHERE id = ?", (listing_id,))
    conn.commit()
    flash(f"Listing #{listing_id} deleted by administrator.", "info")
    return redirect(url_for('admin.dashboard'))

@bp.route('/users/<int:user_id>/delete', methods=['POST'])
@csrf_protect
def delete_user(user_id):
    """Admin moderation: delete a user account."""
    if user_id == g.user['id']:
        flash("Cannot delete your own administrative account.", "danger")
        return redirect(url_for('admin.dashboard'))

    conn = get_db()
    conn.execute("DELETE FROM Users WHERE id = ?", (user_id,))
    conn.commit()
    flash(f"User account #{user_id} removed.", "info")
    return redirect(url_for('admin.dashboard'))

@bp.route('/generate-reset', methods=['POST'])
@csrf_protect
def generate_reset():
    """Generate an official reset code for a user."""
    email = request.form.get('email', '').strip().lower()
    conn = get_db()
    user = conn.execute("SELECT id, name FROM Users WHERE email = ?", (email,)).fetchone()

    if not user:
        flash(f"No user found with email {email}.", "danger")
    else:
        code = secrets.token_hex(3).upper()
        expires = (datetime.utcnow() + timedelta(hours=24)).strftime('%Y-%m-%d %H:%M:%S')
        conn.execute("""
            INSERT INTO PasswordResets (user_id, reset_code, expires_at, used)
            VALUES (?, ?, ?, 0)
        """, (user['id'], code, expires))
        conn.commit()
        flash(f"Reset code '{code}' generated for {user['name']} ({email}). Valid for 24h.", "success")

    return redirect(url_for('admin.dashboard'))
