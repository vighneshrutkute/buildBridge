"""listings.py – Blueprint for browsing, viewing, and managing surplus material listings."""
import time
from flask import Blueprint, render_template, request, redirect, url_for, flash, g, jsonify, abort
from db import get_db
from security import login_required, csrf_protect
from images import process_and_save_image, delete_image_file
from dsa.geo import city_distance_km, format_city_distance
from dsa.sorting import merge_sort
from locations import find_city, find_city_by_name, resolve_form_site

def _enforce_cement_unit(conn, category_id, material_name, unit):
    """Force unit='bags' whenever category or material is cement."""
    is_cement = 'cement' in (material_name or '').lower()
    if category_id and not is_cement:
        row = conn.execute("SELECT slug FROM Categories WHERE id = ?", (category_id,)).fetchone()
        if row and 'cement' in row['slug'].lower():
            is_cement = True
    return 'bags' if is_cement else unit

bp = Blueprint('listings', __name__, url_prefix='/listings')

@bp.route('', methods=['GET'])
def browse():
    """Browse and filter surplus materials."""
    conn = get_db()

    category_slug = request.args.get('category', '').strip()
    material_query = request.args.get('q', '').strip()
    condition = request.args.get('condition', '').strip()
    min_price = request.args.get('min_price', type=float)
    max_price = request.args.get('max_price', type=float)
    min_qty = request.args.get('min_qty', type=int)
    city = request.args.get('city', '').strip()
    sort_by = request.args.get('sort', 'newest')
    view_mode = request.args.get('view', 'grid')  # 'grid' or 'list'
    near_state = request.args.get('near_state', '').strip()
    if 'near_city' in request.args:
        near_city = request.args.get('near_city', '').strip()
    elif g.user:
        near_city = (g.user['city'] or '').strip()
    else:
        near_city = ''
    dist_filter = request.args.get('dist', '').strip()

    ref_city_entry = find_city(near_state, near_city) if near_state else find_city_by_name(near_city)
    if ref_city_entry:
        near_city = ref_city_entry['name']
        if not near_state:
            near_state = ref_city_entry['state']

    # Base query for active listings
    sql = """
        SELECT m.*, s.name as site_name, s.city as site_city, s.state as site_state,
               s.latitude, s.longitude,
               c.name as category_name, c.slug as category_slug, c.icon as category_icon,
               u.name as seller_name, u.organisation as seller_org,
               (SELECT path FROM ListingImages WHERE material_id = m.id AND is_primary = 1 LIMIT 1) as primary_image
        FROM Materials m
        JOIN Sites s ON m.site_id = s.id
        JOIN Users u ON s.user_id = u.id
        JOIN Categories c ON m.category_id = c.id
        WHERE m.status = 'Active'
    """
    params = []

    if category_slug:
        sql += " AND c.slug = ?"
        params.append(category_slug)

    if material_query:
        sql += " AND (m.title LIKE ? OR m.material_name LIKE ? OR m.description LIKE ?)"
        wildcard = f"%{material_query}%"
        params.extend([wildcard, wildcard, wildcard])

    if condition and condition.upper() != "ANY":
        sql += " AND m.condition = ?"
        params.append(condition.upper())

    if min_price is not None:
        sql += " AND m.price_per_unit >= ?"
        params.append(min_price)

    if max_price is not None:
        sql += " AND m.price_per_unit <= ?"
        params.append(max_price)

    if min_qty is not None:
        sql += " AND m.quantity >= ?"
        params.append(min_qty)

    if city:
        sql += " AND s.city LIKE ?"
        params.append(f"%{city}%")

    # SQL sort
    if sort_by == 'price_asc':
        sql += " ORDER BY m.price_per_unit ASC, m.id DESC"
    elif sort_by == 'price_desc':
        sql += " ORDER BY m.price_per_unit DESC, m.id DESC"
    elif sort_by == 'qty_desc':
        sql += " ORDER BY m.quantity DESC, m.id DESC"
    else:  # newest
        sql += " ORDER BY m.id DESC"

    cur = conn.execute(sql, params)
    raw_listings = [dict(r) for r in cur.fetchall()]

    # Compute consistent city-to-city distance & apply distance filter using shared DSA code
    max_dist_km = int(dist_filter) if dist_filter.isdigit() else None
    processed_listings = []
    for item in raw_listings:
        dist = None
        if ref_city_entry:
            dist = city_distance_km(ref_city_entry['lat'], ref_city_entry['lng'], item['latitude'], item['longitude'])
        item['distance'] = dist
        item['distance_label'] = format_city_distance(dist)

        if max_dist_km is not None and dist is not None and dist > max_dist_km:
            continue
        item.pop('latitude', None)
        item.pop('longitude', None)
        processed_listings.append(item)

    if sort_by == 'distance_asc' and ref_city_entry:
        processed_listings = merge_sort(
            processed_listings,
            key=lambda x: (
                x['distance'] if x['distance'] is not None else 999999,
                -int(x['quantity']),
                int(x['id']),
            ),
            reverse=False,
        )

    # Fetch all categories for filter sidebar
    cur_cats = conn.execute("SELECT * FROM Categories ORDER BY name ASC")
    categories = cur_cats.fetchall()

    # Fetch unique cities for filter dropdown
    cur_cities = conn.execute("SELECT DISTINCT city FROM Sites ORDER BY city ASC")
    cities = [r['city'] for r in cur_cities.fetchall()]

    # Fetch user favorites if logged in
    user_fav_ids = set()
    if g.user:
        cur_favs = conn.execute("SELECT material_id FROM Favorites WHERE user_id = ?", (g.user['id'],))
        user_fav_ids = {r['material_id'] for r in cur_favs.fetchall()}

    return render_template(
        'listings/browse.html',
        listings=processed_listings,
        categories=categories,
        cities=cities,
        selected_category=category_slug,
        query=material_query,
        selected_condition=condition,
        min_price=min_price,
        max_price=max_price,
        min_qty=min_qty,
        selected_city=city,
        sort_by=sort_by,
        view_mode=view_mode,
        user_fav_ids=user_fav_ids,
        near_state=near_state,
        near_city=near_city,
        dist_filter=dist_filter,
        ref_city_active=bool(ref_city_entry),
    )

