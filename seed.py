"""seed.py – Seeds BuildBridge with clean, verified nationwide Indian surplus material data.

Rules applied:
  - 10 user accounts across nationwide Indian construction hubs (no student names).
  - Guaranteed 1,000-bricks benchmark cluster in Hyderabad (Site R + Sites A, B, C, D).
  - ~19 active listings covering ONLY specific materials that have verified, audited photos:
    Red Clay Bricks, Cement (bags only), TMT Steel Bars, Granite Slabs, Ceramic Tiles,
    Sand, Crushed Aggregate, Sawn Timber Planks, Plywood, PVC Pipes, UPVC Pipes,
    HDPE Pipes, Electrical Cable Coil, and Acrylic Paint.
  - Zero brand names (generic technical specifications only).
  - Zero cross-material photo sharing (each photo is used strictly for its matching material).
  - Zero drums or barrels in cement or paint.
"""
import argparse
from werkzeug.security import generate_password_hash
from db import get_standalone_db


def run_schema(conn, reset=False):
    """Run schema.sql against the given connection."""
    from config import Config
    schema_path = Config.BASE_DIR / "schema.sql"
    with open(schema_path, "r", encoding="utf-8") as f:
        script = f.read()

    if reset:
        conn.execute("PRAGMA foreign_keys = OFF;")
        tables = [
            "Notifications", "Favorites", "Inquiries", "ChangeLog",
            "Transactions", "Requests", "ListingImages", "Materials",
            "Sites", "Categories", "PasswordResets", "Users"
        ]
        for t in tables:
            conn.execute(f"DROP TABLE IF EXISTS {t}")
        conn.commit()
        conn.execute("PRAGMA foreign_keys = ON;")

    conn.executescript(script)
    conn.execute("INSERT OR IGNORE INTO schema_version (version) VALUES (2)")
    conn.commit()


