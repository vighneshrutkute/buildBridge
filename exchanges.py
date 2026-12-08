"""exchanges.py – Blueprint for atomic material exchanges and transaction lifecycle."""
import json
from flask import Blueprint, render_template, request, redirect, url_for, flash, g, abort, jsonify
from db import get_db
from security import login_required, csrf_protect

bp = Blueprint('exchanges', __name__, url_prefix='/exchanges')

@bp.route('', methods=['GET'])
@login_required
def index():
    """List incoming and outgoing exchange requests with status tabs."""
    conn = get_db()
    active_tab = request.args.get('tab', 'incoming')  # 'incoming' or 'outgoing'
    status_filter = request.args.get('status', 'All')

    user_id = g.user['id']

    # Query incoming exchanges (where user is the seller)
    sql_in = """
        SELECT t.*, m.title as material_title, m.unit as material_unit, m.price_per_unit,
               s.name as seller_site_name, s.city as seller_city,
               req_u.name as requester_name, req_u.phone as requester_phone,
               req_u.email as requester_email, req_u.organisation as requester_org
        FROM Transactions t
        JOIN Materials m ON t.material_id = m.id
        JOIN Sites s ON m.site_id = s.id
        JOIN Users req_u ON t.requester_user_id = req_u.id
        WHERE t.seller_user_id = ?
    """
    params_in = [user_id]
    if status_filter != 'All':
        sql_in += " AND t.status = ?"
        params_in.append(status_filter)
    sql_in += " ORDER BY t.id DESC"

    # Query outgoing exchanges (where user is the requester)
    sql_out = """
        SELECT t.*, m.title as material_title, m.unit as material_unit, m.price_per_unit,
               s.name as seller_site_name, s.city as seller_city,
               sel_u.name as seller_name, sel_u.phone as seller_phone,
               sel_u.email as seller_email, sel_u.organisation as seller_org
        FROM Transactions t
        JOIN Materials m ON t.material_id = m.id
        JOIN Sites s ON m.site_id = s.id
        JOIN Users sel_u ON t.seller_user_id = sel_u.id
        WHERE t.requester_user_id = ?
    """
    params_out = [user_id]
    if status_filter != 'All':
        sql_out += " AND t.status = ?"
        params_out.append(status_filter)
    sql_out += " ORDER BY t.id DESC"

    cur_in = conn.execute(sql_in, params_in)
    incoming = cur_in.fetchall()

    cur_out = conn.execute(sql_out, params_out)
    outgoing = cur_out.fetchall()

    # Counts for badges
    c_in = conn.execute("SELECT COUNT(*) FROM Transactions WHERE seller_user_id = ? AND status = 'Pending'", (user_id,)).fetchone()[0]
    c_out = conn.execute("SELECT COUNT(*) FROM Transactions WHERE requester_user_id = ? AND status = 'Pending'", (user_id,)).fetchone()[0]

    return render_template(
        'exchanges/index.html',
        incoming=incoming,
        outgoing=outgoing,
        active_tab=active_tab,
        status_filter=status_filter,
        pending_in_count=c_in,
        pending_out_count=c_out,
    )

@bp.route('/create', methods=['POST'])
@login_required
@csrf_protect
def create():
    """Create one or more exchange requests in a single atomic database transaction.

    Supports:
      - Single item exchange from listing page
      - Multi-supplier plan from Smart Suggestions UI
    """
    conn = get_db()
    allocations_json = request.form.get('allocations')
    request_id = request.form.get('request_id', type=int)
    notes = request.form.get('notes', '').strip()

    allocations = []
    if allocations_json:
        try:
            allocations = json.loads(allocations_json)
        except Exception:
            flash("Invalid allocation payload.", "danger")
            return redirect(request.referrer or url_for('exchanges.index'))
    else:
        # Single listing form submission
        mat_id = request.form.get('material_id', type=int)
        alloc_qty = request.form.get('allocated_quantity', type=int)
        if mat_id and alloc_qty:
            allocations.append({"material_id": mat_id, "allocated_quantity": alloc_qty})

    if not allocations:
        flash("No materials selected for exchange.", "warning")
        return redirect(request.referrer or url_for('exchanges.index'))

    # Atomic transaction execution
    try:
        conn.execute("BEGIN IMMEDIATE")
        created_count = 0

        for alloc in allocations:
            mid = int(alloc.get("material_id") or alloc.get("id"))
            qty = int(alloc.get("allocated_quantity", 0))

            if qty <= 0:
                continue

            cur_mat = conn.execute("""
                SELECT m.id, m.title, m.quantity, m.price_per_unit, m.unit, m.status,
                       s.user_id as seller_user_id, s.name as site_name, u.name as seller_name
                FROM Materials m
                JOIN Sites s ON m.site_id = s.id
                JOIN Users u ON s.user_id = u.id
                WHERE m.id = ?
            """, (mid,))
            mat = cur_mat.fetchone()

            if not mat:
                raise ValueError(f"Material #{mid} does not exist.")
            if mat['seller_user_id'] == g.user['id']:
                raise ValueError(f"You cannot request an exchange on your own listing ('{mat['title']}').")
            if mat['status'] != 'Active':
                raise ValueError(f"Material '{mat['title']}' is no longer active.")
            if mat['quantity'] < qty:
                raise ValueError(f"Requested {qty} {mat['unit']} of '{mat['title']}', but only {mat['quantity']} available.")

            total_price = round(qty * float(mat['price_per_unit']), 2)

            # Insert Transaction row
            cur_tx = conn.execute("""
                INSERT INTO Transactions (material_id, request_id, requester_user_id, seller_user_id,
                                          allocated_quantity, total_price, status, notes)
                VALUES (?, ?, ?, ?, ?, ?, 'Pending', ?)
            """, (mid, request_id, g.user['id'], mat['seller_user_id'], qty, total_price, notes))
            tx_id = cur_tx.lastrowid

            # Create in-app notification for the seller
            conn.execute("""
                INSERT INTO Notifications (user_id, title, message, link)
                VALUES (?, ?, ?, ?)
            """, (
                mat['seller_user_id'],
                "New Exchange Request",
                f"{g.user['name']} requested {qty} {mat['unit']} of {mat['title']} (₹{total_price:,.2f}).",
                url_for('exchanges.index', tab='incoming')
            ))

            created_count += 1

        # Notify requester
        conn.execute("""
            INSERT INTO Notifications (user_id, title, message, link)
            VALUES (?, ?, ?, ?)
        """, (
            g.user['id'],
            "Exchange Requests Sent",
            f"Successfully dispatched exchange requests to {created_count} supplier(s).",
            url_for('exchanges.index', tab='outgoing')
        ))

        conn.commit()
        flash(f"Successfully created {created_count} exchange request(s)!", "success")
        return redirect(url_for('exchanges.index', tab='outgoing'))

    except Exception as e:
        conn.rollback()
        flash(f"Failed to process exchange: {e}", "danger")
        return redirect(request.referrer or url_for('exchanges.index'))

