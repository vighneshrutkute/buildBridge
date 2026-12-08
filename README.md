# BuildBridge – Construction Surplus Material Exchange

A mobile-first Flask + SQLite web app and installable PWA connecting Indian construction sites, yards, and contractors to exchange surplus building materials using deterministic Data Structures & Algorithms (no AI/ML).

---

## Key Features

- **Surplus Marketplace & Smart Matching:** Browse verified surplus inventory across India (`Bricks`, `Cement` strictly in `50 kg` bags, `TMT Steel`, `Tiles & Granite`, `Sand & Aggregates`, `Timber & Plywood`, `Pipes`, `Electrical`, `Paints`). Requirements compute optimal multi-supplier sourcing plans (`6-step DSA pipeline`).
- **Interactive Map & Shortest Corridor Path:** Whole-India Leaflet map (`/map`) supporting category/radius filters and animated **source-to-destination graph pathfinding** with candidate branch fading.
- **Visual DSA Judge Console (`/judge`):** PIN-protected (`bridge2026`) technical dashboard featuring interactive Merge Sort distance bars, Min-Heap priority tree, Binary Search strip, **Dijkstra Shortest-Path map visualizer**, live SQLite requirement trace, and `ChangeLog` trigger audit.
- **Platform Admin Console (`/admin`):** Role-protected administration dashboard for searching/deleting contractor accounts, removing listings (with disk image cleanup and transaction notifications), and issuing 24-hour password reset codes.
- **Minimalist PWA & Theme Support:** Clean geometric tied-arch bridge icon, ~2.2s animated cold-start splash screen, offline shell (`/offline`), and Light / Dark / System themes.

---

## Project Structure

```
buildbridge/
├── app.py                  # Flask application factory & blueprint wiring
├── config.py               # Environment & SQLite/upload settings
├── db.py / migrate.py      # SQLite WAL connection & schema migration
├── schema.sql              # Normalized tables & ChangeLog audit triggers
├── seed.py                 # Nationwide clean seed data & 1,000-bricks cluster
├── demo_matching.py        # CLI walkthrough for the 1,000-bricks benchmark
├── admin.py / judge.py     # Role-gated Admin Console & PIN-gated Judge Console
├── auth.py / listings.py / requests_bp.py / exchanges.py / api.py / pages.py
├── security.py / images.py / icons.py / generate_icons.py / wsgi.py
├── dsa/                    # Pure-Python DSA package (no sorted/.sort/heapq)
│   ├── filtering.py        # Step 1: Material/condition/distance filtering
│   ├── geo.py              # Step 2: Haversine distance formula (km)
│   ├── sorting.py          # Step 3: O(n log n) Merge Sort
│   ├── matching.py         # Step 4–5: Greedy allocation + MinHeap plan ranking
│   ├── searching.py        # Step 6: O(log n) Binary Search single-fit check
│   ├── heap.py             # Custom binary MinHeap (priority queue)
│   └── graph.py            # Dijkstra shortest corridor path using MinHeap
├── scripts/fetch_photos.py # Duplicate/near-identical image audit checker
├── static/                 # CSS, JS, PWA manifest/SW, minimalist icons, WebP photos
├── templates/              # Jinja2 templates
├── docs/                   # ASSUMPTIONS.md, IMAGE_AUDIT.md, DEPLOY_PYTHONANYWHERE.md
└── tests/                  # Unit & integration tests (44 tests)
```

---

## Quickstart (Local)

```bash
pip install -r requirements.txt
python3 seed.py --reset
python3 app.py
```

Open **`http://127.0.0.1:5001`** in your browser.

---

## Running Tests & CLI Verification

```bash
# Run full unit, DSA, obscurity, theme, graph routing & integration test suite
python3 -m unittest discover -s tests -v

# Run 1,000-bricks smart matching walkthrough
python3 demo_matching.py

# Verify material image uniqueness
python3 scripts/fetch_photos.py
```

---

## Accounts & Consoles

| Role / Console | Access Details |
|---|---|
| **Admin Account** | Login at `/auth/login` with `admin@buildbridge.in` / `AdminPass123!`, then visit `/admin` (or click **Admin** in header). |
| **Contractor Demo Logins** | `ramesh@deccaninfra.in`, `kavita@hyderabadbrickworks.in`, `arvind@vermaconstructions.in` (`BuilderPass123!`). |
| **Academic Judge Console** | Go to `/about`, click the subtle `.` at the end of the project intro sentence, and enter PIN **`bridge2026`** to unlock `/judge`. Returns `404` without PIN. |

---

## Deployment

See [`docs/DEPLOY_PYTHONANYWHERE.md`](docs/DEPLOY_PYTHONANYWHERE.md) for PythonAnywhere setup, WSGI configuration (`create_app()`), `.env` variables, and static file mappings.

---
## Public URL
https://vighnesh24.pythonanywhere.com/
Visit for live demonstration.
