/*
  BuildBridge – Database Schema (SQLite)
  All connections must enforce:
    PRAGMA foreign_keys = ON;
    PRAGMA journal_mode = WAL;
*/

PRAGMA foreign_keys = ON;
PRAGMA journal_mode = WAL;

-- 1. Schema Version Table
CREATE TABLE IF NOT EXISTS schema_version (
    version INTEGER PRIMARY KEY,
    applied_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- 2. Users Table
CREATE TABLE IF NOT EXISTS Users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE COLLATE NOCASE,
    phone TEXT,
    organisation TEXT,
    city TEXT NOT NULL,
    gst_number TEXT,
    password_hash TEXT NOT NULL,
    is_admin INTEGER NOT NULL DEFAULT 0 CHECK (is_admin IN (0, 1)),
    deleted_at DATETIME DEFAULT NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- 3. Categories Table
CREATE TABLE IF NOT EXISTS Categories (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    slug TEXT NOT NULL UNIQUE,
    icon TEXT NOT NULL,
    description TEXT
);

-- 4. Sites Table (each user can register multiple construction / warehouse sites)
CREATE TABLE IF NOT EXISTS Sites (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    name TEXT NOT NULL,
    address TEXT,
    pincode TEXT DEFAULT '',
    city TEXT NOT NULL,
    state TEXT NOT NULL DEFAULT '',
    latitude REAL NOT NULL,
    longitude REAL NOT NULL,
    contact TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES Users(id) ON DELETE CASCADE
);

-- 5. Materials / Surplus Listings
CREATE TABLE IF NOT EXISTS Materials (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    site_id INTEGER NOT NULL,
    category_id INTEGER NOT NULL,
    title TEXT NOT NULL,
    material_name TEXT NOT NULL,
    description TEXT,
    quantity INTEGER NOT NULL CHECK (quantity >= 0),
    unit TEXT NOT NULL DEFAULT 'units',
    price_per_unit REAL NOT NULL CHECK (price_per_unit >= 0),
    condition TEXT NOT NULL CHECK (condition IN ('NEW', 'GOOD', 'FAIR', 'SALVAGED')),
    allow_partial INTEGER NOT NULL DEFAULT 1 CHECK (allow_partial IN (0, 1)),
    min_order INTEGER NOT NULL DEFAULT 1 CHECK (min_order >= 1),
    show_phone_publicly INTEGER NOT NULL DEFAULT 0 CHECK (show_phone_publicly IN (0, 1)),
    status TEXT NOT NULL DEFAULT 'Active' CHECK (status IN ('Active', 'Paused', 'Sold Out', 'Deleted', 'Removed')),
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (site_id) REFERENCES Sites(id) ON DELETE CASCADE,
    FOREIGN KEY (category_id) REFERENCES Categories(id) ON DELETE RESTRICT
);

-- 6. Listing Images
CREATE TABLE IF NOT EXISTS ListingImages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    material_id INTEGER NOT NULL,
    path TEXT NOT NULL,
    is_primary INTEGER NOT NULL DEFAULT 0 CHECK (is_primary IN (0, 1)),
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (material_id) REFERENCES Materials(id) ON DELETE CASCADE
);

-- 7. Buyer Material Requests / Requirements
CREATE TABLE IF NOT EXISTS Requests (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    site_id INTEGER NOT NULL,
    category_id INTEGER,
    material_name TEXT NOT NULL,
    required_quantity INTEGER NOT NULL CHECK (required_quantity > 0),
    unit TEXT NOT NULL DEFAULT 'units',
    preferred_condition TEXT DEFAULT 'GOOD' CHECK (preferred_condition IN ('NEW', 'GOOD', 'FAIR', 'SALVAGED', 'ANY')),
    max_distance_km REAL DEFAULT 50.0 CHECK (max_distance_km >= 0),
    needed_by DATE,
    status TEXT NOT NULL DEFAULT 'Open' CHECK (status IN ('Open', 'Fulfilled', 'Cancelled')),
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (site_id) REFERENCES Sites(id) ON DELETE CASCADE,
    FOREIGN KEY (category_id) REFERENCES Categories(id) ON DELETE SET NULL
);

-- 8. Exchange Transactions
CREATE TABLE IF NOT EXISTS Transactions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    material_id INTEGER NOT NULL,
    request_id INTEGER,
    requester_user_id INTEGER NOT NULL,
    seller_user_id INTEGER NOT NULL,
    allocated_quantity INTEGER NOT NULL CHECK (allocated_quantity > 0),
    total_price REAL NOT NULL DEFAULT 0.0 CHECK (total_price >= 0),
    status TEXT NOT NULL DEFAULT 'Pending' CHECK (status IN ('Pending', 'Accepted', 'Completed', 'Rejected', 'Cancelled')),
    notes TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (material_id) REFERENCES Materials(id) ON DELETE CASCADE,
    FOREIGN KEY (request_id) REFERENCES Requests(id) ON DELETE SET NULL,
    FOREIGN KEY (requester_user_id) REFERENCES Users(id) ON DELETE CASCADE,
    FOREIGN KEY (seller_user_id) REFERENCES Users(id) ON DELETE CASCADE
);

-- 9. Inquiries (Direct Messaging on Listings & Guest Inquiries)
CREATE TABLE IF NOT EXISTS Inquiries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    material_id INTEGER NOT NULL,
    sender_user_id INTEGER,
    receiver_user_id INTEGER NOT NULL,
    message TEXT NOT NULL,
    guest_name TEXT,
    guest_phone TEXT,
    guest_email TEXT,
    quantity_needed INTEGER,
    status TEXT NOT NULL DEFAULT 'New' CHECK (status IN ('New', 'Called back', 'Closed')),
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (material_id) REFERENCES Materials(id) ON DELETE CASCADE,
    FOREIGN KEY (sender_user_id) REFERENCES Users(id) ON DELETE CASCADE,
    FOREIGN KEY (receiver_user_id) REFERENCES Users(id) ON DELETE CASCADE
);

