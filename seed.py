"""seed.py – Populate the BuildBridge database with realistic demo data.

Rebuilds database with `python seed.py --reset` or initializes on a fresh install.
Generates real password hashes with `werkzeug.security.generate_password_hash`.
Configures the exact 1,000-bricks scenario (Sites A, B, C, D + Requester Site R)
so algorithmic demonstrations work consistently.
"""
import sys
import argparse
from pathlib import Path
from werkzeug.security import generate_password_hash
from config import Config
from db import get_standalone_db

def run_schema(conn, reset=False):
    """Execute schema.sql to initialize or rebuild all tables and triggers."""
    cur = conn.cursor()
    if reset:
        cur.executescript("""
            PRAGMA foreign_keys = OFF;
            DROP TABLE IF EXISTS ChangeLog;
            DROP TABLE IF EXISTS PasswordResets;
            DROP TABLE IF EXISTS Notifications;
            DROP TABLE IF EXISTS Favorites;
            DROP TABLE IF EXISTS Inquiries;
            DROP TABLE IF EXISTS Transactions;
            DROP TABLE IF EXISTS Requests;
            DROP TABLE IF EXISTS ListingImages;
            DROP TABLE IF EXISTS Materials;
            DROP TABLE IF EXISTS Sites;
            DROP TABLE IF EXISTS Categories;
            DROP TABLE IF EXISTS Users;
            DROP TABLE IF EXISTS schema_version;
            PRAGMA foreign_keys = ON;
        """)
        conn.commit()

    schema_file = Config.BASE_DIR / "schema.sql"
    with open(schema_file, "r", encoding="utf-8") as f:
        conn.executescript(f.read())
    conn.commit()

