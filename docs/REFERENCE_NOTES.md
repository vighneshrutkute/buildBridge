# Reference Notes: Surplus Material Marketplace Architecture

## Reference Analysis (maalgodam.com / maalgodaam.com)

As specified in the project brief (Section 3.4), `maalgodam.com` / `maalgodaam.com` was queried. Due to remote browser/network availability in the sandbox environment, we have adopted the comprehensive baseline feature set specified in Section 3.4 for India-focused surplus building materials marketplaces.

### Information Architecture & Key Flows

1. **Public/Guest Experience**:
   - **Home Page**: Hero banner with instant category search, quick material chips (Bricks, Cement, Steel, Sand, Tiles, Timber, Pipes), featured and latest surplus listings, interactive "How BuildBridge Works" (3 steps: List Surplus -> Match & Connect -> Reuse & Save), Live Environmental Impact Counter (materials reused, CO2 emissions averted, landfill waste avoided), call-to-action sections.
   - **Browse / Search**: Category navigation, real-time multi-facet filtering (Category, Material name, Condition stamp [New, Good, Fair, Salvaged], Price range in INR, Available Quantity, City/Distance radius), multiple sort orders (Distance ascending, Price low-to-high, Price high-to-low, Quantity descending, Date newest).
   - **Listing Detail**: High-res image carousel/fallback inline SVG, quantity with metric units, unit price, rubber-stamp condition badge, site location with mini Leaflet map, seller organization/reputation, pickup/delivery notes, safety guidelines.
   - **Access Control for Guests**: Guests can view all listings, map markers, and specifications, but seller contact phone, email, direct messaging, and exchange request submission require an authenticated account ("Log in to contact seller").

2. **Registered User Capabilities**:
   - **Seller Flows**: Multi-step post-a-listing wizard with photo uploads (JPEG/PNG/WebP with auto-resizing to max 1280px via Pillow), specification inputs (quantity, unit, condition, price, allow partial purchase, minimum order quantity, site selection), listing management (edit, pause/activate, delete).
   - **Buyer Flows**: Post requirement (material, required quantity, preferred condition, max acceptable distance, need-by date), view algorithmically generated "Smart Suggestions" comparing supplier combinations, send single-click atomic exchange requests, initiate inquiries on listings, track exchange statuses (`Pending` -> `Accepted` -> `Completed` / `Rejected` / `Cancelled`).
   - **Communication**: Threaded listing inquiries between buyer and seller, real-time in-app notifications with badge counts.

3. **Differentiation & Visual Brand ("Blueprint & Brick")**:
   - Distinct from commercial commodity portals: tactile architectural drawing styling, warm paper canvas (`#F6F1E9`), crisp technical blueprint grid hero, brick orange (`#E4572E`) and structural steel blue (`#3A6EA5`), rubber-stamp condition badges, and zero generic dashboard feel.
   - Algorithmic powerhouse under the hood: Smart multi-supplier matching engine that solves the combination problem with minimal leftover and shortest distance, without exposing academic DSA jargon to regular users.