@bp.route('/<int:listing_id>', methods=['GET'])
def detail(listing_id):
    """View full listing details, specs, location, and photos."""
    conn = get_db()
    cur = conn.execute("""
        SELECT m.*, s.name as site_name, s.address as site_address, s.pincode as site_pincode,
               s.city as site_city, s.state as site_state, s.contact as site_contact,
               c.name as category_name, c.slug as category_slug, c.icon as category_icon,
               u.id as seller_user_id, u.name as seller_name, u.email as seller_email,
               u.phone as seller_phone, u.organisation as seller_org
        FROM Materials m
        JOIN Sites s ON m.site_id = s.id
        JOIN Users u ON s.user_id = u.id
        JOIN Categories c ON m.category_id = c.id
        WHERE m.id = ?
    """, (listing_id,))
    listing = cur.fetchone()

    if not listing:
        abort(404)

    # Fetch images
    cur_imgs = conn.execute(
        "SELECT path, is_primary FROM ListingImages WHERE material_id = ? ORDER BY is_primary DESC, id ASC",
        (listing_id,)
    )
    images = cur_imgs.fetchall()

    # Check if saved by current user
    is_saved = False
    if g.user:
        cur_fav = conn.execute(
            "SELECT 1 FROM Favorites WHERE user_id = ? AND material_id = ?",
            (g.user['id'], listing_id)
        )
        is_saved = bool(cur_fav.fetchone())

    # Fetch related listings in same category
    cur_rel = conn.execute("""
        SELECT m.*, s.city as site_city, s.state as site_state,
               c.name as category_name, c.slug as category_slug, c.icon as category_icon,
               (SELECT path FROM ListingImages WHERE material_id = m.id AND is_primary = 1 LIMIT 1) as primary_image
        FROM Materials m
        JOIN Sites s ON m.site_id = s.id
        JOIN Categories c ON m.category_id = c.id
        WHERE m.category_id = ? AND m.id != ? AND m.status = 'Active'
        ORDER BY m.id DESC LIMIT 4
    """, (listing['category_id'], listing_id))
    related = cur_rel.fetchall()

    return render_template(
        'listings/detail.html',
        listing=dict(listing),
        images=images,
        is_saved=is_saved,
        related=related,
        current_time=int(time.time()),
    )