def seed_database(conn):
    """Insert comprehensive demo dataset."""
    cur = conn.cursor()

    # 1. Categories
    categories = [
        ("Bricks & Blocks", "bricks-blocks", "brick", "Clay bricks, fly ash bricks, concrete and AAC lightweight blocks."),
        ("Cement & Concrete", "cement-concrete", "cement", "OPC, PPC, white cement, ready-mix surplus, and concrete admixtures."),
        ("Steel & Metals", "steel-metals", "steel", "TMT bars, structural MS angles, channels, binding wire, and mesh."),
        ("Tiles & Flooring", "tiles-flooring", "tile", "Vitrified tiles, ceramic wall tiles, granite slabs, and marble cuttings."),
        ("Sand & Aggregates", "sand-aggregates", "sand", "River sand, M-sand, P-sand, and blue metal jelly aggregates."),
        ("Wood & Timber", "wood-timber", "timber", "Hardwood planks, shuttering plywood, battens, and scaffolding poles."),
        ("Pipes & Plumbing", "pipes-plumbing", "pipe", "PVC, CPVC, GI, and HDPE drainage and water supply pipes and fittings."),
        ("Doors & Windows", "doors-windows", "door", "Flush doors, timber frames, sliding aluminium and UPVC window frames."),
        ("Sanitary & Electrical", "sanitary-electrical", "electrical", "EWC basins, brass valves, conduits, copper wires, and switchgear."),
        ("Paints & Coatings", "paints-coatings", "paint", "Exterior emulsions, primers, enamels, and waterproofing chemicals."),
    ]
    cur.executemany(
        "INSERT INTO Categories (name, slug, icon, description) VALUES (?, ?, ?, ?)",
        categories
    )

    # Fetch category ID mapping
    cur.execute("SELECT slug, id FROM Categories")
    cat_map = dict(cur.fetchall())

    # 2. Users (1 admin, 11 contractors and builders)
    common_hash = generate_password_hash("BuilderPass123!", method="pbkdf2:sha256")
    admin_hash = generate_password_hash("AdminPass123!", method="pbkdf2:sha256")

    users_data = [
        ("System Administrator", "admin@buildbridge.in", "+91 98450 10000", "BuildBridge Foundation", "Belagavi", "29AAAAA0000A1Z5", admin_hash, 1),
        ("Sritej Kadam", "sritej@kadaminfra.in", "+91 94481 22334", "Kadam Infrastructure Pvt Ltd", "Belagavi", "29ABCDE1234F1Z1", common_hash, 0),
        ("Tejas Huddar", "tejas@huddarconstructions.in", "+91 98860 33445", "Huddar & Sons Constructions", "Hubballi", "29BCDEF2345G1Z2", common_hash, 0),
        ("Vighnesh Rutkute", "vighnesh@rutkuteprojects.in", "+91 97412 44556", "Rutkute Civil Engineering", "Dharwad", "29CDEFG3456H1Z3", common_hash, 0),
        ("Vrushabh Patil", "vrushabh@patilbuild.in", "+91 96113 55667", "Patil Builders & Promoters", "Bengaluru", "29DEFGH4567J1Z4", common_hash, 0),
        ("Ananya Deshmukh", "ananya@deccanrealty.com", "+91 94220 66778", "Deccan Realty & Infra", "Mysuru", "29EFGHI5678K1Z5", common_hash, 0),
        ("Rohit Shetty", "rohit@coastalinfra.in", "+91 98440 77889", "Coastal Marine & Civil Works", "Mangaluru", "29FGHIJ6789L1Z6", common_hash, 0),
        ("Sunil Jadhav", "sunil@shivajiconstructions.in", "+91 98220 88990", "Shivaji Structural Steels", "Kolhapur", "27GHIJK7890M1Z7", common_hash, 0),
        ("Priya Kulkarni", "priya@sanglicivil.in", "+91 98901 99001", "Sangli Metro Earthmovers", "Sangli", "27HIJKL8901N1Z8", common_hash, 0),
        ("Amit Joshi", "amit@puneprecast.com", "+91 98230 11223", "Pune Precast Technologies", "Pune", "27IJKLM9012P1Z9", common_hash, 0),
        ("Rahul Naik", "rahul@goasurplus.com", "+91 98221 22334", "Mandovi Restorations & Projects", "Panaji", "30JKLMN0123Q1Z0", common_hash, 0),
        ("Rajesh Patil", "rajesh@belagavibricks.in", "+91 94482 33445", "Belagavi Kiln & Tile Suppliers", "Belagavi", "29KLMNO1234R1Z1", common_hash, 0),
    ]

    cur.executemany("""
        INSERT INTO Users (name, email, phone, organisation, city, gst_number, password_hash, is_admin)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, users_data)

    cur.execute("SELECT email, id FROM Users")
    user_map = dict(cur.fetchall())

    # 3. Sites across Belagavi, Hubballi, Dharwad, Bengaluru, Mysuru, Mangaluru, Kolhapur, Sangli, Pune, Panaji
    # Sites A, B, C, D are specifically configured around Site R (15.8500, 74.5000) for the 1,000-bricks scenario:
    # Site R: Requester site at (15.8500, 74.5000)
    # Site D: ~1.9 km (Angol, Belagavi)
    # Site A: ~2.9 km (North Yard, Belagavi)
    # Site B: ~5.0 km (Vadgaon, Belagavi)
    # Site C: ~7.9 km (Udyambag, Belagavi)
    sites_data = [
        # 1000-bricks benchmark cluster
        (user_map["sritej@kadaminfra.in"], "Site R", "Opp. CBT Central Bus Terminal, Camp", "Belagavi", "Karnataka", 15.8500, 74.5000, "+91 94481 22334"),
        (user_map["rajesh@belagavibricks.in"], "Site A", "Plot 42, Autonagar Industrial Area", "Belagavi", "Karnataka", 15.8720, 74.5150, "+91 94482 33445"),
        (user_map["sritej@kadaminfra.in"], "Site B", "Old PB Road, Near Vadgaon Bridge", "Belagavi", "Karnataka", 15.8850, 74.5300, "+91 94481 22334"),
        (user_map["rajesh@belagavibricks.in"], "Site C", "Phase 2, Udyambag Industrial Estate", "Belagavi", "Karnataka", 15.9100, 74.5450, "+91 94482 33445"),
        (user_map["sritej@kadaminfra.in"], "Site D", "Survey 89, Angol Main Road", "Belagavi", "Karnataka", 15.8640, 74.5100, "+91 94481 22334"),

        # Regional sites in key cities
        (user_map["tejas@huddarconstructions.in"], "Hubballi Logistics Yard", "Gokul Road Industrial Corridor", "Hubballi", "Karnataka", 15.3647, 75.1240, "+91 98860 33445"),
        (user_map["vighnesh@rutkuteprojects.in"], "Dharwad University Depot", "Kelageri Ring Road", "Dharwad", "Karnataka", 15.4589, 75.0078, "+91 97412 44556"),
        (user_map["vrushabh@patilbuild.in"], "Bengaluru TechPark Site", "ITPL Main Road, Whitefield", "Bengaluru", "Karnataka", 12.9716, 77.5946, "+91 96113 55667"),
        (user_map["ananya@deccanrealty.com"], "Mysuru Heritage Yard", "Hebbal Industrial Area", "Mysuru", "Karnataka", 12.2958, 76.6394, "+91 94220 66778"),
        (user_map["rohit@coastalinfra.in"], "Mangaluru Port Wharf Yard", "Baikampady Industrial Zone", "Mangaluru", "Karnataka", 12.9141, 74.8560, "+91 98440 77889"),
        (user_map["sunil@shivajiconstructions.in"], "Kolhapur Steel Yard", "Shiroli MIDC", "Kolhapur", "Maharashtra", 16.7050, 74.2433, "+91 98220 88990"),
        (user_map["priya@sanglicivil.in"], "Sangli Godown", "Kupwad Industrial Area", "Sangli", "Maharashtra", 16.8524, 74.5815, "+91 98901 99001"),
        (user_map["amit@puneprecast.com"], "Pune Hinjewadi Yard", "Phase 3 Mega Yard", "Pune", "Maharashtra", 18.5204, 73.8567, "+91 98230 11223"),
        (user_map["rahul@goasurplus.com"], "Goa Coastal Depot", "Patto Plaza, EDC Complex", "Panaji", "Goa", 15.4909, 73.8278, "+91 98221 22334"),
    ]

    cur.executemany("""
        INSERT INTO Sites (user_id, name, address, city, state, latitude, longitude, contact)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, sites_data)

    cur.execute("SELECT name, id FROM Sites")
    site_map = dict(cur.fetchall())

    # 4. Materials Listings (48 realistic surplus items across all categories)
    # The first 4 listings are Sites A, B, C, D with Bricks for the 1000-bricks example:
    # A: 600 @ 3 km, price 5.0, Good
    # B: 300 @ 5 km, price 5.0, Good
    # C: 500 @ 8 km, price 5.0, Good
    # D: 400 @ 2 km, price 5.0, Good
    materials_data = [
        # Benchmark 1000-bricks cluster
        (site_map["Site A"], cat_map["bricks-blocks"], "Surplus Red Clay Kiln Bricks", "Bricks", "Leftover wire-cut standard red clay bricks from commercial complex masonry. Stacked on pallets and weather-covered.", 600, "pieces", 5.00, "GOOD", 1, 100, "Active"),
        (site_map["Site B"], cat_map["bricks-blocks"], "High-Strength Red Bricks", "Bricks", "Excess red bricks from residential layout boundary wall construction. Uniform size and well burnt.", 300, "pieces", 5.00, "GOOD", 1, 50, "Active"),
        (site_map["Site C"], cat_map["bricks-blocks"], "Standard Modular Red Bricks", "Bricks", "Unused surplus standard bricks stored inside industrial shed. Clean condition, zero mortar residue.", 500, "pieces", 5.00, "GOOD", 1, 100, "Active"),
        (site_map["Site D"], cat_map["bricks-blocks"], "Clean Surplus Red Kiln Bricks", "Bricks", "Surplus from warehouse foundation project. High compressive strength, sharp edges, ready for immediate transport.", 400, "pieces", 5.00, "GOOD", 1, 100, "Active"),

        # Extra brick/block listings
        (site_map["Hubballi Logistics Yard"], cat_map["bricks-blocks"], "AAC Lightweight Autoclaved Blocks (600x200x150)", "AAC Blocks", "Unbroken excess AAC thermal blocks from hospital wing expansion. Dry storage.", 750, "blocks", 62.00, "NEW", 1, 50, "Active"),
        (site_map["Kolhapur Steel Yard"], cat_map["bricks-blocks"], "Heavy Solid Concrete Masonry Blocks", "Concrete Blocks", "Surplus solid concrete loadbearing blocks (400x200x200 mm). High grade vibration compacted.", 320, "blocks", 42.00, "NEW", 1, 50, "Active"),
        (site_map["Sangli Godown"], cat_map["bricks-blocks"], "Fly Ash Eco Bricks", "Fly Ash Bricks", "High-density machine pressed fly ash bricks with smooth finish. Surplussed from canal works.", 1800, "pieces", 4.20, "GOOD", 1, 200, "Active"),

        # Cement & Concrete
        (site_map["Site R"], cat_map["cement-concrete"], "Ultratech Super OPC 53 Grade Cement", "Cement", "Freshly procured, unopened bags stored on wooden pallets covered with heavy tarpaulin.", 150, "bags", 360.00, "NEW", 1, 20, "Active"),
        (site_map["Hubballi Logistics Yard"], cat_map["cement-concrete"], "Ambuja Kawach Water-Shield PPC Cement", "Cement", "Water-repellent Portland Pozzolana Cement bags leftover from basement retaining wall.", 220, "bags", 345.00, "NEW", 1, 25, "Active"),
        (site_map["Dharwad University Depot"], cat_map["cement-concrete"], "Birla White Wall Seal White Cement", "White Cement", "Unopened 25 kg bags of premium white Portland cement for architectural trim & grouting.", 80, "bags", 410.00, "NEW", 1, 10, "Active"),
        (site_map["Bengaluru TechPark Site"], cat_map["cement-concrete"], "Sika ViscoCrete Superplasticizer Admixture", "Concrete Admixture", "Surplus 20-litre carboys of high-range water reducing chemical admixture.", 18, "drums", 1850.00, "NEW", 1, 2, "Active"),

        # Steel & Metals
        (site_map["Site A"], cat_map["steel-metals"], "Tata Tiscon 550D TMT Steel Rebars (16mm)", "TMT Steel", "12m full-length rebar bundles with ISI certification and test certificates. Surface rust only.", 240, "rods", 880.00, "GOOD", 1, 20, "Active"),
        (site_map["Kolhapur Steel Yard"], cat_map["steel-metals"], "JSW Neosteel Fe 500D TMT Bars (12mm)", "TMT Steel", "Surplus rebars from commercial tower slab. Straight lengths without bends.", 350, "rods", 540.00, "GOOD", 1, 25, "Active"),
        (site_map["Bengaluru TechPark Site"], cat_map["steel-metals"], "Mild Steel Angles (50x50x6 mm)", "MS Angle", "Structural steel angle sections, 6 metre uniform lengths. Prime grade from PEB shed construction.", 65, "lengths", 1450.00, "NEW", 1, 5, "Active"),
        (site_map["Pune Hinjewadi Yard"], cat_map["steel-metals"], "GI Binding Wire Bundles (18 Gauge)", "Binding Wire", "Zinc-coated galvanized annealed binding wire rolls. Corrosion-resistant.", 45, "bundles", 480.00, "NEW", 1, 5, "Active"),
        (site_map["Site C"], cat_map["steel-metals"], "MS Welded Mesh Fabric (8mm spacing 150x150)", "Welded Mesh", "Prefabricated steel reinforcement mats for heavy driveways and pavement slabs.", 30, "sheets", 1200.00, "GOOD", 1, 4, "Active"),

        # Tiles & Flooring
        (site_map["Site B"], cat_map["tiles-flooring"], "Kajaria 600x600 mm Glazed Vitrified Tiles", "Tiles", "Glossy Italian marble finish porcelain tiles. Boxed in original corrugated packaging.", 180, "boxes", 720.00, "NEW", 1, 10, "Active"),
        (site_map["Mysuru Heritage Yard"], cat_map["tiles-flooring"], "Sadarahalli Grey Granite Polished Slabs", "Granite Slabs", "Polished 20mm granite counter and flooring slabs (size 8x3 feet). Perfect for kitchen or sills.", 42, "slabs", 1150.00, "NEW", 1, 5, "Active"),
        (site_map["Dharwad University Depot"], cat_map["tiles-flooring"], "Natural Kota Stone Floor Slabs (22x22 inches)", "Kota Stone", "Pre-cut fine-grained limestone flooring slabs. Calibrated 25mm thickness.", 260, "pieces", 68.00, "GOOD", 1, 25, "Active"),
        (site_map["Goa Coastal Depot"], cat_map["tiles-flooring"], "Somany Anti-Skid Ceramic Floor Tiles (300x300)", "Tiles", "Rustic matte exterior balcony and restroom anti-slip tiles. 12 pieces per carton.", 95, "boxes", 380.00, "NEW", 1, 10, "Active"),

        # Sand & Aggregates
        (site_map["Site D"], cat_map["sand-aggregates"], "Double-Washed Plastering M-Sand", "Sand", "Clean silt-free manufactured sand for fine interior plaster and brick jointing.", 12, "tonnes", 1400.00, "NEW", 1, 2, "Active"),
        (site_map["Sangli Godown"], cat_map["sand-aggregates"], "River Sand (Coarse Concrete Sand)", "Sand", "Certified natural riverbed sand with balanced grain grading. Screened for debris.", 25, "tonnes", 2600.00, "GOOD", 1, 3, "Active"),
        (site_map["Hubballi Logistics Yard"], cat_map["sand-aggregates"], "20mm Blue Metal Crushed Aggregate", "Aggregates", "Machine-crushed basalt rock aggregate, cubic shape, for slab concrete.", 35, "tonnes", 850.00, "NEW", 1, 5, "Active"),
        (site_map["Kolhapur Steel Yard"], cat_map["sand-aggregates"], "40mm Coarse Aggregate for Foundations", "Aggregates", "Hard blue granite stones for mass concrete and road sub-base bedding.", 40, "tonnes", 720.00, "NEW", 1, 5, "Active"),

        # Wood & Timber
        (site_map["Site R"], cat_map["wood-timber"], "CenturyPly 18mm Marine BWP Plywood", "Plywood", "Boiling water-proof 710 grade plywood sheets (8x4 ft). Uncut, surplus from modular kitchen batch.", 28, "sheets", 2350.00, "NEW", 1, 4, "Active"),
        (site_map["Mysuru Heritage Yard"], cat_map["wood-timber"], "Reclaimed Honne / Teak Wood Ceiling Beams", "Timber", "Salvaged structural timber beams from antique bungalow renovation. Seasoned and termite-free.", 16, "beams", 3800.00, "SALVAGED", 1, 2, "Active"),
        (site_map["Pune Hinjewadi Yard"], cat_map["wood-timber"], "Film Faced Shuttering Plywood (12mm, 34 kg)", "Plywood", "Phenolic coated concrete formwork ply sheets. Handled carefully, reusable for multiple pours.", 60, "sheets", 1250.00, "GOOD", 1, 10, "Active"),
        (site_map["Goa Coastal Depot"], cat_map["wood-timber"], "Sal Wood Rafters & Scaffolding Battens", "Timber", "Heavy-duty cross battens (4x2.5 inches, 10ft lengths) for temporary roof support.", 55, "pieces", 420.00, "GOOD", 1, 5, "Active"),

        # Pipes & Plumbing
        (site_map["Site A"], cat_map["pipes-plumbing"], "Supreme PVC SWR Drainage Pipes (110mm, 3m)", "Pipes", "Ring-fit sewage and stormwater drainage pipes. Heavy wall thickness 3.2mm.", 70, "pipes", 680.00, "NEW", 1, 5, "Active"),
        (site_map["Mangaluru Port Wharf Yard"], cat_map["pipes-plumbing"], "Astral CPVC Pro Water Supply Pipes (1 inch, SDR 11)", "Pipes", "Chlorinated polyvinyl chloride pipes for pressurized hot & cold plumbing. 3 metre length.", 90, "pipes", 410.00, "NEW", 1, 10, "Active"),
        (site_map["Site B"], cat_map["pipes-plumbing"], "Jindal GI Conduit Pipes (Class B, 25mm)", "GI Pipes", "Galvanized iron pipes for underground cable protection and industrial piping.", 45, "pipes", 650.00, "GOOD", 1, 5, "Active"),

        # Doors & Windows
        (site_map["Bengaluru TechPark Site"], cat_map["doors-windows"], "Greenlam Laminated Flush Doors (32mm, 7x3 ft)", "Doors", "Solid core waterproof flush doors with pre-finished walnut laminate and lock cutouts.", 14, "doors", 3400.00, "NEW", 1, 2, "Active"),
        (site_map["Mysuru Heritage Yard"], cat_map["doors-windows"], "Carved Teak Wood Main Door (7.5 x 3.5 ft)", "Doors", "Handcrafted teak door panel with heritage brass hinges and bell fittings.", 2, "doors", 18500.00, "SALVAGED", 0, 1, "Active"),
        (site_map["Site D"], cat_map["doors-windows"], "Aluminium 3-Track Sliding Windows with Mosquito Mesh", "Windows", "Powder coated grey aluminium frames with 5mm toughened Saint-Gobain glass (4x4 ft).", 8, "sets", 4600.00, "NEW", 1, 2, "Active"),
        (site_map["Goa Coastal Depot"], cat_map["doors-windows"], "UPVC Soundproof Casement Window Units", "Windows", "Double glazed white UPVC window units with multipoint locking mechanism (5x4 ft).", 6, "sets", 6200.00, "NEW", 1, 1, "Active"),

        # Sanitary & Electrical
        (site_map["Site C"], cat_map["sanitary-electrical"], "Hindware Wall-Mounted Ceramic EWC with Soft-Close", "Sanitary Ware", "White vitreous china rimless European water closet bowls with concealed cistern traps.", 12, "sets", 4200.00, "NEW", 1, 2, "Active"),
        (site_map["Mangaluru Port Wharf Yard"], cat_map["sanitary-electrical"], "Jaquar Continental CP Brass Basin Mixers", "Brass Fittings", "Chrome-plated single lever basin mixer taps with braided connection hoses.", 20, "pieces", 1650.00, "NEW", 1, 2, "Active"),
        (site_map["Pune Hinjewadi Yard"], cat_map["sanitary-electrical"], "Polycab 2.5 sq mm FR Copper Wire (90m Coils)", "Electrical Cable", "Flame retardant electrolytic grade multi-strand copper cable reels (Red & Blue).", 24, "coils", 1850.00, "NEW", 1, 2, "Active"),
        (site_map["Dharwad University Depot"], cat_map["sanitary-electrical"], "Schneider Electric 8-Way Distribution Boards", "Electrical Cable", "Metal clad double door MCB enclosure with neutral & earth links.", 15, "units", 1100.00, "NEW", 1, 2, "Active"),

        # Paints & Coatings
        (site_map["Site B"], cat_map["paints-coatings"], "Asian Paints Apex Ultima Exterior Emulsion (20L)", "Paint", "Unopened factory sealed drums, Weather-proof white tint, 7 year performance warranty.", 16, "buckets", 4950.00, "NEW", 1, 2, "Active"),
        (site_map["Hubballi Logistics Yard"], cat_map["paints-coatings"], "Berger Walmasta Exterior Acrylic Primer (20L)", "Paint", "Water-based alkali resistant exterior wall primer buckets.", 18, "buckets", 1950.00, "NEW", 1, 2, "Active"),
        (site_map["Kolhapur Steel Yard"], cat_map["paints-coatings"], "Dr. Fixit Fastflex Waterproofing Membrane (12 kg)", "Waterproofing", "Two-component flexible cementitious waterproofing kit for sunken slabs and terraces.", 22, "kits", 1450.00, "NEW", 1, 2, "Active"),
        (site_map["Site D"], cat_map["paints-coatings"], "Dulux Gloss Enamel Paint - Smoke Grey (4L)", "Paint", "Premium synthetic enamel for exterior metal grills, gates and structural trusses.", 12, "tins", 980.00, "NEW", 1, 2, "Active"),

        # Status variations (Paused / Sold Out to test lifecycle)
        (site_map["Sangli Godown"], cat_map["wood-timber"], "Teak Wood Scrap Offcuts & Endpieces", "Timber", "Mixed offcuts suited for corner framing or wood turning.", 0, "kg", 45.00, "FAIR", 1, 10, "Sold Out"),
        (site_map["Bengaluru TechPark Site"], cat_map["steel-metals"], "Heavy Duty Acrow Props & Jacks", "Scaffolding", "Adjustable telescopic steel shuttering props (3m extension).", 40, "pieces", 620.00, "FAIR", 1, 10, "Paused"),
    ]

    cur.executemany("""
        INSERT INTO Materials (site_id, category_id, title, material_name, description, quantity, unit, price_per_unit, condition, allow_partial, min_order, status)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, materials_data)

    # 5. Open Requests (8+ realistic buyer requirements)
    # The first one is the benchmark 1000 bricks requirement by Site R:
    requests_data = [
        # Benchmark request
        (site_map["Site R"], cat_map["bricks-blocks"], "Bricks", 1000, "pieces", "GOOD", 50.0, "2026-12-15", "Open"),

        # Additional diverse requirements across cities
        (site_map["Site R"], cat_map["cement-concrete"], "Cement", 300, "bags", "NEW", 40.0, "2026-12-10", "Open"),
        (site_map["Site R"], cat_map["steel-metals"], "TMT Steel", 150, "rods", "GOOD", 60.0, "2026-12-20", "Open"),
        (site_map["Hubballi Logistics Yard"], cat_map["sand-aggregates"], "Sand", 15, "tonnes", "GOOD", 35.0, "2026-12-05", "Open"),
        (site_map["Dharwad University Depot"], cat_map["tiles-flooring"], "Tiles", 100, "boxes", "NEW", 50.0, "2026-12-18", "Open"),
        (site_map["Bengaluru TechPark Site"], cat_map["wood-timber"], "Plywood", 40, "sheets", "NEW", 45.0, "2026-12-12", "Open"),
        (site_map["Mysuru Heritage Yard"], cat_map["doors-windows"], "Doors", 10, "doors", "ANY", 75.0, "2026-12-25", "Open"),
        (site_map["Kolhapur Steel Yard"], cat_map["pipes-plumbing"], "Pipes", 50, "pipes", "GOOD", 50.0, "2026-12-14", "Open"),
        (site_map["Mangaluru Port Wharf Yard"], cat_map["paints-coatings"], "Paint", 20, "buckets", "NEW", 30.0, "2026-12-30", "Open"),
    ]

    cur.executemany("""
        INSERT INTO Requests (site_id, category_id, material_name, required_quantity, unit, preferred_condition, max_distance_km, needed_by, status)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, requests_data)

    # 6. Transactions / Exchanges across multiple statuses
    # Pending, Accepted, Completed, Rejected, Cancelled
    cur.execute("SELECT id FROM Materials WHERE title LIKE '%OPC 53 Grade%'")
    cement_mat_id = cur.fetchone()[0]

    cur.execute("SELECT id FROM Materials WHERE title LIKE '%Tata Tiscon%'")
    steel_mat_id = cur.fetchone()[0]

    cur.execute("SELECT id FROM Materials WHERE title LIKE '%Kajaria%'")
    tiles_mat_id = cur.fetchone()[0]

    cur.execute("SELECT id FROM Materials WHERE title LIKE '%Plastering M-Sand%'")
    sand_mat_id = cur.fetchone()[0]

    transactions_data = [
        # Completed exchange (cement reused)
        (cement_mat_id, 2, user_map["tejas@huddarconstructions.in"], user_map["sritej@kadaminfra.in"], 50, 18000.0, "Completed", "Site delivery handled by Tata 407. Material inspected and verified."),
        # Accepted exchange (steel delivery scheduled)
        (steel_mat_id, 3, user_map["vighnesh@rutkuteprojects.in"], user_map["rajesh@belagavibricks.in"], 40, 35200.0, "Accepted", "Terms agreed, gate pass approved for vehicle KA-22-B-4401 on Friday morning."),
        # Pending exchange (awaiting seller review)
        (tiles_mat_id, 5, user_map["ananya@deccanrealty.com"], user_map["sritej@kadaminfra.in"], 30, 21600.0, "Pending", "Requesting delivery to Hebbal site; can arrange own transport."),
        # Rejected exchange
        (sand_mat_id, 4, user_map["sunil@shivajiconstructions.in"], user_map["sritej@kadaminfra.in"], 5, 7000.0, "Rejected", "Requested quantity below minimum required threshold for inter-district transit."),
        # Cancelled exchange
        (cement_mat_id, 2, user_map["vrushabh@patilbuild.in"], user_map["sritej@kadaminfra.in"], 20, 7200.0, "Cancelled", "Alternative batch arranged locally in Bengaluru due to urgency."),
    ]

    cur.executemany("""
        INSERT INTO Transactions (material_id, request_id, requester_user_id, seller_user_id, allocated_quantity, total_price, status, notes)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, transactions_data)

    # 7. Inquiries (message threads)
    inquiries_data = [
        (cement_mat_id, user_map["tejas@huddarconstructions.in"], user_map["sritej@kadaminfra.in"], "Hello Sritej, how fresh are these cement bags? What is the manufacturing date stamped?"),
        (cement_mat_id, user_map["sritej@kadaminfra.in"], user_map["tejas@huddarconstructions.in"], "Hi Tejas, they are from the October 2026 batch. Sealed, completely lump-free, stored on plastic sheets."),
        (steel_mat_id, user_map["vighnesh@rutkuteprojects.in"], user_map["rajesh@belagavibricks.in"], "Are mill test certificates available for the 16mm Tata Tiscon bars?"),
        (steel_mat_id, user_map["rajesh@belagavibricks.in"], user_map["vighnesh@rutkuteprojects.in"], "Yes Vighnesh, full test certificates from Tata Steel authorized distributor are available."),
    ]
    cur.executemany("""
        INSERT INTO Inquiries (material_id, sender_user_id, receiver_user_id, message)
        VALUES (?, ?, ?, ?)
    """, inquiries_data)

    # 8. Favorites
    favorites_data = [
        (user_map["sritej@kadaminfra.in"], steel_mat_id),
        (user_map["sritej@kadaminfra.in"], tiles_mat_id),
        (user_map["tejas@huddarconstructions.in"], cement_mat_id),
    ]
    cur.executemany("INSERT OR IGNORE INTO Favorites (user_id, material_id) VALUES (?, ?)", favorites_data)

    # 9. In-App Notifications
    notifications_data = [
        (user_map["sritej@kadaminfra.in"], "New Exchange Request Received", "Tejas Huddar sent an exchange request for 50 bags of Ultratech Cement.", "/exchanges", 0),
        (user_map["sritej@kadaminfra.in"], "Smart Match Alert", "Your request for 1,000 Bricks has 3 high-confidence supplier plans available.", "/requests/1", 0),
        (user_map["rajesh@belagavibricks.in"], "Exchange Request Accepted", "Exchange #2 for 40 rods of TMT Steel has been accepted by Vighnesh Rutkute.", "/exchanges", 1),
    ]
    cur.executemany("""
        INSERT INTO Notifications (user_id, title, message, link, is_read)
        VALUES (?, ?, ?, ?, ?)
    """, notifications_data)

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
    print("  User 1   : sritej@kadaminfra.in       Password: BuilderPass123!")
    print("  User 2   : tejas@huddarconstructions.in Password: BuilderPass123!")
    print("  User 3   : vighnesh@rutkuteprojects.in Password: BuilderPass123!")
    print("  User 4   : vrushabh@patilbuild.in     Password: BuilderPass123!")
    print("  User 5   : rajesh@belagavibricks.in   Password: BuilderPass123!")
    print(" Benchmark 1,000-bricks setup: Site R needs 1,000 bricks.")
    print(" Sites A (600), B (300), C (500), D (400) seeded with exact coords.")
    print("=" * 60 + "\n")

if __name__ == "__main__":
    main()