-- 10. Saved / Favorite Listings
CREATE TABLE IF NOT EXISTS Favorites (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    material_id INTEGER NOT NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(user_id, material_id),
    FOREIGN KEY (user_id) REFERENCES Users(id) ON DELETE CASCADE,
    FOREIGN KEY (material_id) REFERENCES Materials(id) ON DELETE CASCADE
);

-- 11. In-App Notifications
CREATE TABLE IF NOT EXISTS Notifications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    title TEXT NOT NULL,
    message TEXT NOT NULL,
    link TEXT,
    is_read INTEGER NOT NULL DEFAULT 0 CHECK (is_read IN (0, 1)),
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES Users(id) ON DELETE CASCADE
);

-- 12. Password Reset Codes (Admin-generated / self-service code for zero-external email setup)
CREATE TABLE IF NOT EXISTS PasswordResets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    reset_code TEXT NOT NULL UNIQUE,
    expires_at DATETIME NOT NULL,
    used INTEGER NOT NULL DEFAULT 0 CHECK (used IN (0, 1)),
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES Users(id) ON DELETE CASCADE
);

-- 13. Audit & Real-Time ChangeLog
CREATE TABLE IF NOT EXISTS ChangeLog (
    Change_ID INTEGER PRIMARY KEY AUTOINCREMENT,
    Table_Name TEXT NOT NULL,
    Record_ID INTEGER NOT NULL,
    Action TEXT NOT NULL CHECK (Action IN ('INSERT', 'UPDATE', 'DELETE')),
    Changed_At DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- Indexes for high-performance querying
CREATE INDEX IF NOT EXISTS idx_materials_material_name ON Materials(material_name);
CREATE INDEX IF NOT EXISTS idx_materials_category ON Materials(category_id);
CREATE INDEX IF NOT EXISTS idx_materials_status ON Materials(status);
CREATE INDEX IF NOT EXISTS idx_materials_site ON Materials(site_id);
CREATE INDEX IF NOT EXISTS idx_sites_city ON Sites(city);
CREATE INDEX IF NOT EXISTS idx_sites_user ON Sites(user_id);
CREATE INDEX IF NOT EXISTS idx_requests_status ON Requests(status);
CREATE INDEX IF NOT EXISTS idx_requests_material ON Requests(material_name);
CREATE INDEX IF NOT EXISTS idx_transactions_status ON Transactions(status);
CREATE INDEX IF NOT EXISTS idx_transactions_req_user ON Transactions(requester_user_id);
CREATE INDEX IF NOT EXISTS idx_transactions_sel_user ON Transactions(seller_user_id);
CREATE INDEX IF NOT EXISTS idx_inquiries_users ON Inquiries(sender_user_id, receiver_user_id);
CREATE INDEX IF NOT EXISTS idx_changelog_changed_at ON ChangeLog(Changed_At);

-- Triggers for Real-Time ChangeLog Updates
CREATE TRIGGER IF NOT EXISTS trg_material_insert AFTER INSERT ON Materials
BEGIN
    INSERT INTO ChangeLog (Table_Name, Record_ID, Action) VALUES ('Materials', NEW.id, 'INSERT');
END;

CREATE TRIGGER IF NOT EXISTS trg_material_update AFTER UPDATE ON Materials
BEGIN
    INSERT INTO ChangeLog (Table_Name, Record_ID, Action) VALUES ('Materials', NEW.id, 'UPDATE');
END;

CREATE TRIGGER IF NOT EXISTS trg_material_delete AFTER DELETE ON Materials
BEGIN
    INSERT INTO ChangeLog (Table_Name, Record_ID, Action) VALUES ('Materials', OLD.id, 'DELETE');
END;

CREATE TRIGGER IF NOT EXISTS trg_request_insert AFTER INSERT ON Requests
BEGIN
    INSERT INTO ChangeLog (Table_Name, Record_ID, Action) VALUES ('Requests', NEW.id, 'INSERT');
END;

CREATE TRIGGER IF NOT EXISTS trg_request_update AFTER UPDATE ON Requests
BEGIN
    INSERT INTO ChangeLog (Table_Name, Record_ID, Action) VALUES ('Requests', NEW.id, 'UPDATE');
END;

CREATE TRIGGER IF NOT EXISTS trg_request_delete AFTER DELETE ON Requests
BEGIN
    INSERT INTO ChangeLog (Table_Name, Record_ID, Action) VALUES ('Requests', OLD.id, 'DELETE');
END;

CREATE TRIGGER IF NOT EXISTS trg_transaction_insert AFTER INSERT ON Transactions
BEGIN
    INSERT INTO ChangeLog (Table_Name, Record_ID, Action) VALUES ('Transactions', NEW.id, 'INSERT');
END;

CREATE TRIGGER IF NOT EXISTS trg_transaction_update AFTER UPDATE ON Transactions
BEGIN
    INSERT INTO ChangeLog (Table_Name, Record_ID, Action) VALUES ('Transactions', NEW.id, 'UPDATE');
END;

CREATE TRIGGER IF NOT EXISTS trg_transaction_delete AFTER DELETE ON Transactions
BEGIN
    INSERT INTO ChangeLog (Table_Name, Record_ID, Action) VALUES ('Transactions', OLD.id, 'DELETE');
END;

INSERT OR IGNORE INTO schema_version (version) VALUES (1);
