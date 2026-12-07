# BuildBridge Material Image Audit Log

Every image considered for `static/img/materials/` was visually inspected using our image viewer against strict marketplace quality rules:
- **Allowed:** Close-up or neat stack/pile of the exact surplus construction material on a clean/neutral background.
- **Disallowed:** People/faces/hands, workers, shops/showrooms/stores, warehouses/factories, heavy machines/quarries, buildings/landscapes, vehicles, brand logos/trademarks, text overlays, drawings, old B&W scans, screenshots, or AI-generated images.

---

## Retained Production Photos (All Verified PASS)

| Category | File Path | Source / ID | License | Audit Verdict & Notes |
|---|---|---|---|---|
| `bricks-blocks` | `static/img/materials/bricks-blocks/red_clay_bricks.webp` | Wikimedia (`File:Mixed_bricks_-_2020-03-31_-_Andy_Mabbett.jpg`) | CC BY-SA 4.0 | **PASS** – Close-up neat stack of perforated red clay bricks, unbranded, no people or buildings. |
| `cement-concrete` | `static/img/materials/cement-concrete/cement_bags_pallet.webp` | Pexels (`29817952`) | Pexels License | **PASS** – Neat stack of unbranded orange/kraft cement sacks on wooden pallet. No logos, no workers. |
| `steel-metals` | `static/img/materials/steel-metals/steel_rebar_close.webp` | Pexels (`46167`) | Pexels License | **PASS** – Close-up parallel stack of ribbed TMT reinforcing steel bars. Pure material texture. |
| `steel-metals` | `static/img/materials/steel-metals/tmt_rebar_bundle.webp` | Wikimedia (`File:A_bunch_of_rebar.jpg`) | CC BY-SA 4.0 | **PASS** – Tied bundle of ribbed TMT steel bars on clean gravel. Zero workers or faces. |
| `tiles-flooring` | `static/img/materials/tiles-flooring/ceramic_tiles_stack.webp` | Wikimedia (`File:Stacking_kiln_for_bulk_firing_of_one_pattern.jpg`) | CC BY-SA 3.0 | **PASS** – Stacked square glazed ceramic floor tiles. Zero shop interiors or people. |
| `tiles-flooring` | `static/img/materials/tiles-flooring/granite_slab.webp` | Wikimedia (`File:Granite_slab_in_a_warehouse_in_New_Jersey.jpg`) | CC0 | **PASS** – Close-up polished natural speckled granite slab surface. Clean, unbranded. |
| `sand-aggregates` | `static/img/materials/sand-aggregates/sand_pile.webp` | Wikimedia (`File:Pile_of_fine_sand_at_Brastad_Arena_2.jpg`) | CC BY-SA 4.0 | **PASS** – Clean fine construction sand pile close-up. Zero landscape, zero mining equipment. |
| `sand-aggregates` | `static/img/materials/sand-aggregates/crushed_stone_aggregate.webp` | Pexels (`10921738`) | Pexels License | **PASS** – Close-up of clean grey crushed stone aggregate (20mm metal). Zero hands/quarries. |
| `wood-timber` | `static/img/materials/wood-timber/timber_planks_stack.webp` | Wikimedia (`File:Stack_of_wooden_planks_-_close-up_01.jpg`) | CC BY-SA 4.0 | **PASS** – Neat close-up stack of sawn timber planks. |
| `wood-timber` | `static/img/materials/wood-timber/plywood_sheet.webp` | Wikimedia (`File:Plywood.jpg`) | CC BY-SA 3.0 | **PASS** – Close-up showing laminated hardwood plywood plies on neutral background. |
| `pipes-plumbing` | `static/img/materials/pipes-plumbing/orange_pvc_pipes.webp` | Wikimedia (`File:Orange_plastic_pipes.jpg`) | CC0 | **PASS** – Clean close-up of strapped orange rigid PVC drainage pipes. |
| `pipes-plumbing` | `static/img/materials/pipes-plumbing/grey_upvc_pipes.webp` | Wikimedia (`File:PVC_pressure.jpg`) | CC BY 3.0 | **PASS** – Clean close-up of stacked grey socketed uPVC plumbing pipes. |
| `pipes-plumbing` | `static/img/materials/pipes-plumbing/black_hdpe_pipes.webp` | Wikimedia (`File:Large_dusty_black_plastic_pipes_side_view.jpg`) | CC BY-SA 4.0 | **PASS** – Clean close-up of stacked black HDPE utility pipes. |
| `electrical` | `static/img/materials/electrical/cable_coil.webp` | Wikimedia (`File:9756Bulacan_Baliuag_Town_Proper_20.jpg`) | CC0 | **PASS** – Close-up of black insulated power cable coiled on reel. Zero faces or people. |
| `paints-coatings` | `static/img/materials/paints-coatings/paint_cans_open.webp` | Wikimedia (`File:Open_Soy_Paint_Cans_(10481725136).jpg`) | CC BY 2.0 | **PASS** – Clean close-up of three unbranded paint buckets/tins. |

