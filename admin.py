"""admin.py – Administrative management console for BuildBridge."""
from datetime import datetime, timedelta
import secrets
from flask import Blueprint, render_template, request, redirect, url_for, flash, g, abort
from db import get_db
from images import delete_image_file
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
    """Admin summary metrics, searchable user list, and listing moderation."""
    conn = get_db()

    user_count = conn.execute("SELECT COUNT(*) FROM Users WHERE deleted_at IS NULL").fetchone()[0]
    site_count = conn.execute("SELECT COUNT(*) FROM Sites").fetchone()[0]
    active_mat_count = conn.execute("SELECT COUNT(*) FROM Materials WHERE status = 'Active'").fetchone()[0]
    total_tx_count = conn.execute("SELECT COUNT(*) FROM Transactions").fetchone()[0]
    completed_tx_count = conn.execute("SELECT COUNT(*) FROM Transactions WHERE status = 'Completed'").fetchone()[0]

    reused_qty = conn.execute(
        "SELECT IFNULL(SUM(allocated_quantity), 0) FROM Transactions WHERE status = 'Completed'"
    ).fetchone()[0]

    users = conn.execute("""
        SELECT u.*,
               (SELECT COUNT(*) FROM Sites WHERE user_id = u.id) as site_count,
               (SELECT COUNT(*) FROM Materials m JOIN Sites s ON m.site_id = s.id
                WHERE s.user_id = u.id AND m.status != 'Deleted') as listing_count
        FROM Users u
        ORDER BY u.is_admin DESC, u.id DESC
    """).fetchall()

    listings = conn.execute("""
        SELECT m.*, s.name as site_name, s.city as site_city, u.name as seller_name, u.email as seller_email
        FROM Materials m
        JOIN Sites s ON m.site_id = s.id
        JOIN Users u ON s.user_id = u.id
        WHERE m.status != 'Deleted'
        ORDER BY m.id DESC
    """).fetchall()

    resets = conn.execute("""
        SELECT pr.*, u.email as user_email, u.name as user_name
        FROM PasswordResets pr
        JOIN Users u ON pr.user_id = u.id
        ORDER BY pr.id DESC
        LIMIT 10
    """).fetchall()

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
    """Admin moderation: remove a listing, cancel open exchanges, and delete uploaded files."""
    conn = get_db()
    row = conn.execute("SELECT id, title FROM Materials WHERE id = ?", (listing_id,)).fetchone()
    if not row:
        flash(f"Listing #{listing_id} not found.", "warning")
        return redirect(url_for('admin.dashboard'))

    # Remove any user-uploaded disk images linked to this listing
    img_rows = conn.execute("SELECT path FROM ListingImages WHERE material_id = ?", (listing_id,)).fetchall()
    for img in img_rows:
        delete_image_file(img['path'])

    # Cancel any open transactions and notify requester
    pending_txs = conn.execute("""
        SELECT id, requester_user_id FROM Transactions
        WHERE material_id = ? AND status IN ('Pending', 'Accepted')
    """, (listing_id,)).fetchall()
    for tx in pending_txs:
        conn.execute(
            "UPDATE Transactions SET status = 'Cancelled', notes = 'Cancelled by administrator moderation.' WHERE id = ?",
            (tx['id'],)
        )
        conn.execute("""
            INSERT INTO Notifications (user_id, title, message, link)
            VALUES (?, 'Listing Removed', ?, '/exchanges')
        """, (tx['requester_user_id'], f"Listing '{row['title']}' was removed by moderation."))

    # Hard-delete row if it has no completed historical transactions; otherwise soft-delete
    has_history = conn.execute(
        "SELECT COUNT(*) FROM Transactions WHERE material_id = ? AND status = 'Completed'",
        (listing_id,)
    ).fetchone()[0] > 0

    if has_history:
        conn.execute(
            "UPDATE Materials SET status = 'Deleted', updated_at = CURRENT_TIMESTAMP WHERE id = ?",
            (listing_id,)
        )
    else:
        conn.execute("DELETE FROM Materials WHERE id = ?", (listing_id,))

    conn.commit()
    flash(f"Listing #{listing_id} ('{row['title']}') deleted by administrator.", "info")
    return redirect(url_for('admin.dashboard'))


@bp.route('/users/<int:user_id>/delete', methods=['POST'])
@csrf_protect
def delete_user(user_id):
    """Admin moderation: delete a user account and clean up all linked assets."""
    if user_id == g.user['id']:
        flash("Cannot delete your own administrative account.", "danger")
        return redirect(url_for('admin.dashboard'))

    conn = get_db()
    target = conn.execute("SELECT id, name, email, is_admin FROM Users WHERE id = ?", (user_id,)).fetchone()
    if not target:
        flash(f"User #{user_id} not found.", "warning")
        return redirect(url_for('admin.dashboard'))

    if bool(target['is_admin']):
        flash("Cannot delete another administrator account from the console.", "danger")
        return redirect(url_for('admin.dashboard'))

    # 1. Remove any user-uploaded listing image files from disk
    img_rows = conn.execute("""
        SELECT li.path FROM ListingImages li
        JOIN Materials m ON li.material_id = m.id
        JOIN Sites s ON m.site_id = s.id
        WHERE s.user_id = ?
    """, (user_id,)).fetchall()
    for img in img_rows:
        delete_image_file(img['path'])

    # 2. Notify counterparties on active exchanges before cascade delete
    pending_txs = conn.execute("""
        SELECT requester_user_id, seller_user_id FROM Transactions
        WHERE (requester_user_id = ? OR seller_user_id = ?)
          AND status IN ('Pending', 'Accepted')
    """, (user_id, user_id)).fetchall()
    for tx in pending_txs:
        other_uid = tx['seller_user_id'] if tx['requester_user_id'] == user_id else tx['requester_user_id']
        if other_uid != user_id:
            conn.execute("""
                INSERT INTO Notifications (user_id, title, message, link)
                VALUES (?, 'Exchange Cancelled', 'An exchange was cancelled because the account was removed.', '/exchanges')
            """, (other_uid,))

    # 3. Delete user (cascades Sites, Materials, ListingImages, Requests, Transactions, Inquiries, Favorites, Notifications, PasswordResets)
    conn.execute("DELETE FROM Users WHERE id = ?", (user_id,))
    conn.commit()
    flash(f"User account #{user_id} ({target['name']}) permanently removed.", "info")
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
