"""requests_bp.py – Blueprint for buyer material requirements and smart matching."""
from flask import Blueprint, render_template, request, redirect, url_for, flash, g, abort, jsonify
from db import get_db
from security import login_required, csrf_protect
from dsa.matching import find_best_plans
from locations import resolve_form_site

bp = Blueprint('requests', __name__, url_prefix='/requests')

@bp.route('', methods=['GET'])
def index():
    """Browse open buyer material requirements."""
    conn = get_db()
    cat_slug = request.args.get('category', '').strip()
    city = request.args.get('city', '').strip()

    sql = """
        SELECT r.*, s.name as site_name, s.city as site_city, s.latitude, s.longitude,
               c.name as category_name, c.slug as category_slug, c.icon as category_icon,
               u.name as requester_name, u.organisation as requester_org
        FROM Requests r
        JOIN Sites s ON r.site_id = s.id
        JOIN Users u ON s.user_id = u.id
        LEFT JOIN Categories c ON r.category_id = c.id
        WHERE r.status = 'Open'
    """
    params = []
    if cat_slug:
        sql += " AND c.slug = ?"
        params.append(cat_slug)
    if city:
        sql += " AND s.city LIKE ?"
        params.append(f"%{city}%")

    sql += " ORDER BY r.id DESC"
    cur = conn.execute(sql, params)
    requests_list = cur.fetchall()

    cur_cats = conn.execute("SELECT * FROM Categories ORDER BY name ASC")
    categories = cur_cats.fetchall()

    return render_template('requests/index.html', requests=requests_list, categories=categories, selected_category=cat_slug, selected_city=city)

@bp.route('/<int:request_id>', methods=['GET'])
def detail(request_id):
    """View requirement details and algorithmic Smart Suggestions."""
    conn = get_db()
    cur = conn.execute("""
        SELECT r.*, s.name as site_name, s.address as site_address, s.city as site_city,
               s.latitude, s.longitude, s.contact as site_contact,
               c.name as category_name, c.icon as category_icon,
               u.id as requester_user_id, u.name as requester_name, u.organisation as requester_org
        FROM Requests r
        JOIN Sites s ON r.site_id = s.id
        JOIN Users u ON s.user_id = u.id
        LEFT JOIN Categories c ON r.category_id = c.id
        WHERE r.id = ?
    """, (request_id,))
    req_row = cur.fetchone()

    if not req_row:
        abort(404)

    # Gather candidate surplus listings for Smart Matching
    cur_candidates = conn.execute("""
        SELECT m.id, m.site_id, s.name as site_name, s.city as site_city,
               s.latitude, s.longitude, s.contact, m.material_name, m.quantity,
               m.unit, m.price_per_unit, m.condition, m.allow_partial, m.min_order,
               s.user_id
        FROM Materials m
        JOIN Sites s ON m.site_id = s.id
        WHERE m.material_name LIKE ? AND m.status = 'Active' AND m.quantity > 0
    """, (f"%{req_row['material_name']}%",))
    candidate_listings = [dict(row) for row in cur_candidates.fetchall()]

    # Run matching engine
    requirement_spec = {
        "material_name": req_row['material_name'],
        "condition": req_row['preferred_condition'],
        "quantity": req_row['required_quantity'],
        "requester_lat": req_row['latitude'],
        "requester_lon": req_row['longitude'],
        "requester_user_id": req_row['requester_user_id'],
        "max_distance_km": req_row['max_distance_km'],
    }
    match_result = find_best_plans(requirement_spec, candidate_listings)

    is_owner = (g.user is not None and g.user['id'] == req_row['requester_user_id'])

    return render_template(
        'requests/detail.html',
        req=dict(req_row),
        plans=match_result['plans'],
        single_fit=match_result['single_fit'],
        is_owner=is_owner,
    )

