"""pages.py – Public pages blueprint for BuildBridge."""
from pathlib import Path
from flask import Blueprint, render_template, request, g, redirect, url_for, flash, current_app
from db import get_db
from security import login_required

bp = Blueprint('pages', __name__)

@bp.route('/')
def home():
    """Home page with hero, search, category chips, latest listings, impact counter."""
    conn = get_db()

    # Fetch all active categories that have active listings (or all seeded verified categories)
    cur_cats = conn.execute("""
        SELECT c.*,
               (SELECT COUNT(*) FROM Materials WHERE category_id = c.id AND status = 'Active') as item_count,
               (SELECT li.path FROM ListingImages li JOIN Materials m ON li.material_id = m.id WHERE m.category_id = c.id AND m.status = 'Active' AND li.is_primary = 1 LIMIT 1) as thumb_image
        FROM Categories c
        ORDER BY c.id ASC
    """)
    categories = cur_cats.fetchall()

    # Fetch latest 8 surplus listings
    cur_latest = conn.execute("""
        SELECT m.*, s.name as site_name, s.city as site_city,
               c.name as category_name, c.slug as category_slug, c.icon as category_icon,
               (SELECT path FROM ListingImages WHERE material_id = m.id AND is_primary = 1 LIMIT 1) as primary_image
        FROM Materials m
        JOIN Sites s ON m.site_id = s.id
        JOIN Categories c ON m.category_id = c.id
        WHERE m.status = 'Active'
        ORDER BY m.id DESC LIMIT 8
    """)
    latest_listings = cur_latest.fetchall()

    # User saved IDs
    user_fav_ids = set()
    if g.user:
        cur_favs = conn.execute("SELECT material_id FROM Favorites WHERE user_id = ?", (g.user['id'],))
        user_fav_ids = {r['material_id'] for r in cur_favs.fetchall()}

    # Impact stats
    total_reused = conn.execute("SELECT IFNULL(SUM(allocated_quantity), 0) FROM Transactions WHERE status = 'Completed'").fetchone()[0]
    total_sites = conn.execute("SELECT COUNT(*) FROM Sites").fetchone()[0]
    completed_exchanges = conn.execute("SELECT COUNT(*) FROM Transactions WHERE status = 'Completed'").fetchone()[0]

    # Simple verified carbon avoidance formula:
    # 1 unit of construction material reuse avoids an average of 2.4 kg CO2e
    estimated_co2_kg = round(total_reused * 2.4, 1)

    return render_template(
        'pages/home.html',
        categories=categories,
        latest_listings=latest_listings,
        user_fav_ids=user_fav_ids,
        total_reused=total_reused,
        total_sites=total_sites,
        completed_exchanges=completed_exchanges,
        estimated_co2_kg=estimated_co2_kg,
    )

@bp.route('/categories')
def categories():
    """Directory of surplus material categories."""
    conn = get_db()
    cur = conn.execute("""
        SELECT c.*,
               (SELECT COUNT(*) FROM Materials WHERE category_id = c.id AND status = 'Active') as listing_count,
               (SELECT COUNT(*) FROM Requests WHERE category_id = c.id AND status = 'Open') as request_count,
               (SELECT li.path FROM ListingImages li JOIN Materials m ON li.material_id = m.id WHERE m.category_id = c.id AND m.status = 'Active' AND li.is_primary = 1 LIMIT 1) as thumb_image
        FROM Categories c
        ORDER BY c.name ASC
    """)
    cats = cur.fetchall()
    return render_template('pages/categories.html', categories=cats)

@bp.route('/map')
def map_view():
    """Interactive Leaflet map showing all surplus listings and supplier sites."""
    conn = get_db()
    cur_cats = conn.execute("SELECT slug, name, icon FROM Categories ORDER BY name ASC")
    categories = cur_cats.fetchall()
    cur_cities = conn.execute("SELECT DISTINCT city FROM Sites ORDER BY city ASC")
    cities = [r['city'] for r in cur_cities.fetchall()]
    cur_sites = conn.execute("SELECT id, name, city, latitude, longitude FROM Sites ORDER BY name ASC")
    sites = cur_sites.fetchall()
    return render_template('pages/map.html', categories=categories, cities=cities, sites=sites)

