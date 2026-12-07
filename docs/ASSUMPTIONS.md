# BuildBridge Engineering Assumptions & Technical Decisions

This document records architectural, algorithmic, and design decisions across Rounds 1–4.

---

## 1. Nationwide India Scope & Generic Demo Data
- **Geographic Coverage**: All regional/Karnataka-only mentions were removed; the Leaflet map centers on India (`[22.5, 79.0]`, zoom 5).
- **Seed Scope (Round 4)**: Reduced to 10 realistic Indian contractor accounts across nationwide hubs and 19 verified surplus listings covering only materials with strictly audited photos (`Bricks`, `Cement`, `TMT Steel`, `Tiles`, `Granite Slabs`, `Sand`, `Aggregates`, `Timber`, `Plywood`, `PVC Pipes`, `UPVC Pipes`, `HDPE Pipes`, `Electrical Cable`, and `Paint`).
- **Generic Descriptions**: Real commercial brand names were removed from seeded listings and copy in favor of neutral technical specifications (e.g., `OPC 53 Grade Portland Cement`, `TMT Fe 550D Ribbed Steel Bars`).
- **Benchmark Cluster**: The 1,000-bricks evaluation cluster (`Site R` + `Sites A, B, C, D` in Hyderabad) always produces `Best plan: Site D (400) + Site A (600) = 1000, leftover 0`.

---

## 2. Verified Surplus Material Photography
- **Clean Material-Only Rule**: All prior images showing people, hands, workers, stores, factory machines, quarries, landscapes, B&W historical scans, phone screenshots, or brand marks were purged and replaced with 15 clean, close-up WebP images (`<= 1200px`, `< 150KB`), logged with pass/fail verdicts in [`docs/IMAGE_AUDIT.md`](IMAGE_AUDIT.md) and checked against exact/perceptual duplicates via [`scripts/fetch_photos.py`](../scripts/fetch_photos.py).
- **One Photo Per Specific Material**: Photos are never shared across different materials; unverified categories (e.g. Doors & Windows, Switches, Admixtures) were removed from seeded demo data. Unphotographed user listings render clean neutral-grey outline SVGs (`icons.py`).

---

## 3. Cement Units (Bags Only) & Paint Units
- **Bags Only for Cement**: Cement listings and requests enforce `unit = 'bags'` both in the browser UI (automatically locking non-bag units when cement is selected) and server-side in `listings.py` and `requests_bp.py`.
- **No Drums/Barrels**: Replaced `drums` across forms, seed data, and paint listings (`buckets` / `litres` / `bags` / `pieces` / `kg` / `tonnes` / `cubic metres` / `square feet` / `metres` / `bundles`). Electrical cable listings refer cleanly to a `coil` / `reel`.

---

## 4. Simple 6-Concept DSA Pipeline & Evaluator Obscurity
- **6 Concepts Only**: `dsa/matching.py`, `demo_matching.py`, `judge.py`, and `templates/judge/console.html` implement strictly six curriculum concepts (`Filtering`, `Distance formula (Haversine)`, `Merge sort`, `Greedy method`, `Min-heap (priority queue)`, and `Binary search`).
- **No Brute-Force Recursion**: Removed `_subset_search`, `O(2^n)`, and brute-force verification stages per Round 4. When no single listing covers the needed quantity, binary search reports `"No single supplier has enough"`.
- **Judge Access**: Hidden behind a discreet `.` button on `/about` and PIN `bridge2026`. All `/judge` endpoints return HTTP 404 to normal users and guests; `tests/test_no_dsa_leak.py` verifies zero algorithmic jargon leaks on public routes.

---

## 5. Theme System, App Icon & Cold-Start Animation
- **Theme Switch**: Provided solely in the top header dropdown (`☀️ Light`, `🌙 Dark`, `💻 System`) and Profile Settings (`bb-theme` in `localStorage`, instant `<head>` boot script to avoid flash). Auth pages show no theme switcher, and Leaflet maps automatically follow the active Light/Dark theme.
- **Icon & Launch Splash**: Unified `generate_icons.py` produces the navy/off-white/terracotta architectural arch bridge icon incorporating crisp `buildBridge` lettering (`static/icons/icon.svg`, `icon-192.png`, `icon-512.png`, `icon-maskable-512.png`, `apple-touch-icon.png`, `favicon-32.png`, `favicon.ico`, and iOS startup splash screens). Cold start plays an extended ~2.85s multi-stage animated blueprint/arch sequence once per browser session (with click-to-skip and `prefers-reduced-motion` support).
