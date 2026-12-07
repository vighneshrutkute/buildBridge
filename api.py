"""api.py – JSON REST API for BuildBridge.

Serves dynamic client data, real-time polling updates via ChangeLog,
inquiries, and algorithmic matching.
"""
from flask import Blueprint, jsonify, request, session, g
from db import get_db
from security import login_required, csrf_protect
from dsa.matching import find_best_plans
from dsa.geo import haversine
from dsa.graph import build_corridor_graph, dijkstra_shortest_path

api_bp = Blueprint('api', __name__, url_prefix='/api')

def row_to_dict(row):
    """Convert sqlite3.Row to dictionary."""
    return {k: row[k] for k in row.keys()}

@api_bp.route('/materials', methods=['GET'])
def get_materials():
    """Return JSON list of active materials with site and category metadata."""
    conn = get_db()
    cat_slug = request.args.get('category')
    city = request.args.get('city')
    lat = request.args.get('lat', type=float)
    lon = request.args.get('lon', type=float)
    radius = request.args.get('radius', type=float)

    sql = """
        SELECT m.id, m.site_id, m.category_id, m.title, m.material_name, m.description,
               m.quantity, m.unit, m.price_per_unit, m.condition, m.allow_partial, m.min_order,
               s.name as site_name, s.city as site_city, s.latitude, s.longitude,
               c.name as category_name, c.slug as category_slug, c.icon as category_icon,
               (SELECT path FROM ListingImages WHERE material_id = m.id AND is_primary = 1 LIMIT 1) as primary_image
        FROM Materials m
        JOIN Sites s ON m.site_id = s.id
        JOIN Categories c ON m.category_id = c.id
        WHERE m.status = 'Active'
    """
    params = []
    if cat_slug:
        sql += " AND c.slug = ?"
        params.append(cat_slug)
    if city:
        sql += " AND s.city LIKE ?"
        params.append(f"%{city}%")

    sql += " ORDER BY m.id DESC"
    cur = conn.execute(sql, params)
    materials = [row_to_dict(r) for r in cur.fetchall()]

    if lat is not None and lon is not None:
        for m in materials:
            m['distance'] = round(haversine(lat, lon, m['latitude'], m['longitude']), 2)
        if radius is not None:
            materials = [m for m in materials if m['distance'] <= radius]

    return jsonify(materials)

@api_bp.route('/sites', methods=['GET'])
def get_sites():
    """Return JSON list of construction yards and sites for map visualizer."""
    conn = get_db()
    cur = conn.execute("""
        SELECT s.id, s.name, s.address, s.city, s.state, s.latitude, s.longitude,
               (SELECT COUNT(*) FROM Materials WHERE site_id = s.id AND status = 'Active') as active_listings_count
        FROM Sites s
    """)
    sites = [row_to_dict(r) for r in cur.fetchall()]
    return jsonify(sites)

@api_bp.route('/changes', methods=['GET'])
def get_changes():
    """Real-time polling endpoint returning ChangeLog rows since last known Change_ID."""
    since_id = request.args.get('since', 0, type=int)
    conn = get_db()
    cur = conn.execute("""
        SELECT Change_ID, Table_Name, Record_ID, Action, Changed_At
        FROM ChangeLog
        WHERE Change_ID > ?
        ORDER BY Change_ID ASC
        LIMIT 50
    """, (since_id,))
    changes = [row_to_dict(r) for r in cur.fetchall()]
    return jsonify({
        "changes": changes,
        "latest_id": changes[-1]["Change_ID"] if changes else since_id,
    })

@api_bp.route('/match', methods=['POST'])
def post_match():
    """Execute matching pipeline.

    Public/User access returns ONLY `plans` and `single_fit`.
    Judge session returns full 6-stage `steps` trace.
    """
    data = request.get_json(silent=True) or {}
    material = data.get('material') or data.get('material_name')
    quantity = data.get('quantity')
    condition = data.get('condition', 'GOOD')
    lat = data.get('lat')
    lon = data.get('lon')
    site_id = data.get('requester_site_id')

    if not (material and quantity):
        return jsonify({'error': 'material and quantity are required'}), 400

    conn = get_db()

    # If requester_site_id provided, lookup its coordinates
    if site_id and (lat is None or lon is None):
        cur_site = conn.execute("SELECT latitude, longitude FROM Sites WHERE id = ?", (site_id,))
        row = cur_site.fetchone()
        if row:
            lat, lon = row['latitude'], row['longitude']

    if lat is None or lon is None:
        # Default to India geographical center if unspecified
        lat, lon = 22.5000, 79.0000

    # Gather matching candidate listings
    cur_mat = conn.execute("""
        SELECT m.id, m.site_id, s.name as site_name, s.city as site_city,
               s.latitude, s.longitude, m.material_name, m.quantity,
               m.price_per_unit, m.condition, m.allow_partial, m.min_order
        FROM Materials m
        JOIN Sites s ON m.site_id = s.id
        WHERE m.material_name LIKE ? AND m.status = 'Active' AND m.quantity > 0
    """, (f"%{material}%",))
    candidates = [row_to_dict(r) for r in cur_mat.fetchall()]

    req_spec = {
        "material_name": material,
        "condition": condition,
        "quantity": int(quantity),
        "requester_lat": float(lat),
        "requester_lon": float(lon),
    }

    result = find_best_plans(req_spec, candidates)

    response = {
        "plans": result["plans"],
        "single_fit": result["single_fit"],
    }

    # Expose pipeline steps ONLY to authenticated Judge sessions
    if session.get('judge'):
        response["steps"] = result["steps"]

    return jsonify(response)