---

## Rejected & Deleted Photos (Round 4 Audit)

| Previous File / Candidate | Audit Verdict | Reason for Rejection & Removal |
|---|---|---|
| `bricks-blocks/aac_blocks.webp` | **FAIL (Deleted)** | Showed factory autoclave machines and a worker on right edge. |
| `bricks-blocks/red_bricks_stack.webp` | **FAIL (Deleted)** | Contained outdoor trees, sky, and landscape background; shared incorrectly across AAC/concrete/fly ash blocks. |
| `bricks-blocks/cand_06` ("LONDON BRICK") | **FAIL (Rejected)** | Stamped brand/city mark pressed on every brick face. |
| `cement-concrete/cement_bags.webp` | **FAIL (Deleted)** | Dark store interior with visible "BUA CEMENT" branding. |
| `cement-concrete/pexels_29519165.jpg` | **FAIL (Rejected)** | Visible "APO PORTLAND CEMENT" bag printing. |
| `cement-concrete/ready_mix_concrete.webp` | **FAIL (Deleted)** | Vintage B&W photo of construction workers. |
| `steel-metals/tmt_rebar_bundle.webp` (old) | **FAIL (Deleted)** | Contained a smiling worker wearing sunglasses and safety vest. |
| `steel-metals/structural_steel_angles.webp` | **FAIL (Deleted)** | Blank grey textured background scan (not steel angles). |
| `steel-metals/steel_binding_wire.webp` | **FAIL (Deleted)** | Aerial harbor pier photograph. |
| `tiles-flooring/vitrified_floor_tiles.webp` (old) | **FAIL (Deleted)** | Exterior tile shop building with parked cars and signage. |
| `tiles-flooring/granite_slabs.webp` (old) | **FAIL (Deleted)** | Mountain lake landscape photo. |
| `tiles-flooring/kota_stone.webp` | **FAIL (Deleted)** | Ruined carved stone slabs in grass. |
| `sand-aggregates/river_sand_pile.webp` (old) | **FAIL (Deleted)** | River landscape showing a cable-stayed bridge. |
| `sand-aggregates/crushed_stone_aggregate.webp` (old) | **FAIL (Deleted)** | Included human hand holding stones. |
| `sand-aggregates/foundation_gravel.webp` | **FAIL (Deleted)** | Wide quarry landscape photo. |
| `wood-timber/plywood_sheets.webp` (old) | **FAIL (Deleted)** | Contained a portrait of a person holding a microphone. |
| `wood-timber/wooden_rafters.webp` (old) | **FAIL (Deleted)** | Interior building/barn roof frame. |
| `pipes-plumbing/pvc_pipes.webp` (old) | **FAIL (Deleted)** | Military personnel / soldiers carrying pipes and trucks. |
| `pipes-plumbing/cpvc_pipes.webp` (old) | **FAIL (Deleted)** | Historical B&W photograph showing workers in a field. |
| `doors-windows/aluminum_windows.webp` | **FAIL (Deleted)** | Mobile phone gallery screenshot showing UI controls and a worker. |
| `doors-windows/flush_doors.webp` | **FAIL (Deleted)** | Old 1921 catalog black-and-white scan. Category removed for lack of verified close-up material photos. |
| `electrical/mccb_switchgear.webp` | **FAIL (Deleted)** | Contained brand logos ("ABB") and "100 YEARS ORIGINAL" placard. |
| `paints-coatings/paint_primer.webp` | **FAIL (Deleted)** | Heavy "Kilz Latex" trademark printed on can. |

---

## Deduplication Check
Executed `python3 scripts/fetch_photos.py`:
- Total images scanned: `15`
- Exact SHA-256 duplicates: `0`
- Near-identical perceptual hash (`dHash` Hamming distance $\le 4$) pairs: `0`
