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
   - `Transactions.material_id` -> `Materials.id` (ON DELETE CASCADE)
   - `Transactions.request_id` -> `Requests.id` (ON DELETE SET NULL)

---

## 3. Three Demonstration Queries

Open a new SQL script editor in DBeaver (`Command + ]` or right-click connection -> **SQL Editor**):

### Query 1: Multi-Table JOIN (Active Surplus with Yard Coordinates & Seller Details)
Demonstrates 3NF relational normalization by combining materials, categories, yard locations, and contractor contacts:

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
    u.phone AS seller_contact
FROM Materials m
JOIN Sites s ON m.site_id = s.id
JOIN Users u ON s.user_id = u.id
JOIN Categories c ON m.category_id = c.id
WHERE m.status = 'Active'
ORDER BY m.id ASC;
```

---

### Query 2: Analytical Aggregate (Reused Material Totals & Avoided Emissions by Category)
Demonstrates aggregation and environmental impact computation across completed site transactions:

```sql
SELECT
    c.name AS category,
    COUNT(t.id) AS completed_exchanges,
    SUM(t.allocated_quantity) AS total_units_reused,
    ROUND(SUM(t.total_price), 2) AS total_economic_value_inr,
    ROUND(SUM(t.allocated_quantity) * 2.40, 2) AS co2e_avoided_kg
FROM Transactions t
JOIN Materials m ON t.material_id = m.id
JOIN Categories c ON m.category_id = c.id
WHERE t.status = 'Completed'
GROUP BY c.id, c.name
ORDER BY total_units_reused DESC;
```

---

### Query 3: Audit & Transaction Consistency Check
Inspects the automated trigger entries recorded in `ChangeLog` for material updates and inventory decrements:

```sql
SELECT
    cl.Change_ID,
    cl.Table_Name,
    cl.Record_ID,
    cl.Action,
    cl.Changed_At,
    CASE
        WHEN cl.Table_Name = 'Materials' THEN (SELECT title FROM Materials WHERE id = cl.Record_ID)
        WHEN cl.Table_Name = 'Transactions' THEN (SELECT status FROM Transactions WHERE id = cl.Record_ID)
        ELSE NULL
    END AS details
FROM ChangeLog cl
ORDER BY cl.Change_ID DESC
LIMIT 20;
```

---

## 4. Running the Same in Terminal `sqlite3`

You can also run these checks directly in the macOS terminal:

```bash
# Open interactive terminal session
sqlite3 buildbridge.db

# Enable pretty column headers
.headers on
.mode column

# Verify schema
.schema

# Run transaction check
SELECT id, material_id, allocated_quantity, status, total_price FROM Transactions;

# Exit
.quit
```