# In-memory tracking for guest inquiries abuse prevention
# Limit: 3 inquiries per hour per IP, 1 per listing per phone per hour
GUEST_INQUIRY_IP_LOG = {}
GUEST_INQUIRY_PHONE_LOG = {}

@api_bp.route('/guest-inquiry', methods=['POST'])
@csrf_protect
def guest_inquiry():
    """Submit inquiry without user account.
    Enforces honeypot, minimum submission duration, IP and phone rate limits.
    """
    import re
    import time
    from datetime import datetime

    now = time.time()
    client_ip = request.remote_addr or 'unknown'

    # 1. Anti-spam Honeypot Check
    honeypot = request.form.get('fax_number', '').strip()
    if honeypot:
        # Silently reject bot submission
        return jsonify({'reference': 'BB-IGN-000'}), 200

    # 2. Minimum Time-to-Submit Check (must take >= 1.5 seconds)
    try:
        rendered_time = float(request.form.get('_rendered_time', 0))
        if now - rendered_time < 1.2:
            return jsonify({'error': 'Submission was too fast. Please take your time.'}), 400
    except (TypeError, ValueError):
        pass

    # 3. IP Rate Limiting (3 per hour)
    ip_history = [t for t in GUEST_INQUIRY_IP_LOG.get(client_ip, []) if now - t < 3600]
    if len(ip_history) >= 3:
        return jsonify({'error': 'Rate limit exceeded: Maximum 3 inquiries per hour from this connection.'}), 429
    ip_history.append(now)
    GUEST_INQUIRY_IP_LOG[client_ip] = ip_history

    # 4. Form validation
    name = request.form.get('name', '').strip()
    phone = request.form.get('phone', '').strip().replace(" ", "").replace("-", "")
    email = request.form.get('email', '').strip().lower() or None
    message = request.form.get('message', '').strip()
    material_id = request.form.get('material_id', type=int)
    qty_needed = request.form.get('quantity_needed', type=int)

    if not (name and phone and message and material_id):
        return jsonify({'error': 'Name, phone, message, and material ID are required.'}), 400

    if not re.match(r'^[6-9]\d{9}$', phone):
        return jsonify({'error': 'Please enter a valid 10-digit Indian mobile number starting with 6-9.'}), 400

    if len(message) > 400:
        return jsonify({'error': 'Message cannot exceed 400 characters.'}), 400

    # 5. Phone Rate Limiting (1 inquiry per listing per phone per hour)
    phone_key = f"{phone}:{material_id}"
    last_phone_time = GUEST_INQUIRY_PHONE_LOG.get(phone_key, 0)
    if now - last_phone_time < 3600:
        return jsonify({'error': 'An inquiry has already been sent for this listing from this mobile number.'}), 429
    GUEST_INQUIRY_PHONE_LOG[phone_key] = now

    # 6. Database record and seller notification
    conn = get_db()
    cur = conn.execute("""
        SELECT m.title, s.user_id as seller_user_id
        FROM Materials m
        JOIN Sites s ON m.site_id = s.id
        WHERE m.id = ?
    """, (material_id,))
    row = cur.fetchone()

    if not row:
        return jsonify({'error': 'Listing not found.'}), 404

    seller_id = row['seller_user_id']
    cur_ins = conn.execute("""
        INSERT INTO Inquiries (material_id, sender_user_id, receiver_user_id, message, guest_name, guest_phone, guest_email, quantity_needed, status)
        VALUES (?, NULL, ?, ?, ?, ?, ?, ?, 'New')
    """, (material_id, seller_id, message, name, phone, email, qty_needed))

    inq_id = cur_ins.lastrowid

    # Create seller notification
    conn.execute("""
        INSERT INTO Notifications (user_id, title, message, link)
        VALUES (?, 'New Guest Inquiry', ?, ?)
    """, (
        seller_id,
        f"Guest inquiry from {name} ({phone}) for '{row['title']}': \"{message[:60]}...\"",
        f"/exchanges/inquiries"
    ))
    conn.commit()

    ref_number = f"BB-INQ-{inq_id:04d}"
    return jsonify({
        'status': 'success',
        'reference': ref_number,
        'message': 'Your inquiry has been delivered directly to the seller.'
    }), 201

