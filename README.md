# BuildBridge – Construction Surplus Material Exchange and Reuse Platform

> **A lightweight, mobile-first web app (installable PWA) for construction sites, contractors, and material yards in India to exchange surplus building inventory through intelligent algorithmic matching.**

---

## 1. Project Overview

**BuildBridge** is an engineering-first construction surplus material exchange and reuse platform built as a 5th-semester CSE mini project (Data Structures & Algorithms + Database Management Systems + Computer Networks + Software Engineering). In India, construction projects generate over 150 million tonnes of building surplus annually—much of which ends up in landfills due to supply-demand fragmentation. BuildBridge connects nearby yards and contractors to catalog excess materials (bricks, cement bags, TMT steel, vitrified tiles, sand, timber, pipes, and fixtures) and find matching supplies. Its central algorithmic innovation is **Smart Suggestions**: given a buyer requirement (such as "1,000 bricks"), the platform formulates the optimal combination of nearby suppliers that fulfills the required quantity with minimal leftover and the shortest cumulative transit distance.

**Engineering Team (5th Sem CSE):**
- **Sritej Kadam** – Full-Stack Engineering & Geodesic Calculation
- **Tejas Ajit Huddar** – Database Architecture & Transactional Lifecycle
- **Vighnesh Ashok Rutkute** – DSA Matching Pipeline & Heuristic Optimization
- **Vrushabh Patil** – Mobile-First PWA & Component UI Engineering

---

## 2. Core Architecture & Curriculum Highlights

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
  - In-memory rate limiting against brute-force attempts (5 failed attempts per 10 minutes)
  - `HttpOnly` and `SameSite=Lax` cookie hardening
- **Client & PWA**:
  - Progressive Web Application (`manifest.webmanifest`, service worker offline caching at `/offline`, custom splash screen, standalone installation prompt)
  - "Blueprint & Brick" visual design system with CSS custom properties and light/dark theme adaptation
  - Pinned Leaflet 1.9.4 OpenStreetMap integration with real-time short-polling (`/api/changes?since=<id>`)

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

# Rebuild database with comprehensive Indian surplus seed data
python seed.py --reset

# Start local development server
python app.py
```

The application will be live at **`http://127.0.0.1:5002`**.

---

## 4. Running Tests & Demonstrations

### Run All Unit & Integration Tests
```bash
python -m unittest discover -s tests -v
```
*Executes all 24 test suites covering MinHeap, Binary Search, Merge Sort, Matching Heuristics, Guest/User/Admin workflows, and Hidden Judge verification.*

### Run CLI Matching Demonstration
```bash
python demo_matching.py
```
*Executes the benchmark 1,000-bricks scenario (Site D + Site A = 1,000 units, leftover 0) and the greedy limitation counter-example demonstrating exact subset vs. nearest-first.*

---

## 5. Seeded Demo Logins

All accounts are created by `python seed.py --reset`:

| Role | Email | Password | Site / Organization |
|---|---|---|---|
| **System Admin** | `admin@buildbridge.in` | `AdminPass123!` | BuildBridge Foundation, Belagavi |
| **Contractor 1** | `sritej@kadaminfra.in` | `BuilderPass123!` | Kadam Infrastructure, Belagavi (Site R & B) |
| **Contractor 2** | `tejas@huddarconstructions.in` | `BuilderPass123!` | Huddar & Sons, Hubballi Logistics Yard |
| **Contractor 3** | `vighnesh@rutkuteprojects.in` | `BuilderPass123!` | Rutkute Civil Engineering, Dharwad |
| **Contractor 4** | `vrushabh@patilbuild.in` | `BuilderPass123!` | Patil Builders, Bengaluru TechPark |
| **Supplier 5** | `rajesh@belagavibricks.in` | `BuilderPass123!` | Belagavi Kiln Suppliers (Sites A & C) |

---

## 6. Academic Judge Mode (Hidden Evaluation Console)

Per project requirements, academic evaluators have access to a dedicated evaluation console with full DSA and DBMS inspection:

1. Navigate to the **About Page** (`/about`).
2. Near the bottom footer line, locate the discreet symbol (`●` / `©`).
3. Click the symbol to open the security modal.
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