@bp.route('/<int:tx_id>/accept', methods=['POST'])
@login_required
@csrf_protect
def accept(tx_id):
    """Seller accepts pending exchange request."""
    conn = get_db()
    try:
        conn.execute("BEGIN IMMEDIATE")
        cur = conn.execute("""
            SELECT t.*, m.title as material_title, m.unit as material_unit
            FROM Transactions t
            JOIN Materials m ON t.material_id = m.id
            WHERE t.id = ?
        """, (tx_id,))
        tx = cur.fetchone()

        if not tx:
            abort(404)
        if tx['seller_user_id'] != g.user['id'] and not g.user['is_admin']:
            abort(403)
        if tx['status'] != 'Pending':
            flash(f"Transaction is already {tx['status']}.", "warning")
            return redirect(url_for('exchanges.index'))

        conn.execute("UPDATE Transactions SET status = 'Accepted', updated_at = CURRENT_TIMESTAMP WHERE id = ?", (tx_id,))

        # Notify buyer
        conn.execute("""
            INSERT INTO Notifications (user_id, title, message, link)
            VALUES (?, ?, ?, ?)
        """, (
            tx['requester_user_id'],
            "Exchange Request Accepted!",
            f"Seller accepted your request for {tx['allocated_quantity']} {tx['material_unit']} of {tx['material_title']}.",
            url_for('exchanges.index', tab='outgoing')
        ))

        conn.commit()
        flash("Exchange request accepted! Please coordinate collection/transport.", "success")
    except Exception as e:
        conn.rollback()
        flash(f"Error accepting exchange: {e}", "danger")

    return redirect(url_for('exchanges.index', tab='incoming'))

@bp.route('/<int:tx_id>/complete', methods=['POST'])
@login_required
@csrf_protect
def complete(tx_id):
    """Mark exchange completed, atomically deducting inventory quantity."""
    conn = get_db()
    try:
        conn.execute("BEGIN IMMEDIATE")
        cur = conn.execute("""
            SELECT t.*, m.id as mat_id, m.title as material_title, m.quantity as current_stock,
                   m.unit as material_unit
            FROM Transactions t
            JOIN Materials m ON t.material_id = m.id
            WHERE t.id = ?
        """, (tx_id,))
        tx = cur.fetchone()

        if not tx:
            abort(404)
        if tx['seller_user_id'] != g.user['id'] and tx['requester_user_id'] != g.user['id'] and not g.user['is_admin']:
            abort(403)
        if tx['status'] != 'Accepted':
            flash("Only accepted exchanges can be marked completed.", "warning")
            return redirect(url_for('exchanges.index'))

        # Update transaction status
        conn.execute("UPDATE Transactions SET status = 'Completed', updated_at = CURRENT_TIMESTAMP WHERE id = ?", (tx_id,))

        # Deduct quantity from listing
        alloc = tx['allocated_quantity']
        mat_id = tx['mat_id']
        new_qty = max(0, tx['current_stock'] - alloc)

        if new_qty == 0:
            conn.execute("UPDATE Materials SET quantity = 0, status = 'Sold Out', updated_at = CURRENT_TIMESTAMP WHERE id = ?", (mat_id,))
        else:
            conn.execute("UPDATE Materials SET quantity = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?", (new_qty, mat_id))

        # Check if parent request is fully fulfilled
        if tx['request_id']:
            cur_req = conn.execute("""
                SELECT IFNULL(SUM(allocated_quantity), 0)
                FROM Transactions
                WHERE request_id = ? AND status = 'Completed'
            """, (tx['request_id'],))
            total_fulfilled = cur_req.fetchone()[0]

            cur_needed = conn.execute("SELECT required_quantity FROM Requests WHERE id = ?", (tx['request_id'],))
            req_row = cur_needed.fetchone()
            if req_row and total_fulfilled >= req_row['required_quantity']:
                conn.execute("UPDATE Requests SET status = 'Fulfilled', updated_at = CURRENT_TIMESTAMP WHERE id = ?", (tx['request_id'],))

        # Notifications
        other_user = tx['requester_user_id'] if g.user['id'] == tx['seller_user_id'] else tx['seller_user_id']
        conn.execute("""
            INSERT INTO Notifications (user_id, title, message, link)
            VALUES (?, ?, ?, ?)
        """, (
            other_user,
            "Exchange Completed!",
            f"Exchange #{tx_id} for {tx['material_title']} has been completed and verified.",
            url_for('exchanges.index')
        ))

        conn.commit()
        flash("Exchange marked as completed! Inventory stock updated.", "success")
    except Exception as e:
        conn.rollback()
        flash(f"Error completing transaction: {e}", "danger")

    return redirect(url_for('exchanges.index'))

