# BuildBridge – Construction Surplus Material Exchange and Reuse Platform

> **A lightweight, mobile-first web app (installable PWA) for construction sites, contractors, and material yards across India to exchange surplus building inventory through intelligent smart matching.**

---

## 1. Project Overview

**BuildBridge** is a construction surplus material exchange and reuse platform developed by 5th-semester engineering students (Data Structures & Algorithms + Database Management Systems + Computer Networks + Software Engineering). It connects construction sites and yards across India to catalog surplus materials (red clay bricks, cement bags, TMT steel bars, sand, crushed aggregates, ceramic tiles, granite slabs, sawn timber planks, plywood, PVC/uPVC/HDPE pipes, electrical cable coils, and paints) and match buyers to nearby suppliers with the least leftover and shortest transit distance.

---

## 2. Core Architecture Highlights

- **No AI/ML**: Built strictly on deterministic Data Structures, Algorithms, and Relational Database principles.
- **Simple 6-Concept DSA Pipeline** (zero `sorted()`, `list.sort()`, or `heapq` in matching):
  1. **Filtering** (`dsa/filtering.py`) – Drop listings with the wrong material or condition, or sold out.
  2. **Distance formula** (`dsa/geo.py`) – Calculate kilometres between two latitude/longitude points using Haversine.
  3. **Merge sort** (`dsa/sorting.py`) – Order listings by distance (nearest first) and by quantity.
  4. **Greedy method** (`dsa/matching.py`) – Walk down sorted lists (nearest-first, largest-first, smallest-first) until needed quantity is met.
  5. **Min-heap / priority queue** (`dsa/heap.py`) – Rank plans by least leftover first, then shortest cumulative distance.
  6. **Binary search** (`dsa/searching.py`) – Find the smallest single listing that covers the requirement on its own.
- **Database (DBMS)**:
  - SQLite 3 with WAL mode (`PRAGMA journal_mode = WAL;`) and enforced Foreign Keys (`PRAGMA foreign_keys = ON;`)
  - Normalized relational tables: `Users`, `Sites`, `Categories`, `Materials`, `ListingImages`, `Requests`, `Transactions`, `Inquiries`, `Favorites`, `Notifications`, `PasswordResets`, and `ChangeLog` triggers.
- **Web, Privacy & PWA**:
  - Flask application factory with session-bound CSRF protection, `pbkdf2:sha256` password hashing, rate limiting, guest inquiry anti-spam checks, and account deletion/anonymization + data export.
  - EXIF/GPS stripping and Pillow magic-byte validation on uploaded WebP photos.
  - Light / Dark / System theme selector in top header and Profile Settings (maps follow active site theme).
  - Installable PWA (`manifest.webmanifest`, `sw.js`, `/offline`, custom `buildBridge` arch icon, and cold-start animated splash screen).

---

## 3. Quickstart & Local Installation

```bash
pip install -r requirements.txt
python seed.py --reset
python app.py
```

Open **`http://127.0.0.1:5001`** in your browser.

---

## 4. Running Tests & Matching Demo

```bash
# Run all 41 unit, DSA, obscurity, theme, privacy, and integration tests
python -m unittest discover -s tests -v

# Run 1,000-bricks matching CLI walkthrough
python demo_matching.py

# Check material photography folder for duplicate/near-identical images
python scripts/fetch_photos.py
```

---

## 5. Seeded Demo Logins

| Role | Email | Password | City |
|---|---|---|---|
| **Admin** | `admin@buildbridge.in` | `AdminPass123!` | New Delhi |
| **Contractor 1 (Benchmark Requester / Site B & D)** | `ramesh@deccaninfra.in` | `BuilderPass123!` | Hyderabad |
| **Contractor 2 (Benchmark Sites A & C)** | `kavita@hyderabadbrickworks.in` | `BuilderPass123!` | Hyderabad |
| **Contractor 3 (Delhi NCR)** | `arvind@vermaconstructions.in` | `BuilderPass123!` | Delhi NCR |

---

## 6. Academic Judge Evaluation Mode

All `/judge` routes return **404 Not Found** to public users and normal accounts unless unlocked by an evaluator:

1. Navigate to the **About Page** (`/about`).
2. Click the discreet dot (`.`) at the end of `"BuildBridge is a mini project developed by 5th semester engineering students."`.
3. Enter **Judge PIN:** **`bridge2026`**
4. Inside `/judge`:
   - Inspect the **6-Stage DSA Visualizer** (1,000-bricks preset or custom material/quantity/condition form).
   - Trace any open database requirement in real time under **Live Requirement Trace**.
   - Review the **6-Concept Table** and read-only Python source for `dsa/heap.py` and `dsa/sorting.py`.
   - Inspect live SQLite row counts and recent `ChangeLog` trigger entries.

---

## 7. Documentation Index

- [`docs/ASSUMPTIONS.md`](docs/ASSUMPTIONS.md): Engineering & Round 4 architectural decisions
- [`docs/IMAGE_AUDIT.md`](docs/IMAGE_AUDIT.md): Visual audit log for all verified material photographs
- [`docs/DEPLOY_PYTHONANYWHERE.md`](docs/DEPLOY_PYTHONANYWHERE.md): Step-by-step PythonAnywhere deployment guide
- [`docs/DBEAVER_DEMO.md`](docs/DBEAVER_DEMO.md): DBeaver SQLite inspection & query walkthrough