@bp.route('/new', methods=['GET', 'POST'])
@login_required
@csrf_protect
def create():
    """Post new material requirement."""
    conn = get_db()
    cur_sites = conn.execute("SELECT id, name, address, pincode, city, state FROM Sites WHERE user_id = ? ORDER BY id ASC", (g.user['id'],))
    sites = [dict(r) for r in cur_sites.fetchall()]

    if not sites and not (request.method == 'POST' and request.form.get('city')):
        flash("Please register a site first.", "warning")
        return redirect(url_for('auth.profile'))

    cur_cats = conn.execute("SELECT * FROM Categories ORDER BY name ASC")
    categories = cur_cats.fetchall()

    if request.method == 'POST':
        category_id = request.form.get('category_id', type=int)
        material_name = request.form.get('material_name', '').strip()
        required_quantity = request.form.get('required_quantity', type=int)
        unit = request.form.get('unit', 'pieces').strip()
        is_cement = 'cement' in material_name.lower()
        if category_id and not is_cement:
            c_row = conn.execute("SELECT slug FROM Categories WHERE id = ?", (category_id,)).fetchone()
            if c_row and 'cement' in c_row['slug'].lower():
                is_cement = True
        if is_cement:
            unit = 'bags'
        preferred_condition = request.form.get('preferred_condition', 'GOOD').strip().upper()
        max_distance_km = request.form.get('max_distance_km', 50.0, type=float)
        needed_by = request.form.get('needed_by', '').strip() or None

        site_id, site_err = resolve_form_site(conn, g.user['id'], request.form, fallback_phone=g.user['phone'] or '')

        if site_err:
            flash(site_err, 'danger')
        elif not (site_id and material_name and required_quantity):
            flash('Site, material name, and required quantity are required.', 'danger')
        elif required_quantity <= 0:
            flash('Required quantity must be positive.', 'danger')
        else:
            try:
                cur = conn.execute("""
                    INSERT INTO Requests (site_id, category_id, material_name, required_quantity,
                                          unit, preferred_condition, max_distance_km, needed_by, status)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'Open')
                """, (site_id, category_id, material_name, required_quantity, unit, preferred_condition, max_distance_km, needed_by))
                conn.commit()
                req_id = cur.lastrowid
                flash('Requirement posted! BuildBridge is analyzing available combinations.', 'success')
                return redirect(url_for('requests.detail', request_id=req_id))
            except Exception as e:
                conn.rollback()
                flash(f"Error saving requirement: {e}", "danger")

    return render_template('requests/new.html', sites=sites, categories=categories)

@bp.route('/my', methods=['GET'])
@login_required
def my_requests():
    """View requirements posted by current user."""
    conn = get_db()
    cur = conn.execute("""
        SELECT r.*, s.name as site_name, s.city as site_city,
               c.name as category_name, c.icon as category_icon,
               (SELECT COUNT(*) FROM Transactions WHERE request_id = r.id) as exchange_count
        FROM Requests r
        JOIN Sites s ON r.site_id = s.id
        LEFT JOIN Categories c ON r.category_id = c.id
        WHERE s.user_id = ?
        ORDER BY r.id DESC
    """, (g.user['id'],))
    reqs = cur.fetchall()
    return render_template('requests/my_requests.html', requests=reqs)

@bp.route('/<int:request_id>/cancel', methods=['POST'])
@login_required
@csrf_protect
def cancel(request_id):
    """Cancel an open requirement."""
    conn = get_db()
    cur = conn.execute("""
        SELECT r.id, s.user_id as owner_id
        FROM Requests r
        JOIN Sites s ON r.site_id = s.id
        WHERE r.id = ?
    """, (request_id,))
    row = cur.fetchone()

    if not row:
        abort(404)
    if row['owner_id'] != g.user['id'] and not g.user['is_admin']:
        abort(403)

    conn.execute("UPDATE Requests SET status = 'Cancelled', updated_at = CURRENT_TIMESTAMP WHERE id = ?", (request_id,))
    conn.commit()
    flash("Requirement cancelled.", "info")
    return redirect(url_for('requests.my_requests'))