@bp.route('/new', methods=['GET', 'POST'])
@login_required
@csrf_protect
def create():
    """Post new surplus material listing with photo upload."""
    conn = get_db()

    # Get user's sites (without exposing internal coordinates)
    cur_sites = conn.execute("SELECT id, name, address, pincode, city, state FROM Sites WHERE user_id = ? ORDER BY id ASC", (g.user['id'],))
    sites = [dict(r) for r in cur_sites.fetchall()]

    if not sites and not (request.method == 'POST' and request.form.get('city')):
        flash("Please add a construction site or yard to your profile first.", "warning")
        return redirect(url_for('auth.profile'))

    cur_cats = conn.execute("SELECT * FROM Categories ORDER BY name ASC")
    categories = cur_cats.fetchall()

    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        category_id = request.form.get('category_id', type=int)
        material_name = request.form.get('material_name', '').strip()
        description = request.form.get('description', '').strip()
        quantity = request.form.get('quantity', type=int)
        unit = _enforce_cement_unit(conn, category_id, material_name, request.form.get('unit', 'pieces').strip())
        price_per_unit = request.form.get('price_per_unit', type=float)
        condition = request.form.get('condition', 'GOOD').strip().upper()
        allow_partial = 1 if request.form.get('allow_partial') else 0
        min_order = request.form.get('min_order', 1, type=int)
        show_phone_publicly = 1 if request.form.get('show_phone_publicly') else 0

        site_id, site_err = resolve_form_site(conn, g.user['id'], request.form, fallback_phone=g.user['phone'] or '')

        if site_err:
            flash(site_err, 'danger')
        elif not (title and site_id and category_id and material_name and quantity is not None and price_per_unit is not None):
            flash('All required fields must be filled.', 'danger')
        elif quantity <= 0:
            flash('Quantity must be greater than zero.', 'danger')
        elif price_per_unit < 0:
            flash('Price per unit cannot be negative.', 'danger')
        elif condition not in ('NEW', 'GOOD', 'FAIR', 'SALVAGED'):
            flash('Invalid condition specified.', 'danger')
        else:
            try:
                cur = conn.execute("""
                    INSERT INTO Materials (site_id, category_id, title, material_name, description,
                                           quantity, unit, price_per_unit, condition, allow_partial, min_order, show_phone_publicly, status)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Active')
                """, (site_id, category_id, title, material_name, description, quantity, unit, price_per_unit, condition, allow_partial, min_order, show_phone_publicly))
                material_id = cur.lastrowid

                # Handle up to 3 image uploads
                uploaded_files = request.files.getlist('images')[:3]
                primary_assigned = False
                for f in uploaded_files:
                    if f and f.filename:
                        saved_path = process_and_save_image(f)
                        if saved_path:
                            is_prim = 1 if not primary_assigned else 0
                            conn.execute("""
                                INSERT INTO ListingImages (material_id, path, is_primary)
                                VALUES (?, ?, ?)
                            """, (material_id, saved_path, is_prim))
                            primary_assigned = True

                conn.commit()
                flash('Your surplus material has been listed successfully!', 'success')
                return redirect(url_for('listings.detail', listing_id=material_id))
            except Exception as e:
                conn.rollback()
                flash(f"Error creating listing: {e}", "danger")

    return render_template('listings/new.html', sites=sites, categories=categories)

