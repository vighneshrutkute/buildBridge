# BuildBridge Engineering Assumptions & Technical Decisions

This document records architectural, algorithmic, and engineering decisions taken in accordance with the project brief (Section 0: "choose the most reasonable option, write the assumption in `docs/ASSUMPTIONS.md`, and keep going").

---

## 1. Nationwide India Scope & Neutral Branding
- **Geographic Coverage**: BuildBridge is designed for all of India. All former references to regional pockets (Karnataka, Belagavi, Hubballi, Western India) have been removed from templates, copy, seed data, and placeholders.
- **National Seed Grid**: Seed dataset encompasses 31 sites across 20+ major metropolitan areas and tier-1/tier-2 construction centers nationwide (Delhi NCR, Mumbai, Bengaluru, Chennai, Kolkata, Hyderabad, Ahmedabad, Jaipur, Lucknow, Patna, Bhopal, Indore, Nagpur, Bhubaneswar, Guwahati, Chandigarh, Dehradun, Kochi, Visakhapatnam, Coimbatore, Surat, Ranchi, Raipur, Shimla) with verified geographic coordinates and realistic INR prices.
- **Hyderabad Benchmark Cluster**: The deterministic 1,000-bricks evaluation scenario (requester Site R + Sites A, B, C, D) is placed neutrally in Hyderabad (HITEC City and surrounding industrial corridors) to preserve real road-transit geodesic distances (Site D: 400 @ 2 km, Site A: 600 @ 3 km $\implies$ exact 0 leftover, 4.76 km cumulative transit).
- **Generic Personas**: Seed contractors and companies use realistic, professional Indian builder profiles (`Ramesh Sharma`, `Priya Sundaram`, `Amit Banerjee`, `Sunita Deshmukh`, etc.) without any student names.

---

## 2. Public UI & Absolute DSA Obscurity
- **Terminology**: Public-facing views refer strictly to "Smart Suggestions", "Best Combinations", and "Nearby Suppliers". All DSA keywords (`algorithm`, `heap`, `binary search`, `merge sort`, `O(n log n)`, `brute force`, `dsa-lab`) are strictly hidden from public pages, CSS classes, client-side JS, and public API payloads.
- **Evaluation Route Concealment**: `/judge` and all `/judge/*` endpoints return HTTP 404 to guests and logged-in contractors unless unlocked via the session-bound Judge PIN.
- **Discreet Judge Gateway**: The judge modal trigger is implemented as a single, low-contrast dot (`.`) terminating the project description sentence on the `/about` page. Evaluators enter the PIN `bridge2026` to unlock the evaluation console.
- **Automated Verification**: `tests/test_no_dsa_leak.py` programmatically crawls every public HTML route and client asset as both guest and logged-in user to guarantee no DSA leaks exist.

---

## 3. Authentic Material Photography & Creative Commons Compliance
- **Real Photography**: All 10 material categories (Bricks, Cement, Steel, Tiles, Aggregates, Timber, Plumbing, Electrical, Paints, Fixtures) use real high-resolution photographs sourced from Creative Commons / Wikimedia Commons.
- **Performance Optimization**: Images are normalized, resized to a maximum 1200px edge, converted to modern WebP format (typically $\le 150$ KB), and saved under `static/img/materials/<category>/`.
- **Primary Image Flagging**: Database table `ListingImages` tracks `is_primary = 1` for the main thumbnail and supports multiple supplementary photos.
- **Public Attribution**: A dedicated `/credits` page and template render detailed attribution entries (material category, photo title, author, source repository, and Creative Commons license link).
- **Security & Privacy in Uploads**: Upload handlers verify file magic bytes via Pillow, enforce 5MB limits, and strip all EXIF/GPS metadata (`ImageOps.exif_transpose`) to prevent location leakage from private yard photos.

---

## 4. Account Lifecycle & Guest Inquiries
- **Account Deletion Flow**: In compliance with modern privacy standards, users can permanently delete their account under Yard Settings (`/auth/profile`). The action requires entering their current password and typing "DELETE".
- **Relational Integrity Preservation**: If a deleting user has completed past transactions, their user record is scrubbed and anonymized (`name = 'Deleted user'`, unrouteable email `deleted_<id>@deleted.invalid`, password hash scrambled) while their active listings are marked `Removed` and any pending exchange requests are automatically cancelled. If they have no historical transactions, foreign-key cascades remove their data cleanly.
- **Data Portability**: Users can download a full JSON archive of their yard profile, active listings, requests, inquiries, and exchange history ("Download My Data").
- **Guest Inquiry Flow**: Unregistered buyers can submit inquiries directly on listing pages without creating an account. The flow includes:
  - Invisible honeypot field (`fax_number`) silently dropping automated spam bots.
  - Client timestamp verification rejecting rapid automated form submissions ($< 1.2$ seconds).
  - Rate limiting (3 submissions per IP per hour, 1 inquiry per phone per listing per hour).
  - Strict 10-digit Indian mobile validation (`^[6-9]\d{9}$`).
  - Dedicated seller inquiry management dashboard at `/exchanges/inquiries`.

---

## 5. Instant Theme System (Light, Dark, System)
- **Token Architecture**: Two-tier CSS custom properties in `static/css/style.css` mapped to `:root`, `:root[data-theme="light"]`, `:root[data-theme="dark"]`, and `@media (prefers-color-scheme: dark)`.
- **Zero-Flash Boot Script**: An inline script placed synchronously at the very top of `<head>` inspects `localStorage.getItem('bb-theme')` and `window.matchMedia` before DOM rendering, immediately applying the correct `data-theme` attribute and `<meta name="theme-color">` to prevent any white flashes.
- **User Controls**: Exposed via a desktop header dropdown (Light ☀️, Dark 🌙, System 💻) and radio selectors in Profile Settings.
- **Dark Mode Map & Asset Dimming**: Leaflet map tiles apply a dark filter inversion (`invert(100%) hue-rotate(180deg) brightness(95%) contrast(90%)`), and photos apply an 85% brightness filter to eliminate eye strain.

---

## 6. Mobile Usability & PWA Cold-Start Animation
- **Viewport Safe Areas**: Configured with `<meta name="viewport" content="... viewport-fit=cover">` and CSS `env(safe-area-inset-bottom)` to accommodate iPhone notches and Android home gesture bars.
- **Touch Ergonomics**: All interactive elements (buttons, bottom nav tabs, favorites, theme toggles) meet minimum $44 \times 44$ px touch targets.
- **iOS Zoom Prevention**: Form controls (`input`, `select`, `textarea`) enforce a minimum `16px` font size to prevent automatic iOS Safari viewport zooming.
- **Arch Bridge Brand Icon**: Minimalist vector icon featuring a 5-voussoir arch in clean off-white (`#F6F1E9`) with an elevated central keystone in warm brick orange (`#E4572E`) on deep navy (`#14213D`). Exported to `icon-192.png`, `icon-512.png`, `icon-maskable-512.png` (80% safe zone), `apple-touch-icon.png` (180px), and favicon assets.
- **Cold-Start Launch Animation**: On first session visit (`sessionStorage.getItem('bb_splash_seen')`), a 4-phase SVG animation renders:
  1. Voussoirs slide into place ($0.0 - 0.5$s).
  2. Keystone drops with an elastic bounce to lock the arch ($0.5 - 0.8$s).
  3. Wordmark and tagline fade up ($0.8 - 1.1$s).
  4. Splash container fades and scales out ($1.1 - 1.5$s).
  - Fallback safety timer automatically removes splash after 1.8s.
  - Respects `prefers-reduced-motion` with a static 0.4s fade.