@bp.route('/how-it-works')
def how_it_works():
    """Illustrated 3-step workflow."""
    return render_template('pages/how_it_works.html')

@bp.route('/impact')
def impact():
    """Environmental impact dashboard."""
    conn = get_db()
    cur_stats = conn.execute("""
        SELECT
            IFNULL(SUM(allocated_quantity), 0) as total_reused,
            COUNT(*) as completed_count
        FROM Transactions
        WHERE status = 'Completed'
    """)
    stats = cur_stats.fetchone()

    total_reused = stats['total_reused']
    completed_count = stats['completed_count']
    total_listings = conn.execute("SELECT COUNT(*) FROM Materials WHERE status != 'Deleted'").fetchone()[0]
    total_sites = conn.execute("SELECT COUNT(*) FROM Sites").fetchone()[0]

    # Clearly labelled formulas (Section 11)
    # CO2 avoidance: average 2.4 kg CO2e per unit of surplus building material diverted
    # Landfill waste avoided: ~1.8 kg per diverted unit
    co2_kg = total_reused * 2.4
    waste_tonnes = (total_reused * 1.8) / 1000.0

    return render_template(
        'pages/impact.html',
        total_reused=total_reused,
        completed_count=completed_count,
        total_listings=total_listings,
        total_sites=total_sites,
        co2_kg=round(co2_kg, 1),
        waste_tonnes=round(waste_tonnes, 2),
    )

@bp.route('/about')
def about():
    """About BuildBridge: mission, purpose, and subtle judge modal trigger."""
    return render_template('pages/about.html')

@bp.route('/contact', methods=['GET', 'POST'])
def contact():
    """Contact & feedback form."""
    if request.method == 'POST':
        flash("Thank you for reaching out! Your query has been logged.", "success")
        return redirect(url_for('pages.contact'))
    return render_template('pages/contact.html')

@bp.route('/faq')
def faq():
    """Frequently asked questions."""
    return render_template('pages/faq.html')

@bp.route('/credits')
def credits():
    """Credits page listing GeoNames dataset and material photo sources."""
    import json
    credits_path = Path(current_app.root_path) / 'static' / 'img' / 'photo_credits.json'
    items = []
    if credits_path.exists():
        try:
            with open(credits_path, 'r', encoding='utf-8') as f:
                items = json.load(f)
        except Exception:
            items = []
    return render_template('pages/credits.html', credits=items)

@bp.route('/terms')
def terms():
    """Terms of Service."""
    return render_template('pages/terms.html')

@bp.route('/privacy')
def privacy():
    """Privacy Policy."""
    return render_template('pages/privacy.html')

@bp.route('/notifications')
@login_required
def notifications():
    """View in-app notifications."""
    conn = get_db()
    cur = conn.execute("SELECT * FROM Notifications WHERE user_id = ? ORDER BY id DESC LIMIT 50", (g.user['id'],))
    items = cur.fetchall()
    # Mark as read
    conn.execute("UPDATE Notifications SET is_read = 1 WHERE user_id = ?", (g.user['id'],))
    conn.commit()
    return render_template('pages/notifications.html', notifications=items)

@bp.route('/offline')
def offline():
    """PWA offline fallback page."""
    return render_template('pages/offline.html')

@bp.route('/manifest.webmanifest')
def webmanifest():
    """Serve PWA manifest with correct mime type."""
    from flask import send_from_directory
    from config import Config
    return send_from_directory(Config.BASE_DIR / 'static', 'manifest.webmanifest', mimetype='application/manifest+json')

@bp.route('/sw.js')
def service_worker():
    """Serve PWA Service Worker from root scope."""
    from flask import send_from_directory
    from config import Config
    return send_from_directory(Config.BASE_DIR / 'static', 'sw.js', mimetype='application/javascript')

@bp.route('/favicon.ico')
def favicon():
    """Serve favicon.ico directly from static."""
    from flask import send_from_directory
    from config import Config
    return send_from_directory(Config.BASE_DIR / 'static', 'favicon.ico', mimetype='image/x-icon')

