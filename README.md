# BuildBridge – Construction Surplus Material Exchange and Reuse Platform

> **A lightweight, mobile-first web app (installable PWA) for construction sites, contractors, and material yards across India to exchange surplus building inventory through intelligent smart matching.**

---

## 1. Project Overview

**BuildBridge** is an engineering-first construction surplus material exchange and reuse platform developed by 5th-semester engineering students (Data Structures & Algorithms + Database Management Systems + Computer Networks + Software Engineering). In India, construction projects generate over 150 million tonnes of building surplus annually—much of which ends up in landfills due to supply-demand fragmentation. BuildBridge connects yards, builders, and contractors across the country to catalog excess materials (bricks, cement bags, TMT steel, vitrified tiles, sand, timber, pipes, and fixtures) and find matching supplies. Its central capability is **Smart Suggestions**: given a buyer requirement (such as "1,000 bricks"), the platform formulates the optimal combination of nearby suppliers that fulfills the required quantity with minimal leftover and the shortest cumulative transit distance.

---

## 2. Core Architecture Highlights

- **No AI/ML**: Built strictly on deterministic Data Structures, Algorithms, and Relational Database principles.
- **DSA Constraint**: **Zero use of Python's built-in `sorted()`, `list.sort()`, or `heapq`** anywhere in the matching engine:
  - Custom stable $O(n \log n)$ **Merge Sort** (`dsa/sorting.py`)
  - Custom $O(\log n)$ **MinHeap** (`dsa/heap.py`) with sift-up / sift-down mechanics
  - Custom $O(\log n)$ **Binary Search Best Fit** (`dsa/searching.py`)
  - Geodesic great-circle distance via spherical trigonometry **Haversine formula** (`dsa/geo.py`)
  - Bounded $O(2^n)$ **Exact Subset Search** ($n \le 12$) to verify and compare heuristic outputs against global optima
- **Database (DBMS)**:
  - SQLite 3 with Write-Ahead Logging (`PRAGMA journal_mode = WAL;`) and enforced Foreign Keys (`PRAGMA foreign_keys = ON;`)
  - Third Normal Form (3NF) relational design: `Users`, `Sites`, `Categories`, `Materials`, `ListingImages`, `Requests`, `Transactions`, `Inquiries`, `Favorites`, `Notifications`, `PasswordResets`, and `ChangeLog`
  - Automated database triggers auditing all material updates and transaction state transitions
- **Web & Security**:
  - Flask application factory with modular Blueprints (`auth`, `listings`, `requests`, `exchanges`, `api`, `judge`, `admin`, `pages`)
  - Session-bound cryptographic CSRF protection on all mutating requests
  - Password hashing via `werkzeug.security` (`pbkdf2:sha256`)
  - In-memory rate limiting against brute-force attempts and guest inquiry spam (honeypot + IP/phone limits)
  - `HttpOnly` and `SameSite=Lax` cookie hardening
  - Account deletion with historical transaction anonymization and "Download My Data" JSON export
- **Client & PWA**:
  - Progressive Web Application (`manifest.webmanifest`, service worker offline caching at `/offline`, cold-start arch bridge animation, standalone installation prompt)
  - "Blueprint & Brick" visual design system with CSS custom properties, instant light/dark boot without flash, and system theme auto-detection
  - Pinned Leaflet 1.9.4 OpenStreetMap nationwide India view (`[22.5, 79.0]`) with real-time short-polling (`/api/changes?since=<id>`)

---

## 3. Quickstart & Local Installation

### Prerequisites
- Python 3.9+ or Python 3.11+
- Virtualenv (recommended)

### Setup & Launch (One Command)
```bash
# Clone the repository
git clone https://github.com/yourusername/buildbridge.git
cd buildbridge

# Install pinned dependencies
pip install -r requirements.txt

# Rebuild database with comprehensive nationwide Indian surplus seed data (31 sites across 20+ cities)
python seed.py --reset

# Start local development server
python app.py
```

