# BuildBridge Engineering Assumptions & Technical Decisions

This document records architectural, algorithmic, and engineering decisions taken in accordance with the project brief (Section 0: "choose the most reasonable option, write the assumption in `docs/ASSUMPTIONS.md`, and keep going").

1. **Python Environment & Runtime**:
   - Python 3.9+ / 3.11+ compatibility maintained throughout. Standard Flask 3.x stack with `Pillow` for image resizing and `python-dotenv` for configuration.
   - `buildbridge.db` uses SQLite with WAL mode (`PRAGMA journal_mode = WAL;`) and Foreign Key enforcement (`PRAGMA foreign_keys = ON;`) on every connection.
   - Applications structured cleanly into Flask Application Factory pattern (`create_app()`) with dedicated blueprints:
     - `auth`: user registration, login, logout, password change, reset codes, rate limiting.
     - `listings`: public browse, search, filters, listing details, posting new listings, editing, pausing, deleting.
     - `requests`: posting buyer material requirements, managing requirements.
     - `exchanges`: atomic transactional exchange requests, incoming/outgoing approvals, completion and inventory deduction.
     - `api`: JSON REST endpoints for real-time polling (`/api/changes`), catalog data, inquiries, favorites, and smart matching.
     - `judge`: hidden evaluation area accessible solely via About page hidden trigger + `JUDGE_PIN`, containing DSA Lab, live trace, and database inspector.
     - `admin`: administrative console for site stats, listing moderation, and user management.
     - `pages`: home, about, how it works, impact dashboard, contact, FAQ, terms, privacy, offline fallback.

2. **Matching Engine (Smart Suggestions)**:
   - User-facing name: "Smart Suggestions" / "Best Combinations". No DSA jargon is shown to public or logged-in marketplace users.
   - Adheres strictly to the algorithmic constraint: **no use of `sorted()`, `list.sort()`, or `heapq`** anywhere in the matching pipeline. Custom stable `merge_sort`, `binary_search_best_fit`, and `MinHeap` classes in `dsa/` are used exclusively.
   - Greedy builds: evaluates 3 distinct orderings (nearest-first, largest-first, smallest-sufficient-first).
   - Candidate ranking: ranked via `MinHeap` using tuple key `(leftover, total_distance, number_of_suppliers)`.
   - Partial fulfillment: if a listing allows partial quantity, the greedy planner can take exactly what is required from the final supplier in the chain rather than over-purchasing.
   - Bounded exact check: for candidate sets with $n \le 12$, an exhaustive branch-and-bound subset search is executed to verify whether a zero-leftover combination exists that beats the greedy heuristics.

3. **Data Integrity & Atomic Transactions**:
   - Creating an exchange request from a Smart Suggestion allocates materials in a single database transaction (`BEGIN IMMEDIATE` -> insert `Transactions` records -> create audit rows in `ChangeLog` -> generate `Notifications`).
   - Accepting an exchange locks the quantity; completing it atomically decrements the available quantity in `Materials`. If quantity reaches 0, status is transitioned to `Sold Out`.
   - SQLite triggers maintain an append-only `ChangeLog` for `Materials`, `Requests`, and `Transactions`, powering the lightweight real-time polling mechanism (`GET /api/changes?since=<id>`).

4. **Security & Authentication**:
   - Passwords hashed using `werkzeug.security.generate_password_hash` (`pbkdf2:sha256`).
   - Rate limiting: in-memory tracking of failed login attempts (max 5 failures per 10 minutes per IP/account) and judge PIN attempts (max 5 per 10 minutes).
   - Session cookies configured with `HttpOnly=True`, `SameSite='Lax'`, and random secret key generated if `SECRET_KEY` / `AGY_SECRET_KEY` is not provided in environment.
   - CSRF protection: custom session-bound double-submit CSRF token on all state-changing HTML form submissions and JSON API endpoints.
   - Parameterized SQL used exclusively for all queries.

5. **Judge Mode & Hidden Entry Point**:
   - Hidden discreet trigger located in the copyright/footer line of the About page (`/about`).
   - Requires PIN validated via `hmac.compare_digest` against `os.getenv('JUDGE_PIN', 'bridge2026')`.
   - All `/judge` and `/api/judge` endpoints return a standard 404 Not Found if `session.get('judge')` is not set.
