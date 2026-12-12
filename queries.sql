-- 1. Vacant 2BHK units under a given rent (e.g. 18000), sorted by rent
SELECT u.unit_id, p.name AS property_name, p.city, u.unit_type, u.monthly_rent
FROM Unit u
JOIN Property p ON u.property_id = p.property_id
WHERE u.status = 'Vacant' AND u.unit_type = '2BHK' AND u.monthly_rent <= 18000
ORDER BY u.monthly_rent ASC;

-- 2. Total rent collected per property per month (GROUP BY)
SELECT p.property_id, p.name AS property_name, rp.pay_month, SUM(rp.amount) AS total_collected
FROM RentPayment rp
JOIN Tenant t ON rp.tenant_id = t.tenant_id
JOIN Unit u ON t.unit_id = u.unit_id
JOIN Property p ON u.property_id = p.property_id
WHERE rp.status = 'Paid'
GROUP BY p.property_id, p.name, rp.pay_month
ORDER BY rp.pay_month DESC, total_collected DESC;

-- 3. Properties with more than 2 vacant units (HAVING)
SELECT p.property_id, p.name AS property_name, p.city, COUNT(u.unit_id) AS vacant_units
FROM Property p
JOIN Unit u ON p.property_id = u.property_id
WHERE u.status = 'Vacant'
GROUP BY p.property_id, p.name, p.city
HAVING COUNT(u.unit_id) > 2;

-- 4. Tenant + unit + property details (JOIN)
SELECT t.tenant_id, t.name AS tenant_name, t.phone, t.move_in_date,
       u.unit_id, u.unit_type, u.monthly_rent,
       p.name AS property_name, p.city, p.owner_name
FROM Tenant t
JOIN Unit u ON t.unit_id = u.unit_id
JOIN Property p ON u.property_id = p.property_id
ORDER BY t.tenant_id;

-- 5. Units with no tenant (LEFT JOIN ... IS NULL)
SELECT u.unit_id, p.name AS property_name, p.city, u.unit_type, u.monthly_rent, u.status
FROM Unit u
JOIN Property p ON u.property_id = p.property_id
LEFT JOIN Tenant t ON u.unit_id = t.unit_id
WHERE t.tenant_id IS NULL;

-- 6. Pending / late rent payments for the current month (2026-12)
SELECT rp.payment_id, t.name AS tenant_name, t.phone, p.name AS property_name,
       u.unit_type, rp.pay_month, rp.amount, rp.status
FROM RentPayment rp
JOIN Tenant t ON rp.tenant_id = t.tenant_id
JOIN Unit u ON t.unit_id = u.unit_id
JOIN Property p ON u.property_id = p.property_id
WHERE rp.pay_month = '2026-12' AND rp.status IN ('Pending', 'Late');

-- 7. Tenants paying rent above the average rent (subquery)
SELECT t.tenant_id, t.name AS tenant_name, p.name AS property_name, u.unit_type, u.monthly_rent
FROM Tenant t
JOIN Unit u ON t.unit_id = u.unit_id
JOIN Property p ON u.property_id = p.property_id
WHERE u.monthly_rent > (SELECT AVG(monthly_rent) FROM Unit);

-- 8. Tenants who never made a late payment (NOT EXISTS)
SELECT t.tenant_id, t.name AS tenant_name, t.phone, p.name AS property_name
FROM Tenant t
JOIN Unit u ON t.unit_id = u.unit_id
JOIN Property p ON u.property_id = p.property_id
WHERE NOT EXISTS (
    SELECT 1 FROM RentPayment rp
    WHERE rp.tenant_id = t.tenant_id AND rp.status = 'Late'
);

-- 9. Update a unit status to 'Occupied' when a tenant moves in (UPDATE)
UPDATE Unit
SET status = 'Occupied'
WHERE unit_id = 1;

-- 10. Query the vacant units view (CREATE VIEW vw_vacant_units)
SELECT * FROM vw_vacant_units ORDER BY monthly_rent ASC;

-- Bonus: RANK() properties by total income
SELECT p.property_id, p.name AS property_name, p.city,
       COALESCE(SUM(CASE WHEN rp.status = 'Paid' THEN rp.amount ELSE 0 END), 0) AS total_income,
       RANK() OVER (
           ORDER BY COALESCE(SUM(CASE WHEN rp.status = 'Paid' THEN rp.amount ELSE 0 END), 0) DESC
       ) AS income_rank
FROM Property p
LEFT JOIN Unit u ON p.property_id = u.property_id
LEFT JOIN Tenant t ON u.unit_id = t.unit_id
LEFT JOIN RentPayment rp ON t.tenant_id = rp.tenant_id
GROUP BY p.property_id, p.name, p.city;
