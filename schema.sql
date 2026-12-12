-- Rental Property Management System Schema
PRAGMA foreign_keys = ON;

DROP VIEW IF EXISTS vw_vacant_units;
DROP TABLE IF EXISTS RentPayment;
DROP TABLE IF EXISTS Tenant;
DROP TABLE IF EXISTS Unit;
DROP TABLE IF EXISTS Property;

CREATE TABLE Property (
    property_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    name          TEXT NOT NULL,
    city          TEXT NOT NULL,
    owner_name    TEXT NOT NULL
);

CREATE TABLE Unit (
    unit_id       INTEGER PRIMARY KEY AUTOINCREMENT,
    property_id   INTEGER NOT NULL,
    unit_type     TEXT NOT NULL CHECK (unit_type IN ('1BHK', '2BHK', '3BHK', 'Studio')),
    monthly_rent  REAL NOT NULL CHECK (monthly_rent > 0),
    status        TEXT NOT NULL DEFAULT 'Vacant' CHECK (status IN ('Vacant', 'Occupied')),
    FOREIGN KEY (property_id) REFERENCES Property(property_id) ON DELETE CASCADE
);

CREATE TABLE Tenant (
    tenant_id     INTEGER PRIMARY KEY AUTOINCREMENT,
    name          TEXT NOT NULL,
    phone         TEXT NOT NULL UNIQUE,
    unit_id       INTEGER NOT NULL UNIQUE,
    move_in_date  TEXT NOT NULL,
    FOREIGN KEY (unit_id) REFERENCES Unit(unit_id) ON DELETE CASCADE
);

CREATE TABLE RentPayment (
    payment_id    INTEGER PRIMARY KEY AUTOINCREMENT,
    tenant_id     INTEGER NOT NULL,
    pay_month     TEXT NOT NULL, -- Format: YYYY-MM
    amount        REAL NOT NULL CHECK (amount > 0),
    status        TEXT NOT NULL CHECK (status IN ('Paid', 'Pending', 'Late')),
    FOREIGN KEY (tenant_id) REFERENCES Tenant(tenant_id) ON DELETE CASCADE
);

-- Query 10: View for vacant units
CREATE VIEW vw_vacant_units AS
SELECT
    u.unit_id,
    p.name AS property_name,
    p.city,
    p.owner_name,
    u.unit_type,
    u.monthly_rent,
    u.status
FROM Unit u
JOIN Property p ON u.property_id = p.property_id
WHERE u.status = 'Vacant';

-- Seed Data
INSERT INTO Property (name, city, owner_name) VALUES
('Greenview Residency', 'Bengaluru', 'Ramesh Kulkarni'),
('Lotus Heights', 'Tumakuru', 'Anitha Deshpande'),
('Cauvery Enclave', 'Mysuru', 'Suresh Gowda'),
('Banyan Grove', 'Bengaluru', 'Meera Nair');

INSERT INTO Unit (property_id, unit_type, monthly_rent, status) VALUES
(1, '2BHK', 16500, 'Vacant'),
(1, '2BHK', 18000, 'Vacant'),
(1, '3BHK', 24000, 'Vacant'),
(1, '1BHK', 12000, 'Occupied'),
(2, '2BHK', 11500, 'Vacant'),
(2, '2BHK', 13000, 'Occupied'),
(2, '1BHK', 8500,  'Occupied'),
(3, '2BHK', 14000, 'Vacant'),
(3, '2BHK', 15000, 'Vacant'),
(3, '3BHK', 21000, 'Vacant'),
(3, '2BHK', 14500, 'Occupied'),
(4, '3BHK', 28000, 'Occupied'),
(4, '2BHK', 19500, 'Vacant');

INSERT INTO Tenant (name, phone, unit_id, move_in_date) VALUES
('Arjun Rao', '9845011223', 4, '2026-01-15'),
('Priya Sharma', '9845022334', 6, '2026-03-01'),
('Karthik Hegde', '9845033445', 7, '2026-05-10'),
('Divya Shetty', '9845044556', 11, '2026-06-01'),
('Nikhil Verma', '9845055667', 12, '2026-02-20');

INSERT INTO RentPayment (tenant_id, pay_month, amount, status) VALUES
(1, '2026-11', 12000, 'Paid'),
(1, '2026-12', 12000, 'Paid'),
(2, '2026-11', 13000, 'Paid'),
(2, '2026-12', 13000, 'Pending'),
(3, '2026-11', 8500,  'Late'),
(3, '2026-12', 8500,  'Late'),
(4, '2026-11', 14500, 'Paid'),
(4, '2026-12', 14500, 'Paid'),
(5, '2026-11', 28000, 'Paid'),
(5, '2026-12', 28000, 'Pending');