def seed_database(conn):
    cur = conn.cursor()

    # 1. Categories (strictly categories with verified material photographs)
    categories_data = [
        ("Bricks & Blocks", "bricks-blocks", "bricks", "Red clay kiln bricks and solid masonry units"),
        ("Cement", "cement-concrete", "cement", "OPC 53 & PPC Portland cement sold strictly in 50 kg bags"),
        ("Steel & Metals", "steel-metals", "steel", "High-strength Fe 500D & Fe 550D ribbed TMT reinforcing steel bars"),
        ("Tiles & Flooring", "tiles-flooring", "tiles", "Glazed ceramic tiles and natural granite stone slabs"),
        ("Sand & Aggregates", "sand-aggregates", "sand", "Clean plastering sand and 20mm crushed stone aggregates"),
        ("Wood & Timber", "wood-timber", "timber", "Seasoned sawn timber planks and structural plywood sheets"),
        ("Pipes & Plumbing", "pipes-plumbing", "pipes", "Rigid PVC, socketed uPVC, and black HDPE drainage pipes"),
        ("Electrical", "electrical", "electrical", "Insulated armored copper and multi-core power cable coils"),
        ("Paints & Coatings", "paints-coatings", "paint", "Exterior acrylic emulsion and primer paint buckets"),
    ]
    cur.executemany(
        "INSERT OR IGNORE INTO Categories (name, slug, icon, description) VALUES (?, ?, ?, ?)",
        categories_data,
    )
    cat_map = dict(cur.execute("SELECT slug, id FROM Categories").fetchall())

    # 2. Users (10 accounts: 1 admin + 9 generic Indian contractors nationwide)
    common_hash = generate_password_hash("BuilderPass123!", method="pbkdf2:sha256")
    admin_hash = generate_password_hash("AdminPass123!", method="pbkdf2:sha256")

    users_data = [
        ("System Administrator", "admin@buildbridge.in", "+91 98450 10000", "BuildBridge National Operations", "New Delhi", "07AAAAA0000A1Z5", admin_hash, 1),
        ("Ramesh Sharma", "ramesh@deccaninfra.in", "+91 94481 22334", "Deccan Infra Projects", "Hyderabad", "36ABCDE1234F1Z1", common_hash, 0),
        ("Kavita Reddy", "kavita@hyderabadbrickworks.in", "+91 94482 33445", "Telangana Kiln & Yard", "Hyderabad", "36BCDEF2345G1Z2", common_hash, 0),
        ("Arvind Verma", "arvind@vermaconstructions.in", "+91 98860 33445", "Verma Civil Contractors", "Delhi NCR", "07CDEFG3456H1Z3", common_hash, 0),
        ("Sanjay Gupta", "sanjay@mumbaimegaprojects.in", "+91 97412 44556", "Apex Coastal Infrastructure", "Mumbai", "27DEFGH4567J1Z4", common_hash, 0),
        ("Deepak Nair", "deepak@southernrealty.in", "+91 96113 55667", "Southern Horizon Builders", "Bengaluru", "29EFGHI5678K1Z5", common_hash, 0),
        ("Sunita Sundaram", "sunita@chennaicivil.in", "+91 94220 66778", "Sundaram Structural Works", "Chennai", "33FGHIJ6789L1Z6", common_hash, 0),
        ("Alok Banerjee", "alok@bengalinfra.in", "+91 98440 77889", "Howrah Civil Projects", "Kolkata", "19GHIJK7890M1Z7", common_hash, 0),
        ("Manish Patel", "manish@gujaratbuildmart.in", "+91 98220 88990", "Sabarmati Logistics Yard", "Ahmedabad", "24HIJKL8901N1Z8", common_hash, 0),
        ("Rajendra Shekhawat", "rajendra@jaipurstonemart.in", "+91 98901 99001", "Marwar Masonry Works", "Jaipur", "08IJKLM9012P1Z9", common_hash, 0),
    ]
    cur.executemany(
        "INSERT INTO Users (name, email, phone, organisation, city, gst_number, password_hash, is_admin) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        users_data,
    )
    user_map = dict(cur.execute("SELECT email, id FROM Users").fetchall())

    # 3. Sites (Nationwide India sites + neutral Hyderabad 1,000-bricks benchmark cluster)
    sites_data = [
        # Hyderabad Benchmark Cluster
        (user_map["ramesh@deccaninfra.in"], "Site R", "HITEC City Phase 2", "Hyderabad", "Telangana", 17.4435, 78.3772, "+91 94481 22334"),
        (user_map["kavita@hyderabadbrickworks.in"], "Site A", "Kondapur Industrial Depot", "Hyderabad", "Telangana", 17.4645, 78.3620, "+91 94482 33445"),
        (user_map["ramesh@deccaninfra.in"], "Site B", "Gachibowli Junction Site", "Hyderabad", "Telangana", 17.4400, 78.3300, "+91 94481 22334"),
        (user_map["kavita@hyderabadbrickworks.in"], "Site C", "Kukatpally Industrial Estate", "Hyderabad", "Telangana", 17.4950, 78.4100, "+91 94482 33445"),
        (user_map["ramesh@deccaninfra.in"], "Site D", "Madhapur Main Corridor", "Hyderabad", "Telangana", 17.4485, 78.3945, "+91 94481 22334"),

        # Nationwide Cities Across North, South, East, West & Central India
        (user_map["arvind@vermaconstructions.in"], "Delhi NCR Logistics Yard", "Sector 62, Noida Hub", "Delhi NCR", "Uttar Pradesh", 28.6280, 77.3649, "+91 98860 33445"),
        (user_map["sanjay@mumbaimegaprojects.in"], "Mumbai BKC Site", "Bandra Kurla Complex", "Mumbai", "Maharashtra", 19.0657, 72.8687, "+91 97412 44556"),
        (user_map["deepak@southernrealty.in"], "Bengaluru Whitefield Yard", "ITPL Main Road, Whitefield", "Bengaluru", "Karnataka", 12.9863, 77.7340, "+91 96113 55667"),
        (user_map["sunita@chennaicivil.in"], "Chennai Guindy Yard", "Guindy Industrial Estate", "Chennai", "Tamil Nadu", 13.0067, 80.2025, "+91 94220 66778"),
        (user_map["alok@bengalinfra.in"], "Kolkata Rajarhat Project", "Action Area II, New Town", "Kolkata", "West Bengal", 22.5867, 88.4735, "+91 98440 77889"),
        (user_map["manish@gujaratbuildmart.in"], "Ahmedabad Sanand Yard", "Sanand Industrial Corridor", "Ahmedabad", "Gujarat", 22.9870, 72.3810, "+91 98220 88990"),
        (user_map["rajendra@jaipurstonemart.in"], "Jaipur Sitapura Depot", "Sitapura Industrial Area", "Jaipur", "Rajasthan", 26.7820, 75.8260, "+91 98901 99001"),
        (user_map["arvind@vermaconstructions.in"], "Lucknow Gomti Nagar Site", "Vibhuti Khand, Gomti Nagar", "Lucknow", "Uttar Pradesh", 26.8720, 81.0120, "+91 98860 33446"),
        (user_map["sanjay@mumbaimegaprojects.in"], "Indore Pithampur Depot", "Sector 3, Pithampur Zone", "Indore", "Madhya Pradesh", 22.6140, 75.6820, "+91 97412 44557"),
        (user_map["alok@bengalinfra.in"], "Bhubaneswar Mancheswar Site", "Mancheswar Industrial Estate", "Bhubaneswar", "Odisha", 20.3120, 85.8640, "+91 98440 77890"),
        (user_map["deepak@southernrealty.in"], "Kochi Kalamassery Hub", "Kalamassery Industrial Park", "Kochi", "Kerala", 10.0540, 76.3260, "+91 96113 55668"),
    ]
    cur.executemany(
        "INSERT INTO Sites (user_id, name, address, city, state, latitude, longitude, contact) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        sites_data,
    )
    site_map = dict(cur.execute("SELECT name, id FROM Sites").fetchall())

    # 4. Materials + 1-to-1 Verified Photos (18 clean listings; zero brand names; cement in bags only)
    # Each tuple: (site_id, category_id, title, material_name, description, quantity, unit, price, condition, allow_partial, min_order, photo_path)
    listings_spec = [
        # Benchmark 1,000-bricks cluster (Sites A, B, C, D) -> shared only among Red Clay Bricks
        (site_map["Site A"], cat_map["bricks-blocks"], "Red Clay Wire-Cut Bricks", "Bricks", "Unused standard red clay kiln bricks from commercial masonry wall.", 600, "pieces", 5.50, "GOOD", 1, 100, "/static/img/materials/bricks-blocks/red_clay_bricks.webp"),
        (site_map["Site B"], cat_map["bricks-blocks"], "Kiln-Fired Red Bricks", "Bricks", "Leftover red clay bricks from boundary wall work. Uniform size.", 300, "pieces", 5.25, "GOOD", 1, 50, "/static/img/materials/bricks-blocks/red_clay_bricks.webp"),
        (site_map["Site C"], cat_map["bricks-blocks"], "Modular Red Clay Bricks", "Bricks", "Clean excess perforated clay bricks stacked on site.", 500, "pieces", 5.50, "GOOD", 1, 100, "/static/img/materials/bricks-blocks/red_clay_bricks.webp"),
        (site_map["Site D"], cat_map["bricks-blocks"], "Surplus Red Clay Kiln Bricks", "Bricks", "Excess bricks from warehouse foundation lot. High compressive strength.", 400, "pieces", 5.50, "GOOD", 1, 100, "/static/img/materials/bricks-blocks/red_clay_bricks.webp"),

        # Cement (STRICTLY BAGS ONLY)
        (site_map["Site R"], cat_map["cement-concrete"], "OPC 53 Grade Portland Cement (50 kg Bags)", "Cement", "Fresh, unopened 50 kg cement bags stored dry on wooden pallets.", 150, "bags", 360.00, "NEW", 1, 10, "/static/img/materials/cement-concrete/cement_bags_pallet.webp"),
        (site_map["Bengaluru Whitefield Yard"], cat_map["cement-concrete"], "PPC Structural Grade Cement (50 kg Bags)", "Cement", "Surplus 50 kg Pozzolana Portland cement bags from slab casting.", 180, "bags", 345.00, "NEW", 1, 15, "/static/img/materials/cement-concrete/cement_bags_pallet.webp"),

        # Steel Bars
        (site_map["Site A"], cat_map["steel-metals"], "TMT Fe 550D Ribbed Steel Bars (16mm)", "TMT Steel", "12m straight reinforcing steel bars leftover from column work.", 240, "pieces", 880.00, "GOOD", 1, 20, "/static/img/materials/steel-metals/steel_rebar_close.webp"),
        (site_map["Mumbai BKC Site"], cat_map["steel-metals"], "TMT Fe 500D Steel Rebar Bundles (12mm)", "TMT Steel", "Bundled mild ribbed steel rebars tied with annealed wire.", 320, "pieces", 540.00, "GOOD", 1, 25, "/static/img/materials/steel-metals/tmt_rebar_bundle.webp"),

        # Tiles & Granite
        (site_map["Chennai Guindy Yard"], cat_map["tiles-flooring"], "Glazed Square Ceramic Floor Tiles (300x300)", "Tiles", "Surplus glazed square floor tiles from exterior courtyard finish.", 120, "pieces", 48.00, "NEW", 1, 20, "/static/img/materials/tiles-flooring/ceramic_tiles_stack.webp"),
        (site_map["Jaipur Sitapura Depot"], cat_map["tiles-flooring"], "Polished Natural Granite Slabs (20mm)", "Granite Slabs", "Heavy calibrated natural granite countertop & stair tread slabs.", 38, "pieces", 1150.00, "NEW", 1, 4, "/static/img/materials/tiles-flooring/granite_slab.webp"),

        # Sand & Aggregates
        (site_map["Delhi NCR Logistics Yard"], cat_map["sand-aggregates"], "Fine Plastering Construction Sand", "Sand", "Clean sieved fine construction sand free of clay and organic silt.", 18, "tonnes", 1450.00, "NEW", 1, 2, "/static/img/materials/sand-aggregates/sand_pile.webp"),
        (site_map["Indore Pithampur Depot"], cat_map["sand-aggregates"], "20mm Crushed Stone Aggregate", "Aggregates", "Washed machine-crushed hard basalt aggregate for RCC slab mixes.", 28, "tonnes", 860.00, "NEW", 1, 4, "/static/img/materials/sand-aggregates/crushed_stone_aggregate.webp"),

        # Wood & Timber
        (site_map["Kolkata Rajarhat Project"], cat_map["wood-timber"], "Seasoned Sawn Pine Timber Planks", "Timber", "Kiln-dried sawn timber formwork & framing planks stored stacked.", 85, "pieces", 420.00, "GOOD", 1, 10, "/static/img/materials/wood-timber/timber_planks_stack.webp"),
        (site_map["Kochi Kalamassery Hub"], cat_map["wood-timber"], "18mm BWP Multi-Ply Hardwood Plywood", "Plywood", "Surplus multi-ply waterproof structural plywood panels.", 32, "pieces", 1950.00, "NEW", 1, 4, "/static/img/materials/wood-timber/plywood_sheet.webp"),

        # Pipes & Plumbing
        (site_map["Ahmedabad Sanand Yard"], cat_map["pipes-plumbing"], "110mm Rigid PVC Drainage Pipes (3m)", "PVC Pipes", "Strapped rigid terracotta PVC underground drainage pipes.", 45, "metres", 290.00, "NEW", 1, 6, "/static/img/materials/pipes-plumbing/orange_pvc_pipes.webp"),
        (site_map["Lucknow Gomti Nagar Site"], cat_map["pipes-plumbing"], "Grey Socketed uPVC Plumbing Pipes (75mm)", "UPVC Pipes", "Rubber-ring socketed pressure water pipes ready for pickup.", 60, "metres", 240.00, "NEW", 1, 6, "/static/img/materials/pipes-plumbing/grey_upvc_pipes.webp"),
        (site_map["Bhubaneswar Mancheswar Site"], cat_map["pipes-plumbing"], "High-Density Black HDPE Conduit Pipes", "HDPE Pipes", "Thick-wall black HDPE utility & drainage pipe lengths.", 40, "metres", 310.00, "GOOD", 1, 5, "/static/img/materials/pipes-plumbing/black_hdpe_pipes.webp"),

        # Electrical & Paints (no drums!)
        (site_map["Site C"], cat_map["electrical"], "Insulated Multi-Core Power Cable Coil (16 sq mm)", "Electrical Cable", "Leftover armored copper power feeder cable wound cleanly on reel coil.", 110, "metres", 240.00, "NEW", 1, 20, "/static/img/materials/electrical/cable_coil.webp"),
        (site_map["Site D"], cat_map["paints-coatings"], "Exterior Weatherproof Acrylic Paint (20L Buckets)", "Paint", "Unused sealed 20-litre interior/exterior acrylic emulsion buckets.", 16, "buckets", 3100.00, "NEW", 1, 2, "/static/img/materials/paints-coatings/paint_cans_open.webp"),
    ]

    for row in listings_spec:
        site_id, cat_id, title, mat_name, desc, qty, unit, price, cond, partial, min_ord, img_path = row
        cur.execute("""
            INSERT INTO Materials (site_id, category_id, title, material_name, description,
                                   quantity, unit, price_per_unit, condition, allow_partial, min_order, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Active')
        """, (site_id, cat_id, title, mat_name, desc, qty, unit, price, cond, partial, min_ord))
        mat_id = cur.lastrowid
        cur.execute(
            "INSERT INTO ListingImages (material_id, path, is_primary) VALUES (?, ?, 1)",
            (mat_id, img_path),
        )

    # 5. Open Requests (Request #1 is benchmark 1,000 Bricks at Site R)
    requests_data = [
        (site_map["Site R"], cat_map["bricks-blocks"], "Bricks", 1000, "pieces", "GOOD", 25.0, "2026-12-31", "Open"),
        (site_map["Delhi NCR Logistics Yard"], cat_map["cement-concrete"], "Cement", 100, "bags", "NEW", 30.0, "2026-12-15", "Open"),
        (site_map["Mumbai BKC Site"], cat_map["steel-metals"], "TMT Steel", 80, "pieces", "GOOD", 25.0, "2026-12-20", "Open"),
        (site_map["Bengaluru Whitefield Yard"], cat_map["sand-aggregates"], "Sand", 12, "tonnes", "GOOD", 40.0, "2026-12-25", "Open"),
        (site_map["Lucknow Gomti Nagar Site"], cat_map["paints-coatings"], "Paint", 8, "buckets", "NEW", 30.0, "2026-12-30", "Open"),
    ]
    cur.executemany(
        "INSERT INTO Requests (site_id, category_id, material_name, required_quantity, unit, preferred_condition, max_distance_km, needed_by, status) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        requests_data,
    )

    # 6. Transactions
    cement_mat_id = cur.execute("SELECT id FROM Materials WHERE material_name = 'Cement' LIMIT 1").fetchone()[0]
    steel_mat_id = cur.execute("SELECT id FROM Materials WHERE material_name = 'TMT Steel' LIMIT 1").fetchone()[0]
    tiles_mat_id = cur.execute("SELECT id FROM Materials WHERE material_name = 'Tiles' LIMIT 1").fetchone()[0]

    transactions_data = [
        (cement_mat_id, 2, user_map["arvind@vermaconstructions.in"], user_map["ramesh@deccaninfra.in"], 50, 18000.0, "Completed", "Site pickup completed and bags inspected dry."),
        (steel_mat_id, 3, user_map["sanjay@mumbaimegaprojects.in"], user_map["kavita@hyderabadbrickworks.in"], 40, 35200.0, "Accepted", "Terms agreed for site pickup."),
        (tiles_mat_id, None, user_map["ramesh@deccaninfra.in"], user_map["sunita@chennaicivil.in"], 30, 1440.0, "Pending", "Checking flatbed dispatch schedule."),
    ]
    cur.executemany(
        "INSERT INTO Transactions (material_id, request_id, requester_user_id, seller_user_id, allocated_quantity, total_price, status, notes) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        transactions_data,
    )

    # 7. Inquiries & Favorites & Notifications
    cur.executemany(
        "INSERT INTO Inquiries (material_id, sender_user_id, receiver_user_id, message) VALUES (?, ?, ?, ?)",
        [
            (cement_mat_id, user_map["arvind@vermaconstructions.in"], user_map["ramesh@deccaninfra.in"], "Hello, when were these 50 kg OPC cement bags manufactured?"),
            (cement_mat_id, user_map["ramesh@deccaninfra.in"], user_map["arvind@vermaconstructions.in"], "Fresh batch from last month, sealed and stored off the floor."),
        ],
    )
    cur.executemany(
        "INSERT OR IGNORE INTO Favorites (user_id, material_id) VALUES (?, ?)",
        [(user_map["ramesh@deccaninfra.in"], steel_mat_id), (user_map["arvind@vermaconstructions.in"], cement_mat_id)],
    )
    cur.executemany(
        "INSERT INTO Notifications (user_id, title, message, link, is_read) VALUES (?, ?, ?, ?, ?)",
        [
            (user_map["ramesh@deccaninfra.in"], "New Exchange Request", "Arvind Verma requested 50 bags of OPC Cement.", "/exchanges", 0),
            (user_map["ramesh@deccaninfra.in"], "Smart Match Alert", "Your request for 1,000 Bricks has nearby supplier plans.", "/requests/1", 0),
        ],
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Seed the BuildBridge database.")
    parser.add_argument("--reset", action="store_true", help="Drop all tables and rebuild from scratch.")
    args = parser.parse_args()

    conn = get_standalone_db()
    print("Running schema...")
    run_schema(conn, reset=args.reset)
    print("Populating seed data...")
    seed_database(conn)
    conn.close()

    print("\n" + "=" * 60)
    print(" BuildBridge Database Seed Completed Successfully")
    print("=" * 60)
    print(" Demo Logins:")
    print("  Admin    : admin@buildbridge.in       Password: AdminPass123!")
    print("  User 1   : ramesh@deccaninfra.in      Password: BuilderPass123!")
    print("  User 2   : kavita@hyderabadbrickworks.in Password: BuilderPass123!")
    print("  User 3   : arvind@vermaconstructions.in Password: BuilderPass123!")
    print(" Benchmark 1,000-bricks setup: Site R needs 1,000 bricks in Hyderabad.")
    print("=" * 60 + "\n")


if __name__ == "__main__":
    main()