@bp.route('/inquiries', methods=['GET'])
@login_required
def inquiries_inbox():
    """Seller Inquiries Inbox showing direct questions and guest inquiries."""
    conn = get_db()
    uid = g.user['id']

    cur = conn.execute("""
        SELECT i.*, m.title as material_title, m.unit as material_unit,
               u.name as sender_name, u.phone as sender_phone, u.email as sender_email
        FROM Inquiries i
        JOIN Materials m ON i.material_id = m.id
        LEFT JOIN Users u ON i.sender_user_id = u.id
        WHERE i.receiver_user_id = ?
        ORDER BY i.id DESC
    """, (uid,))
    inquiries = cur.fetchall()

    return render_template('exchanges/inquiries.html', inquiries=inquiries)

@bp.route('/inquiries/<int:inq_id>/status', methods=['POST'])
@login_required
@csrf_protect
def update_inquiry_status(inq_id):
    """Mark an inquiry as Called back or Closed."""
    new_status = request.form.get('status', 'Called back')
    if new_status not in ('New', 'Called back', 'Closed'):
        new_status = 'Called back'

    conn = get_db()
    cur = conn.execute("SELECT receiver_user_id FROM Inquiries WHERE id = ?", (inq_id,))
    row = cur.fetchone()
    if not row or (row['receiver_user_id'] != g.user['id'] and not g.user['is_admin']):
        abort(403)

    conn.execute("UPDATE Inquiries SET status = ? WHERE id = ?", (new_status, inq_id))
    conn.commit()
    flash(f"Inquiry #{inq_id} status updated to '{new_status}'.", "success")
    return redirect(url_for('exchanges.inquiries_inbox'))

@bp.route('/<int:tx_id>/reject', methods=['POST'])
@login_required
@csrf_protect
def reject(tx_id):
    """Seller rejects pending request."""
    conn = get_db()
    cur = conn.execute("SELECT * FROM Transactions WHERE id = ?", (tx_id,))
    tx = cur.fetchone()

    if not tx:
        abort(404)
    if tx['seller_user_id'] != g.user['id'] and not g.user['is_admin']:
        abort(403)

    conn.execute("UPDATE Transactions SET status = 'Rejected', updated_at = CURRENT_TIMESTAMP WHERE id = ?", (tx_id,))
    conn.execute("""
        INSERT INTO Notifications (user_id, title, message, link)
        VALUES (?, 'Exchange Request Declined', 'A seller declined your exchange request.', ?)
    """, (tx['requester_user_id'], url_for('exchanges.index', tab='outgoing')))
    conn.commit()
    flash("Exchange request declined.", "info")
    return redirect(url_for('exchanges.index', tab='incoming'))

@bp.route('/<int:tx_id>/cancel', methods=['POST'])
@login_required
@csrf_protect
def cancel(tx_id):
    """Requester cancels pending request."""
    conn = get_db()
    cur = conn.execute("SELECT * FROM Transactions WHERE id = ?", (tx_id,))
    tx = cur.fetchone()

    if not tx:
        abort(404)
    if tx['requester_user_id'] != g.user['id'] and not g.user['is_admin']:
        abort(403)
    if tx['status'] != 'Pending':
        flash("Cannot cancel an exchange that is already processed.", "warning")
        return redirect(url_for('exchanges.index'))

    conn.execute("UPDATE Transactions SET status = 'Cancelled', updated_at = CURRENT_TIMESTAMP WHERE id = ?", (tx_id,))
    conn.commit()
    flash("Exchange request cancelled.", "info")
    return redirect(url_for('exchanges.index', tab='outgoing'))
