# DBeaver Database Demonstration Guide

This guide explains how to connect to `buildbridge.db` using **DBeaver Community Edition** on macOS, view the interactive Entity-Relationship (ER) diagram, and execute live demonstration queries.

---

## 1. Connecting to `buildbridge.db` in DBeaver

1. Launch **DBeaver** on your Mac.
2. Click **Database** -> **New Database Connection** (or press `Shift + Command + N`).
3. Select **SQLite** from the connection wizard and click **Next**.
4. In the **Database** field, browse to or paste the absolute path to your local database file:
   `/Users/vighneshashokrutkute/Desktop/buildbridge/buildbridge.db`
5. Click **Driver Properties** tab and verify:
   - `foreign_keys` = `true` (enforces relational integrity)
6. Click **Test Connection ...** -> You should see `Connected: SQLite 3.x.x`.
7. Click **Finish**.

---

## 2. Viewing the Schema & Entity-Relationship (ER) Diagram

1. In the **Database Navigator** left sidebar, expand your `buildbridge.db` connection.
2. Expand **Tables**.
3. Double-click the root **Tables** folder:
   - In the main editor pane, select the **ER Diagram** tab.
   - DBeaver will automatically render the full relational schema showing foreign key relationships between `Users`, `Sites`, `Materials`, `ListingImages`, `Requests`, `Transactions`, `Inquiries`, `Favorites`, and `Notifications`.
4. Inspect the foreign key links:
   - `Sites.user_id` -> `Users.id` (ON DELETE CASCADE)
   - `Materials.site_id` -> `Sites.id` (ON DELETE CASCADE)
   - `ListingImages.material_id` -> `Materials.id` (ON DELETE CASCADE)
   - `Transactions.material_id` -> `Materials.id` (ON DELETE CASCADE)
   - `Transactions.request_id` -> `Requests.id` (ON DELETE SET NULL)
   - `Inquiries.material_id` -> `Materials.id` (ON DELETE CASCADE)
   - `Inquiries.user_id` -> `Users.id` (ON DELETE SET NULL for guest inquiries)

---

## 3. Four Demonstration Queries

Open a new SQL script editor in DBeaver (`Command + ]` or right-click connection -> **SQL Editor**):

### Query 1: Multi-Table JOIN (Active Surplus with Yard Coordinates & Seller Details)
Demonstrates 3NF relational normalization by combining materials, categories, yard locations, and contractor contacts across India:

```sql
SELECT
    m.id AS material_id,
    m.title AS listing_title,
    c.name AS category_name,
    m.quantity,
    m.unit,
    m.price_per_unit,
    m.condition,
    s.name AS yard_name,
    s.city AS yard_city,
    s.latitude,
    s.longitude,
    u.name AS seller_name,
    CASE WHEN m.show_phone_publicly = 1 THEN u.phone ELSE 'Contact via Platform' END AS seller_contact
FROM Materials m
JOIN Sites s ON m.site_id = s.id
JOIN Users u ON s.user_id = u.id
JOIN Categories c ON m.category_id = c.id
WHERE m.status = 'Active' AND u.deleted_at IS NULL
ORDER BY m.id ASC;
```

---

### Query 2: Analytical Aggregate (Reused Material Totals & Avoided Emissions by Category)
Demonstrates aggregation and environmental impact computation across completed site transactions:

```sql
SELECT
    c.name AS category_name,
    COUNT(t.id) AS completed_exchanges,
    SUM(t.allocated_quantity) AS total_units_reused,
    ROUND(SUM(t.allocated_quantity) * 2.4, 2) AS estimated_avoided_co2_kg,
    ROUND(SUM(t.allocated_quantity * m.price_per_unit), 2) AS total_value_exchanged_inr
FROM Transactions t
JOIN Materials m ON t.material_id = m.id
JOIN Categories c ON m.category_id = c.id
WHERE t.status = 'Completed'
GROUP BY c.id, c.name
ORDER BY total_units_reused DESC;
```

---

### Query 3: Audit Trail & Trigger Log Verification
Demonstrates DBMS triggers (`trg_materials_audit`, `trg_transactions_audit`) capturing automatic mutation records in `ChangeLog`:

```sql
SELECT
    id AS audit_id,
    table_name,
    action,
    record_id,
    timestamp,
    payload
FROM ChangeLog
ORDER BY id DESC
LIMIT 15;
```

---

### Query 4: Guest Inquiries and Account Anonymization Inspection
Demonstrates Phase 4 guest inquiry logging and user deletion integrity:

```sql
SELECT
    i.id AS inquiry_id,
    m.title AS material_title,
    i.guest_name,
    i.guest_phone,
    i.quantity_needed,
    i.status,
    i.created_at
FROM Inquiries i
JOIN Materials m ON i.material_id = m.id
WHERE i.user_id IS NULL
ORDER BY i.id DESC;
```