The application will be live at **`http://127.0.0.1:5001`** (or `5002`).

---

## 4. Running Tests & Demonstrations

### Run All Unit & Integration Tests
```bash
python -m unittest discover -s tests -v
```
*Executes all 38 test suites covering MinHeap, Binary Search, Merge Sort, Matching Heuristics, Guest/User/Admin workflows, Account Deletion & Guest Inquiries, Theme System, and Hidden Judge verification.*

### Run CLI Matching Demonstration
```bash
python demo_matching.py
```
*Executes the benchmark 1,000-bricks scenario (Site D + Site A = 1,000 units, leftover 0) and the greedy limitation counter-example demonstrating exact subset vs. nearest-first.*

---

## 5. Seeded Demo Logins

All accounts are created by `python seed.py --reset`:

| Role | Email | Password | Location / Organization |
|---|---|---|---|
| **System Admin** | `admin@buildbridge.in` | `AdminPass123!` | BuildBridge National Operations, New Delhi |
| **Contractor 1 (Hyderabad)** | `ramesh@deccaninfra.in` | `BuilderPass123!` | Deccan Infrastructure (Sites R & B - Hyderabad) |
| **Contractor 2 (Hyderabad)** | `rajesh@hyderabadkilns.in` | `BuilderPass123!` | Hyderabad Brick Kilns (Sites A & C - Hyderabad) |
| **Contractor 3 (Bengaluru)** | `anand@mysorebuild.in` | `BuilderPass123!` | Mysore Constructions, Bengaluru Tech Hub |
| **Contractor 4 (Chennai)** | `priya@cholaepc.in` | `BuilderPass123!` | Chola EPC Projects, Chennai Harbour Yard |
| **Contractor 5 (Kolkata)** | `amit@bengalconstruct.in` | `BuilderPass123!` | Bengal Construction Syndicate, Kolkata New Town |
| **Contractor 6 (Mumbai)** | `sunita@konkaninfra.in` | `BuilderPass123!` | Konkan Infrastructure, Mumbai BKC Depot |

---

## 6. Academic Judge Mode (Hidden Evaluation Console)

Per project requirements, academic evaluators have access to a dedicated evaluation console with full DSA and DBMS inspection:

1. Navigate to the **About Page** (`/about`).
2. At the end of the student mini project sentence, locate the tiny discreet low-contrast dot (`.`).
3. Click the dot to open the Judge Security Modal.
4. Enter the **Judge PIN**: **`bridge2026`**
5. Upon authentication, you will be redirected to **`/judge`**:
   - **DSA Lab Visualizer**: Stepper through Filter $\to$ Merge Sort $\to$ Greedy Builds $\to$ Min-Heap $\to$ Binary Search $\to$ Bounded Exact Check with real data state snapshots.
   - **Live Trace**: Pick any open database requirement and inspect the algorithmic steps in real-time.
   - **Algorithm Reference**: Read-only source code inspection of `dsa/heap.py` and `dsa/sorting.py`.
   - **Database Inspector**: Live row counts, ER diagram SVG, and the last 20 `ChangeLog` trigger audits.
6. To exit, click **Exit Judge Mode**. All `/judge` routes immediately return **404 Not Found** to unauthenticated users.

---

## 7. Documentation Index

- [`docs/ASSUMPTIONS.md`](docs/ASSUMPTIONS.md): Architectural decisions and technical assumptions
- [`docs/REFERENCE_NOTES.md`](docs/REFERENCE_NOTES.md): Surplus marketplace baseline feature analysis
- [`docs/DEPLOY_PYTHONANYWHERE.md`](docs/DEPLOY_PYTHONANYWHERE.md): Step-by-step production deployment on PythonAnywhere free tier
- [`docs/DBEAVER_DEMO.md`](docs/DBEAVER_DEMO.md): DBeaver macOS connection guide, ER diagram inspection, and demo SQL queries