@api_bp.route('/inquiries', methods=['POST'])
@login_required
@csrf_protect
def send_inquiry():
    """Send direct message on a listing."""
    data = request.get_json(silent=True) or request.form
    material_id = data.get('material_id', type=int)
    message = data.get('message', '').strip()

    if not (material_id and message):
        return jsonify({'error': 'material_id and message are required'}), 400

    conn = get_db()
    cur = conn.execute("""
        SELECT m.title, s.user_id as seller_user_id
        FROM Materials m
        JOIN Sites s ON m.site_id = s.id
        WHERE m.id = ?
    """, (material_id,))
    row = cur.fetchone()

    if not row:
        return jsonify({'error': 'Listing not found'}), 404

    receiver_id = row['seller_user_id']
    if receiver_id == g.user['id']:
        return jsonify({'error': 'Cannot inquire on your own listing'}), 400

    conn.execute("""
        INSERT INTO Inquiries (material_id, sender_user_id, receiver_user_id, message)
        VALUES (?, ?, ?, ?)
    """, (material_id, g.user['id'], receiver_id, message))

    # Notify recipient
    conn.execute("""
        INSERT INTO Notifications (user_id, title, message, link)
        VALUES (?, ?, ?, ?)
    """, (
        receiver_id,
        "New Listing Inquiry",
        f"{g.user['name']} inquired about '{row['title']}': \"{message[:60]}...\"",
        f"/listings/{material_id}"
    ))
    conn.commit()

    return jsonify({'status': 'Message sent successfully'}), 201

@api_bp.route('/notifications/read-all', methods=['POST'])
@login_required
@csrf_protect
def mark_all_notifications_read():
    """Mark all notifications read for current user."""
    conn = get_db()
    conn.execute("UPDATE Notifications SET is_read = 1 WHERE user_id = ?", (g.user['id'],))
    conn.commit()
    return jsonify({'status': 'All notifications marked as read'})


@api_bp.route('/route', methods=['GET'])
def get_route():
    """Compute weighted shortest corridor route from src to dest on the Leaflet map."""
    conn = get_db()
    sites = [row_to_dict(r) for r in conn.execute("SELECT id, name, city, latitude, longitude FROM Sites ORDER BY name ASC").fetchall()]

    src_site_id = request.args.get('src_site_id', type=int)
    dest_site_id = request.args.get('dest_site_id', type=int)
    src_lat = request.args.get('src_lat', type=float)
    src_lon = request.args.get('src_lon', type=float)
    dest_lat = request.args.get('dest_lat', type=float)
    dest_lon = request.args.get('dest_lon', type=float)

    extra_nodes = []
    if src_site_id:
        src_node_id = f"site_{src_site_id}"
    elif src_lat is not None and src_lon is not None:
        src_node_id = "custom_src"
        extra_nodes.append({"node_id": src_node_id, "name": request.args.get("src_name", "Origin Point"), "city": "", "lat": src_lat, "lon": src_lon, "kind": "custom"})
    else:
        return jsonify({'error': 'Source site or coordinates required'}), 400

    if dest_site_id:
        dest_node_id = f"site_{dest_site_id}"
    elif dest_lat is not None and dest_lon is not None:
        dest_node_id = "custom_dest"
        extra_nodes.append({"node_id": dest_node_id, "name": request.args.get("dest_name", "Destination"), "city": "", "lat": dest_lat, "lon": dest_lon, "kind": "custom"})
    else:
        return jsonify({'error': 'Destination site or coordinates required'}), 400

    nodes, adj = build_corridor_graph(sites, extra_nodes=extra_nodes)
    route = dijkstra_shortest_path(nodes, adj, src_node_id, dest_node_id)
    if not route:
        return jsonify({'error': 'No corridor route found between selected points'}), 404

    payload = {
        'src': route['src'],
        'dest': route['dest'],
        'path_coords': route['path_coords'],
        'hop_segments': route['hop_segments'],
        'total_distance_km': route['total_distance_km'],
        'explored_edges': route['explored_edges'],
    }
    if session.get('judge'):
        payload['trace_steps'] = route['trace_steps']
        payload['visited_count'] = route['visited_count']
        payload['node_count'] = route['node_count']

    return jsonify(payload)
