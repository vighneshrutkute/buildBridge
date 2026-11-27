"""seed.py – Seeds the BuildBridge SQLite database with realistic nationwide India data.

Covers India nationwide:
  - At least 25 sites across at least 20 different cities (Delhi NCR, Mumbai, Bengaluru,
    Chennai, Kolkata, Hyderabad, Ahmedabad, Jaipur, Lucknow, Patna, Bhopal, Indore,
    Nagpur, Bhubaneswar, Guwahati, Chandigarh, Dehradun, Kochi, Visakhapatnam,
    Coimbatore, Surat, Ranchi, Raipur, Shimla).
  - Accurate Indian lat/long coordinates, realistic INR (₹) prices.
  - Benchmark 1,000-bricks scenario (Site R + Sites A, B, C, D) placed in a neutral metro
    (Hyderabad) with exact distances (~3 km, ~5 km, ~8 km, ~2 km) yielding:
    Plan: Site D (400) + Site A (600) = 1,000 units, leftover 0.
  - Generic Indian user names and organization names (no student names).
"""
import sys
import argparse
from pathlib import Path
from werkzeug.security import generate_password_hash
from config import Config
from db import get_standalone_db

def run_schema(conn, reset=False):
    """Run schema.sql against the given connection."""
    schema_path = Config.BASE_DIR / "schema.sql"
    with open(schema_path, "r", encoding="utf-8") as f:
        script = f.read()

    if reset:
        # Disable foreign keys temporarily while dropping tables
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
    conn.commit()