@bp.route('/<int:listing_id>/edit', methods=['GET', 'POST'])
@login_required
@csrf_protect
def edit(listing_id):
    """Edit existing listing owned by user."""
    conn = get_db()
    cur = conn.execute("""
        SELECT m.*, s.user_id as owner_id, s.state as site_state, s.city as site_city,
               s.address as site_address, s.pincode as site_pincode
        FROM Materials m
        JOIN Sites s ON m.site_id = s.id
        WHERE m.id = ?
    """, (listing_id,))
    listing = cur.fetchone()

    if not listing:
        abort(404)
    if listing['owner_id'] != g.user['id'] and not g.user['is_admin']:
        abort(403)

    cur_sites = conn.execute("SELECT id, name, address, pincode, city, state FROM Sites WHERE user_id = ?", (g.user['id'],))
    sites = [dict(r) for r in cur_sites.fetchall()]
    cur_cats = conn.execute("SELECT * FROM Categories ORDER BY name ASC")
    categories = cur_cats.fetchall()

    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        category_id = request.form.get('category_id', type=int)
        material_name = request.form.get('material_name', '').strip()
        description = request.form.get('description', '').strip()
        quantity = request.form.get('quantity', type=int)
        unit = _enforce_cement_unit(conn, category_id, material_name, request.form.get('unit', 'pieces').strip())
        price_per_unit = request.form.get('price_per_unit', type=float)
        condition = request.form.get('condition', 'GOOD').strip().upper()
        allow_partial = 1 if request.form.get('allow_partial') else 0
        min_order = request.form.get('min_order', 1, type=int)
        show_phone_publicly = 1 if request.form.get('show_phone_publicly') else 0

        site_err = None
        new_site_id = listing['site_id']
        if any(k in request.form for k in ('state', 'city', 'address')):
            new_site_id, site_err = resolve_form_site(
                conn, listing['owner_id'],
                {**request.form, 'site_id': str(listing['site_id'])},
                fallback_phone=g.user['phone'] or '',
            )

        if site_err:
            flash(site_err, 'danger')
        elif not (title and category_id and material_name and quantity is not None and price_per_unit is not None):
            flash('All required fields must be filled.', 'danger')
        else:
            conn.execute("""
                UPDATE Materials
                SET site_id = ?, title = ?, category_id = ?, material_name = ?, description = ?,
                    quantity = ?, unit = ?, price_per_unit = ?, condition = ?,
                    allow_partial = ?, min_order = ?, show_phone_publicly = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (new_site_id, title, category_id, material_name, description, quantity, unit, price_per_unit, condition, allow_partial, min_order, show_phone_publicly, listing_id))

            # Handle extra image uploads
            uploaded_files = request.files.getlist('images')[:3]
            for f in uploaded_files:
                if f and f.filename:
                    saved_path = process_and_save_image(f)
                    if saved_path:
                        conn.execute("INSERT INTO ListingImages (material_id, path, is_primary) VALUES (?, ?, 0)", (listing_id, saved_path))

            conn.commit()
            flash('Listing updated successfully.', 'success')
            return redirect(url_for('listings.detail', listing_id=listing_id))

    return render_template('listings/edit.html', listing=dict(listing), sites=sites, categories=categories)

@bp.route('/<int:listing_id>/toggle-status', methods=['POST'])
@login_required
@csrf_protect
def toggle_status(listing_id):
    """Toggle listing between Active and Paused."""
    conn = get_db()
    cur = conn.execute("""
        SELECT m.id, m.status, s.user_id as owner_id
        FROM Materials m
        JOIN Sites s ON m.site_id = s.id
        WHERE m.id = ?
    """, (listing_id,))
    listing = cur.fetchone()

    if not listing:
        abort(404)
    if listing['owner_id'] != g.user['id'] and not g.user['is_admin']:
        abort(403)

    new_status = 'Paused' if listing['status'] == 'Active' else 'Active'
    conn.execute("UPDATE Materials SET status = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?", (new_status, listing_id))
    conn.commit()
    flash(f"Listing status changed to {new_status}.", "info")
    return redirect(request.referrer or url_for('listings.my_listings'))

@bp.route('/<int:listing_id>/delete', methods=['POST'])
@login_required
@csrf_protect
def delete(listing_id):
    """Soft-delete a listing."""
    conn = get_db()
    cur = conn.execute("""
        SELECT m.id, s.user_id as owner_id
        FROM Materials m
        JOIN Sites s ON m.site_id = s.id
        WHERE m.id = ?
    """, (listing_id,))
    listing = cur.fetchone()

    if not listing:
        abort(404)
    if listing['owner_id'] != g.user['id'] and not g.user['is_admin']:
        abort(403)

    # Delete uploaded image files from disk for deleted listing
    img_rows = conn.execute("SELECT path FROM ListingImages WHERE material_id = ?", (listing_id,)).fetchall()
    for ir in img_rows:
        delete_image_file(ir['path'])
    conn.execute("DELETE FROM ListingImages WHERE material_id = ?", (listing_id,))
    conn.execute("UPDATE Materials SET status = 'Deleted', updated_at = CURRENT_TIMESTAMP WHERE id = ?", (listing_id,))
    conn.commit()
    flash("Listing deleted.", "info")
    return redirect(url_for('listings.my_listings'))

@bp.route('/my', methods=['GET'])
@login_required
def my_listings():
    """Listings posted by current user."""
    conn = get_db()
    status_filter = request.args.get('status', 'All')

    sql = """
        SELECT m.*, s.name as site_name, s.city as site_city,
               c.name as category_name, c.icon as category_icon,
               (SELECT path FROM ListingImages WHERE material_id = m.id AND is_primary = 1 LIMIT 1) as primary_image,
               (SELECT COUNT(*) FROM Transactions WHERE material_id = m.id AND status = 'Pending') as pending_exchanges
        FROM Materials m
        JOIN Sites s ON m.site_id = s.id
        JOIN Categories c ON m.category_id = c.id
        WHERE s.user_id = ? AND m.status != 'Deleted'
    """
    params = [g.user['id']]

    if status_filter != 'All':
        sql += " AND m.status = ?"
        params.append(status_filter)

    sql += " ORDER BY m.id DESC"
    cur = conn.execute(sql, params)
    listings = cur.fetchall()

    return render_template('listings/my_listings.html', listings=listings, current_status=status_filter)

@bp.route('/<int:listing_id>/favorite', methods=['POST'])
@login_required
@csrf_protect
def toggle_favorite(listing_id):
    """Toggle saved/favorite state."""
    conn = get_db()
    cur = conn.execute("SELECT id FROM Favorites WHERE user_id = ? AND material_id = ?", (g.user['id'], listing_id))
    existing = cur.fetchone()

    if existing:
        conn.execute("DELETE FROM Favorites WHERE id = ?", (existing['id'],))
        conn.commit()
        saved = False
        flash('Removed from saved listings.', 'info')
    else:
        conn.execute("INSERT INTO Favorites (user_id, material_id) VALUES (?, ?)", (g.user['id'], listing_id))
        conn.commit()
        saved = True
        flash('Saved to your favorites!', 'success')

    if request.is_json or request.headers.get('Accept') == 'application/json':
        return jsonify({"saved": saved})
    return redirect(request.referrer or url_for('listings.detail', listing_id=listing_id))

@bp.route('/saved', methods=['GET'])
@login_required
def saved_listings():
    """View user's saved / bookmarked listings."""
    conn = get_db()
    cur = conn.execute("""
        SELECT m.*, s.name as site_name, s.city as site_city,
               c.name as category_name, c.icon as category_icon,
               (SELECT path FROM ListingImages WHERE material_id = m.id AND is_primary = 1 LIMIT 1) as primary_image
        FROM Favorites f
        JOIN Materials m ON f.material_id = m.id
        JOIN Sites s ON m.site_id = s.id
        JOIN Categories c ON m.category_id = c.id
        WHERE f.user_id = ? AND m.status != 'Deleted'
        ORDER BY f.id DESC
    """, (g.user['id'],))
    favorites = cur.fetchall()
    return render_template('listings/saved.html', listings=favorites)