def seed_database(conn):
    cur = conn.cursor()

    # 1. Categories
    categories_data = [
        ("Bricks & Blocks", "bricks-blocks", "bricks", "Clay bricks, AAC blocks, fly ash bricks, concrete hollow blocks"),
        ("Cement & Concrete", "cement-concrete", "cement", "OPC, PPC, white cement, concrete admixtures, precast pavers"),
        ("Steel & Metals", "steel-metals", "steel", "TMT bars, structural MS angles, binding wire, mesh, MS pipes"),
        ("Tiles & Flooring", "tiles-flooring", "tiles", "Vitrified tiles, ceramic wall tiles, granite slabs, marble, kota stone"),
        ("Sand & Aggregates", "sand-aggregates", "sand", "River sand, M-sand, plastering sand, 20mm & 40mm blue metal aggregates"),
        ("Wood & Timber", "wood-timber", "timber", "Structural timber, plywood, shuttering ply, flush doors, wooden frames"),
        ("Pipes & Plumbing", "pipes-plumbing", "pipes", "CPVC pipes, PVC drainage pipes, sanitary fixtures, brass valves"),
        ("Doors & Windows", "doors-windows", "doors", "UPVC windows, aluminum sliding frames, fire doors, laminated flush doors"),
        ("Electrical & Lighting", "electrical", "electrical", "Armored copper cables, conduit pipes, switchgear, distribution panels"),
        ("Paints & Finishes", "paints-coatings", "paint", "Exterior emulsion, epoxy primers, waterproofing chemical slurry"),
    ]

    cur.executemany("""
        INSERT OR IGNORE INTO Categories (name, slug, icon, description)
        VALUES (?, ?, ?, ?)
    """, categories_data)

    cur.execute("SELECT slug, id FROM Categories")
    cat_map = dict(cur.fetchall())

    # 2. Users (1 admin, 15 generic Indian contractors, builders, and yard managers)
    common_hash = generate_password_hash("BuilderPass123!", method="pbkdf2:sha256")
    admin_hash = generate_password_hash("AdminPass123!", method="pbkdf2:sha256")

    users_data = [
        ("System Administrator", "admin@buildbridge.in", "+91 98450 10000", "BuildBridge Operations Hub", "New Delhi", "07AAAAA0000A1Z5", admin_hash, 1),
        ("Ramesh Sharma", "ramesh@deccaninfra.in", "+91 94481 22334", "Deccan Infra Projects Pvt Ltd", "Hyderabad", "36ABCDE1234F1Z1", common_hash, 0),
        ("Kavita Reddy", "kavita@hyderabadbrickworks.in", "+91 94482 33445", "Telangana Kiln & Material Yard", "Hyderabad", "36BCDEF2345G1Z2", common_hash, 0),
        ("Arvind Verma", "arvind@vermaconstructions.in", "+91 98860 33445", "Verma & Sons Commercial Builders", "Delhi NCR", "07CDEFG3456H1Z3", common_hash, 0),
        ("Sanjay Gupta", "sanjay@mumbaimegaprojects.in", "+91 97412 44556", "Apex Coastal Infrastructure", "Mumbai", "27DEFGH4567J1Z4", common_hash, 0),
        ("Deepak Nair", "deepak@southernrealty.in", "+91 96113 55667", "Southern Horizon Promoters", "Bengaluru", "29EFGHI5678K1Z5", common_hash, 0),
        ("Sunita Sundaram", "sunita@chennaicivil.in", "+91 94220 66778", "Sundaram Structural Works", "Chennai", "33FGHIJ6789L1Z6", common_hash, 0),
        ("Alok Banerjee", "alok@bengalinfra.in", "+91 98440 77889", "Howrah Heavy Civil Projects", "Kolkata", "19GHIJK7890M1Z7", common_hash, 0),
        ("Manish Patel", "manish@gujaratbuildmart.in", "+91 98220 88990", "Sabarmati Logistics & Yards", "Ahmedabad", "24HIJKL8901N1Z8", common_hash, 0),
        ("Rajendra Shekhawat", "rajendra@jaipurstonemart.in", "+91 98901 99001", "Marwar Heritage Masonry", "Jaipur", "08IJKLM9012P1Z9", common_hash, 0),
        ("Pooja Mishra", "pooja@awadhbuilders.in", "+91 98230 11223", "Awadh Urban Infra", "Lucknow", "09JKLMN0123Q1Z0", common_hash, 0),
        ("Vikram Singh", "vikram@malwaconstructions.in", "+91 98221 22334", "Malwa Precast Technologies", "Indore", "23KLMNO1234R1Z1", common_hash, 0),
        ("Prakash Mahapatra", "prakash@odishasteels.in", "+91 94370 33445", "Kalinga Structural Logistics", "Bhubaneswar", "21LMNOP2345S1Z2", common_hash, 0),
        ("Tsering Barua", "tsering@assamdepot.in", "+91 94350 44556", "Brahmaputra Civil Contractors", "Guwahati", "18MNOPQ3456T1Z3", common_hash, 0),
        ("Harpreet Sandhu", "harpreet@punjabcivil.in", "+91 98140 55667", "Sandhu High-Rise Constructions", "Chandigarh", "04NOPQR4567U1Z4", common_hash, 0),
        ("Mathew George", "mathew@keralabuild.in", "+91 94470 66778", "Malabar Coastal Structures", "Kochi", "32OPQRS5678V1Z5", common_hash, 0),
    ]

    cur.executemany("""
        INSERT INTO Users (name, email, phone, organisation, city, gst_number, password_hash, is_admin)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, users_data)

    cur.execute("SELECT email, id FROM Users")
    user_map = dict(cur.fetchall())

    # 3. Sites: At least 25 sites in 20+ cities nationwide
    # Neutral Metro Benchmark Cluster in Hyderabad:
    # Site R (Requester): HITEC City (17.4435, 78.3772)
    # Site D: Madhapur (~2.0 km) -> (17.4485, 78.3945)
    # Site A: Kondapur (~3.0 km) -> (17.4645, 78.3620)
    # Site B: Gachibowli (~5.0 km) -> (17.4400, 78.3300)
    # Site C: Kukatpally (~8.0 km) -> (17.4950, 78.4100)
    sites_data = [
        # Hyderabad Benchmark 1,000-bricks cluster
        (user_map["ramesh@deccaninfra.in"], "Site R", "HITEC City Phase 2, Near Cyber Towers", "Hyderabad", "Telangana", 17.4435, 78.3772, "+91 94481 22334"),
        (user_map["kavita@hyderabadbrickworks.in"], "Site A", "Plot 42, Kondapur Industrial Depot", "Hyderabad", "Telangana", 17.4645, 78.3620, "+91 94482 33445"),
        (user_map["ramesh@deccaninfra.in"], "Site B", "Old Mumbai Hwy, Near Gachibowli Junction", "Hyderabad", "Telangana", 17.4400, 78.3300, "+91 94481 22334"),
        (user_map["kavita@hyderabadbrickworks.in"], "Site C", "Phase 2, Kukatpally Industrial Estate", "Hyderabad", "Telangana", 17.4950, 78.4100, "+91 94482 33445"),
        (user_map["ramesh@deccaninfra.in"], "Site D", "Survey 89, Madhapur Main Road", "Hyderabad", "Telangana", 17.4485, 78.3945, "+91 94481 22334"),

        # 20+ Nationwide Cities Across India
        (user_map["arvind@vermaconstructions.in"], "Delhi NCR Logistics Yard", "Sector 62, Noida Industrial Hub", "Delhi NCR", "Uttar Pradesh", 28.6280, 77.3649, "+91 98860 33445"),
        (user_map["arvind@vermaconstructions.in"], "Gurugram Metro Depot", "Golf Course Ext Road, Sector 65", "Delhi NCR", "Haryana", 28.4120, 77.0650, "+91 98860 33446"),
        (user_map["sanjay@mumbaimegaprojects.in"], "Mumbai BKC Commercial Site", "G Block, Bandra Kurla Complex", "Mumbai", "Maharashtra", 19.0657, 72.8687, "+91 97412 44556"),
        (user_map["sanjay@mumbaimegaprojects.in"], "Navi Mumbai Vashi Depot", "Turbhe MIDC, Sector 20", "Mumbai", "Maharashtra", 19.0760, 73.0033, "+91 97412 44557"),
        (user_map["deepak@southernrealty.in"], "Bengaluru Whitefield Site", "ITPL Main Road, Whitefield", "Bengaluru", "Karnataka", 12.9863, 77.7340, "+91 96113 55667"),
        (user_map["deepak@southernrealty.in"], "Bengaluru Peenya Yard", "Phase 1, Peenya Industrial Area", "Bengaluru", "Karnataka", 13.0285, 77.5195, "+91 96113 55668"),
        (user_map["sunita@chennaicivil.in"], "Chennai Guindy Yard", "Guindy Industrial Estate", "Chennai", "Tamil Nadu", 13.0067, 80.2025, "+91 94220 66778"),
        (user_map["alok@banerjee@bengalinfra.in" if "alok@banerjee@bengalinfra.in" in user_map else "alok@bengalinfra.in"], "Kolkata Rajarhat Project", "Action Area II, New Town", "Kolkata", "West Bengal", 22.5867, 88.4735, "+91 98440 77889"),
        (user_map["manish@gujaratbuildmart.in"], "Ahmedabad Sanand Yard", "Sanand GIDC Industrial Corridor", "Ahmedabad", "Gujarat", 22.9870, 72.3810, "+91 98220 88990"),
        (user_map["rajendra@jaipurstonemart.in"], "Jaipur Sitapura Depot", "Sitapura Industrial Area, Tonk Road", "Jaipur", "Rajasthan", 26.7820, 75.8260, "+91 98901 99001"),
        (user_map["pooja@awadhbuilders.in"], "Lucknow Gomti Nagar Site", "Vibhuti Khand, Gomti Nagar", "Lucknow", "Uttar Pradesh", 26.8720, 81.0120, "+91 98230 11223"),
        (user_map["arvind@vermaconstructions.in"], "Patna Danapur Logistics Hub", "Danapur Cantonment Road", "Patna", "Bihar", 25.6320, 85.0450, "+91 98860 33447"),
        (user_map["vikram@malwaconstructions.in"], "Bhopal Govindpura Yard", "Govindpura Industrial Area", "Bhopal", "Madhya Pradesh", 23.2510, 77.4580, "+91 98221 22335"),
        (user_map["vikram@malwaconstructions.in"], "Indore Pithampur Depot", "Sector 3, Pithampur Industrial Zone", "Indore", "Madhya Pradesh", 22.6140, 75.6820, "+91 98221 22334"),
        (user_map["sanjay@mumbaimegaprojects.in"], "Nagpur Butibori Yard", "MIDC Butibori Industrial Area", "Nagpur", "Maharashtra", 20.9250, 78.9920, "+91 97412 44558"),
        (user_map["prakash@odishasteels.in"], "Bhubaneswar Mancheswar Site", "Mancheswar Industrial Estate", "Bhubaneswar", "Odisha", 20.3120, 85.8640, "+91 94370 33445"),
        (user_map["tsering@assamdepot.in"], "Guwahati Betkuchi Yard", "Betkuchi ISBT Bypass Corridor", "Guwahati", "Assam", 26.1150, 91.7240, "+91 94350 44556"),
        (user_map["harpreet@sandhu@punjabcivil.in" if "harpreet@sandhu@punjabcivil.in" in user_map else "harpreet@punjabcivil.in"], "Chandigarh Mohali Industrial Site", "Sector 82, JLPL Industrial Area", "Chandigarh", "Punjab", 30.6720, 76.7350, "+91 98140 55667"),
        (user_map["arvind@vermaconstructions.in"], "Dehradun Selaqui Depot", "Selaqui Pharma & Industrial Area", "Dehradun", "Uttarakhand", 30.3680, 77.8540, "+91 98860 33448"),
        (user_map["mathew@keralabuild.in"], "Kochi Kalamassery Hub", "Kinfra Hi-Tech Park, Kalamassery", "Kochi", "Kerala", 10.0540, 76.3260, "+91 94470 66778"),
        (user_map["sunita@chennaicivil.in"], "Coimbatore Peelamedu Depot", "Peelamedu Industrial Zone, Avinashi Rd", "Coimbatore", "Tamil Nadu", 11.0280, 77.0120, "+91 94220 66779"),
        (user_map["manish@gujaratbuildmart.in"], "Surat Sachin GIDC Site", "Road No 3, Sachin Industrial Area", "Surat", "Gujarat", 21.0820, 72.8750, "+91 98220 88991"),
        (user_map["prakash@odishasteels.in"], "Visakhapatnam Autonagar Yard", "Autonagar Industrial Corridor, Gajuwaka", "Visakhapatnam", "Andhra Pradesh", 17.6980, 83.1890, "+91 94370 33446"),
        (user_map["prakash@odishasteels.in"], "Ranchi Namkum Depot", "Tatisilwai Industrial Area", "Ranchi", "Jharkhand", 23.3620, 85.3950, "+91 94370 33447"),
        (user_map["vikram@malwaconstructions.in"], "Raipur Urla Industrial Yard", "Urla Industrial Growth Centre", "Raipur", "Chhattisgarh", 21.3120, 81.6050, "+91 98221 22336"),
        (user_map["harpreet@sandhu@punjabcivil.in" if "harpreet@sandhu@punjabcivil.in" in user_map else "harpreet@punjabcivil.in"], "Shimla Shoghi Depot", "Shoghi Industrial Area, NH-5", "Shimla", "Himachal Pradesh", 31.0420, 77.1280, "+91 98140 55668"),
    ]

    cur.executemany("""
        INSERT INTO Sites (user_id, name, address, city, state, latitude, longitude, contact)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, sites_data)

    cur.execute("SELECT name, id FROM Sites")
    site_map = dict(cur.fetchall())

    # 4. Materials Listings (Nationwide listings across all categories with realistic ₹ prices)
    # The first 4 listings are Sites A, B, C, D with Bricks for the 1000-bricks example:
    # A: 600 @ ~3 km, price 5.0, Good
    # B: 300 @ ~5 km, price 5.0, Good
    # C: 500 @ ~8 km, price 5.0, Good
    # D: 400 @ ~2 km, price 5.0, Good
    materials_data = [
        # Benchmark 1000-bricks cluster
        (site_map["Site A"], cat_map["bricks-blocks"], "Surplus Red Clay Kiln Bricks", "Bricks", "Leftover wire-cut standard red clay bricks from commercial complex masonry. Stacked on pallets and weather-covered.", 600, "pieces", 5.00, "GOOD", 1, 100, "Active"),
        (site_map["Site B"], cat_map["bricks-blocks"], "High-Strength Red Bricks", "Bricks", "Excess red bricks from residential layout boundary wall construction. Uniform size and well burnt.", 300, "pieces", 5.00, "GOOD", 1, 50, "Active"),
        (site_map["Site C"], cat_map["bricks-blocks"], "Standard Modular Red Bricks", "Bricks", "Unused surplus standard bricks stored inside industrial shed. Clean condition, zero mortar residue.", 500, "pieces", 5.00, "GOOD", 1, 100, "Active"),
        (site_map["Site D"], cat_map["bricks-blocks"], "Clean Surplus Red Kiln Bricks", "Bricks", "Surplus from warehouse foundation project. High compressive strength, sharp edges, ready for immediate transport.", 400, "pieces", 5.00, "GOOD", 1, 100, "Active"),

        # Extra brick/block listings
        (site_map["Delhi NCR Logistics Yard"], cat_map["bricks-blocks"], "AAC Lightweight Autoclaved Blocks (600x200x150)", "AAC Blocks", "Unbroken excess AAC thermal blocks from hospital wing expansion. Dry covered storage.", 750, "blocks", 62.00, "NEW", 1, 50, "Active"),
        (site_map["Mumbai BKC Commercial Site"], cat_map["bricks-blocks"], "Heavy Solid Concrete Masonry Blocks", "Concrete Blocks", "Surplus solid concrete loadbearing blocks (400x200x200 mm). High grade vibration compacted.", 320, "blocks", 42.00, "NEW", 1, 50, "Active"),
        (site_map["Ahmedabad Sanand Yard"], cat_map["bricks-blocks"], "Fly Ash Eco Bricks", "Fly Ash Bricks", "High-density machine pressed fly ash bricks with smooth finish. Surplussed from industrial park.", 1800, "pieces", 4.20, "GOOD", 1, 200, "Active"),

        # Cement & Concrete
        (site_map["Site R"], cat_map["cement-concrete"], "Ultratech Super OPC 53 Grade Cement", "Cement", "Freshly procured, unopened bags stored on wooden pallets covered with heavy tarpaulin.", 150, "bags", 360.00, "NEW", 1, 20, "Active"),
        (site_map["Bengaluru Whitefield Site"], cat_map["cement-concrete"], "Ambuja Kawach Water-Shield PPC Cement", "Cement", "Water-repellent Portland Pozzolana Cement bags leftover from basement retaining wall.", 220, "bags", 345.00, "NEW", 1, 25, "Active"),
        (site_map["Jaipur Sitapura Depot"], cat_map["cement-concrete"], "Birla White Wall Seal White Cement", "White Cement", "Unopened 25 kg bags of premium white Portland cement for architectural trim & grouting.", 80, "bags", 410.00, "NEW", 1, 10, "Active"),
        (site_map["Chennai Guindy Yard"], cat_map["cement-concrete"], "Sika ViscoCrete Superplasticizer Admixture", "Concrete Admixture", "Surplus 20-litre carboys of high-range water reducing chemical admixture.", 18, "drums", 1850.00, "NEW", 1, 2, "Active"),

        # Steel & Metals
        (site_map["Site A"], cat_map["steel-metals"], "Tata Tiscon 550D TMT Steel Rebars (16mm)", "TMT Steel", "12m full-length rebar bundles with ISI certification and test certificates. Surface rust only.", 240, "rods", 880.00, "GOOD", 1, 20, "Active"),
        (site_map["Mumbai BKC Commercial Site"], cat_map["steel-metals"], "JSW Neosteel Fe 500D TMT Bars (12mm)", "TMT Steel", "Surplus rebars from commercial tower slab. Straight lengths without bends.", 350, "rods", 540.00, "GOOD", 1, 25, "Active"),
        (site_map["Kolkata Rajarhat Project"], cat_map["steel-metals"], "Mild Steel Angles (50x50x6 mm)", "MS Angle", "Structural steel angle sections, 6 metre uniform lengths. Prime grade from PEB shed construction.", 65, "lengths", 1450.00, "NEW", 1, 5, "Active"),
        (site_map["Chandigarh Mohali Industrial Site"], cat_map["steel-metals"], "GI Binding Wire Bundles (18 Gauge)", "Binding Wire", "Zinc-coated galvanized annealed binding wire rolls. Corrosion-resistant.", 45, "bundles", 480.00, "NEW", 1, 5, "Active"),
        (site_map["Bhubaneswar Mancheswar Site"], cat_map["steel-metals"], "MS Welded Mesh Fabric (8mm spacing 150x150)", "Welded Mesh", "Prefabricated steel reinforcement mats for heavy driveways and pavement slabs.", 30, "sheets", 1200.00, "GOOD", 1, 4, "Active"),

        # Tiles & Flooring
        (site_map["Site B"], cat_map["tiles-flooring"], "Kajaria 600x600 mm Glazed Vitrified Tiles", "Tiles", "Glossy Italian marble finish porcelain tiles. Boxed in original corrugated packaging.", 180, "boxes", 720.00, "NEW", 1, 10, "Active"),
        (site_map["Bengaluru Peenya Yard"], cat_map["tiles-flooring"], "Sadarahalli Grey Granite Polished Slabs", "Granite Slabs", "Polished 20mm granite counter and flooring slabs (size 8x3 feet). Perfect for kitchen or sills.", 42, "slabs", 1150.00, "NEW", 1, 5, "Active"),
        (site_map["Jaipur Sitapura Depot"], cat_map["tiles-flooring"], "Natural Kota Stone Floor Slabs (22x22 inches)", "Kota Stone", "Pre-cut fine-grained limestone flooring slabs. Calibrated 25mm thickness.", 260, "pieces", 68.00, "GOOD", 1, 25, "Active"),
        (site_map["Kochi Kalamassery Hub"], cat_map["tiles-flooring"], "Somany Anti-Skid Ceramic Floor Tiles (300x300)", "Tiles", "Rustic matte exterior balcony and restroom anti-slip tiles. 12 pieces per carton.", 95, "boxes", 380.00, "NEW", 1, 10, "Active"),

        # Sand & Aggregates
        (site_map["Site D"], cat_map["sand-aggregates"], "Double-Washed Plastering M-Sand", "Sand", "Clean silt-free manufactured sand for fine interior plaster and brick jointing.", 12, "tonnes", 1400.00, "NEW", 1, 2, "Active"),
        (site_map["Gurugram Metro Depot"], cat_map["sand-aggregates"], "River Sand (Coarse Concrete Sand)", "Sand", "Certified natural riverbed sand with balanced grain grading. Screened for debris.", 25, "tonnes", 2600.00, "GOOD", 1, 3, "Active"),
        (site_map["Indore Pithampur Depot"], cat_map["sand-aggregates"], "20mm Blue Metal Crushed Aggregate", "Aggregates", "Machine-crushed basalt rock aggregate, cubic shape, for slab concrete.", 35, "tonnes", 850.00, "NEW", 1, 5, "Active"),
        (site_map["Nagpur Butibori Yard"], cat_map["sand-aggregates"], "40mm Coarse Aggregate for Foundations", "Aggregates", "Hard blue granite stones for mass concrete and road sub-base bedding.", 40, "tonnes", 720.00, "NEW", 1, 5, "Active"),

        # Wood & Timber
        (site_map["Site R"], cat_map["wood-timber"], "CenturyPly 18mm Marine BWP Plywood", "Plywood", "Boiling water-proof 710 grade plywood sheets (8x4 ft). Uncut, surplus from modular kitchen batch.", 28, "sheets", 2350.00, "NEW", 1, 4, "Active"),
        (site_map["Guwahati Betkuchi Yard"], cat_map["wood-timber"], "Reclaimed Honne / Teak Wood Ceiling Beams", "Timber", "Salvaged structural timber beams from antique bungalow renovation. Seasoned and termite-free.", 16, "beams", 3800.00, "SALVAGED", 1, 2, "Active"),
        (site_map["Navi Mumbai Vashi Depot"], cat_map["wood-timber"], "Film Faced Shuttering Plywood (12mm, 34 kg)", "Plywood", "Phenolic coated concrete formwork ply sheets. Handled carefully, reusable for multiple pours.", 60, "sheets", 1250.00, "GOOD", 1, 10, "Active"),
        (site_map["Dehradun Selaqui Depot"], cat_map["wood-timber"], "Pine Wood Scaffolding Battens", "Timber", "Heavy-duty cross battens (4x2.5 inches, 10ft lengths) for temporary roof support.", 55, "pieces", 420.00, "GOOD", 1, 5, "Active"),

        # Pipes & Plumbing
        (site_map["Site A"], cat_map["pipes-plumbing"], "Finolex 110mm SWR PVC Drainage Pipes", "PVC Pipes", "ISI marked 3-metre rigid soil, waste, and rainwater pipes with rubber ring socket joints.", 40, "lengths", 460.00, "NEW", 1, 5, "Active"),
        (site_map["Delhi NCR Logistics Yard"], cat_map["pipes-plumbing"], "Astral CPVC Pro Water Pipes (1 inch, SDR 11)", "CPVC Pipes", "Chlorinated polyvinyl chloride hot/cold water plumbing pipes. 5-metre lengths, lead-free.", 70, "lengths", 380.00, "NEW", 1, 10, "Active"),
        (site_map["Surat Sachin GIDC Site"], cat_map["pipes-plumbing"], "Zoloto Bronze Ball Valves (25mm Full Bore)", "Plumbing Valves", "Heavy-duty threaded bronze ball valves with stainless steel lever for line isolation.", 24, "pieces", 620.00, "NEW", 1, 4, "Active"),
        (site_map["Lucknow Gomti Nagar Site"], cat_map["pipes-plumbing"], "Hindware Wall-Hung Ceramic Water Closets", "Sanitary Ware", "White vitreous china rimless EWCs with soft-close seat covers. In original bubble wrap.", 12, "units", 3400.00, "NEW", 1, 2, "Active"),

        # Doors & Windows
        (site_map["Site B"], cat_map["doors-windows"], "Fenesta UPVC Casement Windows (1200x1200mm)", "UPVC Windows", "Double glazed clear float glass with insect mesh screens. Surplus from residential villa wing.", 8, "sets", 5200.00, "NEW", 1, 1, "Active"),
        (site_map["Chennai Guindy Yard"], cat_map["doors-windows"], "Greenlam Laminated Solid Core Flush Doors", "Doors", "Water-resistant hardwood core doors with walnut woodgrain laminate. Dimensions 80x36 inches.", 15, "doors", 2800.00, "NEW", 1, 2, "Active"),
        (site_map["Ahmedabad Sanand Yard"], cat_map["doors-windows"], "Jindal Aluminum 3-Track Sliding Window Frames", "Window Frames", "Anodized bronze finish extruded aluminum window frames with smooth nylon rollers.", 14, "frames", 3100.00, "GOOD", 1, 2, "Active"),
        (site_map["Ranchi Namkum Depot"], cat_map["doors-windows"], "Heavy Galvanized Steel Fire Exit Doors", "Fire Doors", "2-hour fire-rated insulated steel panic doors complete with push-bar hardware.", 4, "sets", 9800.00, "NEW", 1, 1, "Active"),

        # Electrical
        (site_map["Site C"], cat_map["electrical"], "Polycab 4-Core 16 sq mm Armored Copper Cable", "Electrical Cable", "Heavy underground power feeder cable on wooden drum spool. Approx 110 metres leftover.", 110, "metres", 240.00, "NEW", 1, 20, "Active"),
        (site_map["Bengaluru Whitefield Site"], cat_map["electrical"], "Schneider EasyPact 100A 4-Pole MCCB", "Switchgear", "Thermal magnetic trip breaker unit with 25kA breaking capacity. Tested & boxed.", 6, "units", 4100.00, "NEW", 1, 1, "Active"),
        (site_map["Coimbatore Peelamedu Depot"], cat_map["electrical"], "Anchor Roma Modular Light Switches & Sockets", "Modular Switches", "White modular plates, 6A switches, and universal 3-pin shuttered socket assortments.", 140, "pieces", 45.00, "NEW", 1, 20, "Active"),
        (site_map["Visakhapatnam Autonagar Yard"], cat_map["electrical"], "Precision 25mm Heavy Duty PVC Conduit Pipes", "Conduit Pipes", "Black rigid unplasticized conduit pipes for surface/recessed electrical wiring. 3m.", 180, "lengths", 82.00, "NEW", 1, 25, "Active"),

        # Paints & Coatings
        (site_map["Site D"], cat_map["paints-coatings"], "Asian Paints Apex Ultima Exterior Emulsion", "Paint", "20-litre sealed drums of brilliant white weather-defense exterior acrylic emulsion.", 14, "drums", 3250.00, "NEW", 1, 2, "Active"),
        (site_map["Jaipur Sitapura Depot"], cat_map["paints-coatings"], "Dr. Fixit Fastflex Waterproofing Slurry (24kg)", "Waterproofing", "Two-component flexible cementitious polymer coating for sunken slabs and water tanks.", 20, "kits", 1950.00, "NEW", 1, 2, "Active"),
        (site_map["Kochi Kalamassery Hub"], cat_map["paints-coatings"], "Berger Walmasta Exterior Base Coat Primer", "Paint Primer", "Water-based alkali resistant primer for porous exterior plaster surfaces. 20L cans.", 16, "cans", 1450.00, "NEW", 1, 2, "Active"),
        (site_map["Patna Danapur Logistics Hub"], cat_map["paints-coatings"], "Pidilite Epoxy Grout Chemical Compound", "Epoxy Grout", "Three-component hygienic tile joint filler for swimming pools and wet areas.", 25, "packs", 680.00, "NEW", 1, 3, "Active"),
    ]

    cur.executemany("""
        INSERT INTO Materials (site_id, category_id, title, material_name, description, quantity, unit, price_per_unit, condition, allow_partial, min_order, status)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, materials_data)

    # 4b. ListingImages (Assign real photographs to every seeded listing)
    cur.execute("SELECT id, category_id, material_name FROM Materials")
    mat_rows = cur.fetchall()

    # Map category_id to image filenames
    cat_id_to_slug = {v: k for k, v in cat_map.items()}
    category_photos = {
        "bricks-blocks": [
            "/static/img/materials/bricks-blocks/red_bricks_stack.webp",
            "/static/img/materials/bricks-blocks/concrete_blocks.webp",
            "/static/img/materials/bricks-blocks/aac_blocks.webp",
        ],
        "cement-concrete": [
            "/static/img/materials/cement-concrete/cement_bags.webp",
            "/static/img/materials/cement-concrete/ready_mix_concrete.webp",
            "/static/img/materials/cement-concrete/concrete_pavers.webp",
        ],
        "steel-metals": [
            "/static/img/materials/steel-metals/tmt_rebar_bundle.webp",
            "/static/img/materials/steel-metals/structural_steel_angles.webp",
            "/static/img/materials/steel-metals/steel_binding_wire.webp",
        ],
        "tiles-flooring": [
            "/static/img/materials/tiles-flooring/vitrified_floor_tiles.webp",
            "/static/img/materials/tiles-flooring/granite_slabs.webp",
            "/static/img/materials/tiles-flooring/kota_stone.webp",
        ],
        "sand-aggregates": [
            "/static/img/materials/sand-aggregates/river_sand_pile.webp",
            "/static/img/materials/sand-aggregates/crushed_stone_aggregate.webp",
            "/static/img/materials/sand-aggregates/foundation_gravel.webp",
        ],
        "wood-timber": [
            "/static/img/materials/wood-timber/plywood_sheets.webp",
            "/static/img/materials/wood-timber/wooden_rafters.webp",
        ],
        "pipes-plumbing": [
            "/static/img/materials/pipes-plumbing/pvc_pipes.webp",
            "/static/img/materials/pipes-plumbing/cpvc_pipes.webp",
        ],
        "doors-windows": [
            "/static/img/materials/doors-windows/flush_doors.webp",
            "/static/img/materials/doors-windows/aluminum_windows.webp",
        ],
        "electrical": [
            "/static/img/materials/electrical/armored_cable_spool.webp",
            "/static/img/materials/electrical/conduit_wiring.webp",
            "/static/img/materials/electrical/mccb_switchgear.webp",
        ],
        "paints-coatings": [
            "/static/img/materials/paints-coatings/paint_buckets.webp",
            "/static/img/materials/paints-coatings/paint_primer.webp",
        ],
    }

    images_to_insert = []
    for mat_id, c_id, m_name in mat_rows:
        slug = cat_id_to_slug.get(c_id, "bricks-blocks")
        available_imgs = category_photos.get(slug, category_photos["bricks-blocks"])
        # Give primary image
        images_to_insert.append((mat_id, available_imgs[0], 1))
        # Add secondary image if available
        if len(available_imgs) > 1:
            images_to_insert.append((mat_id, available_imgs[1], 0))

    cur.executemany("""
        INSERT INTO ListingImages (material_id, path, is_primary)
        VALUES (?, ?, ?)
    """, images_to_insert)

    # 5. Requests (Requirements posted by sites)
    # Request #1 is the benchmark 1,000 Bricks required by Site R:
    requests_data = [
        (site_map["Site R"], cat_map["bricks-blocks"], "Bricks", 1000, "pieces", "GOOD", 25.0, "2026-12-31", "Open"),
        (site_map["Delhi NCR Logistics Yard"], cat_map["cement-concrete"], "Cement", 100, "bags", "NEW", 30.0, "2026-12-15", "Open"),
        (site_map["Mumbai BKC Commercial Site"], cat_map["steel-metals"], "TMT Steel", 80, "rods", "GOOD", 25.0, "2026-12-20", "Open"),
        (site_map["Bengaluru Whitefield Site"], cat_map["sand-aggregates"], "Sand", 15, "tonnes", "GOOD", 40.0, "2026-12-25", "Open"),
        (site_map["Chennai Guindy Yard"], cat_map["tiles-flooring"], "Tiles", 50, "boxes", "NEW", 20.0, "2026-12-18", "Open"),
        (site_map["Kolkata Rajarhat Project"], cat_map["wood-timber"], "Plywood", 20, "sheets", "NEW", 35.0, "2026-12-22", "Open"),
        (site_map["Ahmedabad Sanand Yard"], cat_map["pipes-plumbing"], "PVC Pipes", 30, "lengths", "NEW", 25.0, "2026-12-28", "Open"),
        (site_map["Jaipur Sitapura Depot"], cat_map["electrical"], "Electrical Cable", 60, "metres", "NEW", 15.0, "2026-12-19", "Open"),
        (site_map["Lucknow Gomti Nagar Site"], cat_map["paints-coatings"], "Paint", 10, "drums", "NEW", 30.0, "2026-12-30", "Open"),
    ]

    cur.executemany("""
        INSERT INTO Requests (site_id, category_id, material_name, required_quantity, unit, preferred_condition, max_distance_km, needed_by, status)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, requests_data)

    # 6. Transactions (Exchanges in various states)
    cur.execute("SELECT id FROM Materials WHERE title LIKE '%Ultratech%'")
    cement_mat_id = cur.fetchone()[0]

    cur.execute("SELECT id FROM Materials WHERE title LIKE '%Tata Tiscon%'")
    steel_mat_id = cur.fetchone()[0]

    cur.execute("SELECT id FROM Materials WHERE title LIKE '%Kajaria%'")
    tiles_mat_id = cur.fetchone()[0]

    cur.execute("SELECT id FROM Materials WHERE title LIKE '%Plastering M-Sand%'")
    sand_mat_id = cur.fetchone()[0]

    transactions_data = [
        # Completed exchange (cement reused)
        (cement_mat_id, 2, user_map["arvind@vermaconstructions.in"], user_map["ramesh@deccaninfra.in"], 50, 18000.0, "Completed", "Site delivery handled by Tata 407. Material inspected and verified."),
        # Accepted exchange (steel delivery scheduled)
        (steel_mat_id, 3, user_map["sanjay@mumbaimegaprojects.in"], user_map["kavita@hyderabadbrickworks.in"], 40, 35200.0, "Accepted", "Terms agreed, gate pass approved for vehicle TS-09-UB-4401 on Friday morning."),
        # Pending exchange (awaiting seller review)
        (tiles_mat_id, 5, user_map["sunita@chennaicivil.in"], user_map["ramesh@deccaninfra.in"], 30, 21600.0, "Pending", "Requesting delivery to site; can arrange own transport."),
        # Rejected exchange
        (sand_mat_id, 4, user_map["deepak@southernrealty.in"], user_map["ramesh@deccaninfra.in"], 5, 7000.0, "Rejected", "Requested quantity below minimum required threshold for inter-state transit."),
        # Cancelled exchange
        (cement_mat_id, 2, user_map["deepak@southernrealty.in"], user_map["ramesh@deccaninfra.in"], 20, 7200.0, "Cancelled", "Alternative batch arranged locally due to urgent schedule."),
    ]

    cur.executemany("""
        INSERT INTO Transactions (material_id, request_id, requester_user_id, seller_user_id, allocated_quantity, total_price, status, notes)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, transactions_data)

    # 7. Inquiries (message threads)
    inquiries_data = [
        (cement_mat_id, user_map["arvind@vermaconstructions.in"], user_map["ramesh@deccaninfra.in"], "Hello Ramesh, how fresh are these cement bags? What is the manufacturing date stamped?"),
        (cement_mat_id, user_map["ramesh@deccaninfra.in"], user_map["arvind@vermaconstructions.in"], "Hi Arvind, they are from the October 2026 batch. Sealed, completely lump-free, stored on plastic sheets."),
        (steel_mat_id, user_map["sanjay@mumbaimegaprojects.in"], user_map["kavita@hyderabadbrickworks.in"], "Are mill test certificates available for the 16mm Tata Tiscon bars?"),
        (steel_mat_id, user_map["kavita@hyderabadbrickworks.in"], user_map["sanjay@mumbaimegaprojects.in"], "Yes Sanjay, full test certificates from authorized distributor are available."),
    ]
    cur.executemany("""
        INSERT INTO Inquiries (material_id, sender_user_id, receiver_user_id, message)
        VALUES (?, ?, ?, ?)
    """, inquiries_data)

    # 8. Favorites
    favorites_data = [
        (user_map["ramesh@deccaninfra.in"], steel_mat_id),
        (user_map["ramesh@deccaninfra.in"], tiles_mat_id),
        (user_map["arvind@vermaconstructions.in"], cement_mat_id),
    ]
    cur.executemany("INSERT OR IGNORE INTO Favorites (user_id, material_id) VALUES (?, ?)", favorites_data)

    # 9. In-App Notifications
    notifications_data = [
        (user_map["ramesh@deccaninfra.in"], "New Exchange Request Received", "Arvind Verma sent an exchange request for 50 bags of Ultratech Cement.", "/exchanges", 0),
        (user_map["ramesh@deccaninfra.in"], "Smart Match Alert", "Your request for 1,000 Bricks has 3 high-confidence supplier plans available.", "/requests/1", 0),
        (user_map["kavita@hyderabadbrickworks.in"], "Exchange Request Accepted", "Exchange #2 for 40 rods of TMT Steel has been accepted by Sanjay Gupta.", "/exchanges", 1),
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
    print("  User 1   : ramesh@deccaninfra.in      Password: BuilderPass123!")
    print("  User 2   : kavita@hyderabadbrickworks.in Password: BuilderPass123!")
    print("  User 3   : arvind@vermaconstructions.in Password: BuilderPass123!")
    print("  User 4   : sanjay@mumbaimegaprojects.in Password: BuilderPass123!")
    print(" Benchmark 1,000-bricks setup: Site R needs 1,000 bricks in Hyderabad.")
    print(" Sites A (600), B (300), C (500), D (400) seeded with exact coords.")
    print("=" * 60 + "\n")

if __name__ == "__main__":
    main()
