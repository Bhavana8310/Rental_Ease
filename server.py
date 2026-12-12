import json
import os
import sqlite3
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "rental_property.db")
SCHEMA_PATH = os.path.join(BASE_DIR, "schema.sql")
STATIC_DIR = os.path.join(BASE_DIR, "static")


def init_db():
    if not os.path.exists(DB_PATH):
        conn = sqlite3.connect(DB_PATH)
        with open(SCHEMA_PATH, "r", encoding="utf-8") as f:
            conn.executescript(f.read())
        conn.commit()
        conn.close()


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


CORE_QUERIES = {
    "q1": {
        "title": "1. Vacant 2BHK Units Under ₹18,000",
        "description": "Filters vacant 2BHK units under a given rent threshold, sorted ascending by rent.",
        "sql": """SELECT u.unit_id, p.name AS property_name, p.city, u.unit_type, u.monthly_rent
FROM Unit u
JOIN Property p ON u.property_id = p.property_id
WHERE u.status = 'Vacant' AND u.unit_type = '2BHK' AND u.monthly_rent <= 18000
ORDER BY u.monthly_rent ASC;""",
    },
    "q2": {
        "title": "2. Total Rent Collected per Property per Month (GROUP BY)",
        "description": "Aggregates paid rent grouped by property and billing month.",
        "sql": """SELECT p.property_id, p.name AS property_name, rp.pay_month, SUM(rp.amount) AS total_collected
FROM RentPayment rp
JOIN Tenant t ON rp.tenant_id = t.tenant_id
JOIN Unit u ON t.unit_id = u.unit_id
JOIN Property p ON u.property_id = p.property_id
WHERE rp.status = 'Paid'
GROUP BY p.property_id, p.name, rp.pay_month
ORDER BY rp.pay_month DESC, total_collected DESC;""",
    },
    "q3": {
        "title": "3. Properties with > 2 Vacant Units (HAVING)",
        "description": "Identifies properties having more than two vacant units using GROUP BY and HAVING.",
        "sql": """SELECT p.property_id, p.name AS property_name, p.city, COUNT(u.unit_id) AS vacant_units
FROM Property p
JOIN Unit u ON p.property_id = u.property_id
WHERE u.status = 'Vacant'
GROUP BY p.property_id, p.name, p.city
HAVING COUNT(u.unit_id) > 2;""",
    },
    "q4": {
        "title": "4. Tenant + Unit + Property Details (JOIN)",
        "description": "Joins Tenant, Unit, and Property tables for a complete occupancy directory.",
        "sql": """SELECT t.tenant_id, t.name AS tenant_name, t.phone, t.move_in_date,
       u.unit_id, u.unit_type, u.monthly_rent,
       p.name AS property_name, p.city, p.owner_name
FROM Tenant t
JOIN Unit u ON t.unit_id = u.unit_id
JOIN Property p ON u.property_id = p.property_id
ORDER BY t.tenant_id;""",
    },
    "q5": {
        "title": "5. Units with No Tenant (LEFT JOIN ... IS NULL)",
        "description": "Finds all units without an assigned tenant record via LEFT JOIN.",
        "sql": """SELECT u.unit_id, p.name AS property_name, p.city, u.unit_type, u.monthly_rent, u.status
FROM Unit u
JOIN Property p ON u.property_id = p.property_id
LEFT JOIN Tenant t ON u.unit_id = t.unit_id
WHERE t.tenant_id IS NULL;""",
    },
    "q6": {
        "title": "6. Pending / Late Rent for Current Month",
        "description": "Lists unpaid or overdue rent entries for the latest billing month.",
        "sql": """SELECT rp.payment_id, t.name AS tenant_name, t.phone, p.name AS property_name,
       u.unit_type, rp.pay_month, rp.amount, rp.status
FROM RentPayment rp
JOIN Tenant t ON rp.tenant_id = t.tenant_id
JOIN Unit u ON t.unit_id = u.unit_id
JOIN Property p ON u.property_id = p.property_id
WHERE rp.pay_month = (SELECT MAX(pay_month) FROM RentPayment)
  AND rp.status IN ('Pending', 'Late');""",
    },
    "q7": {
        "title": "7. Tenants Paying Above Average Rent (Subquery)",
        "description": "Uses a scalar subquery to compare each tenant's unit rent against the portfolio average.",
        "sql": """SELECT t.tenant_id, t.name AS tenant_name, p.name AS property_name, u.unit_type, u.monthly_rent
FROM Tenant t
JOIN Unit u ON t.unit_id = u.unit_id
JOIN Property p ON u.property_id = p.property_id
WHERE u.monthly_rent > (SELECT AVG(monthly_rent) FROM Unit);""",
    },
    "q8": {
        "title": "8. Tenants Who Never Made a Late Payment (NOT EXISTS)",
        "description": "Uses correlated NOT EXISTS to list tenants with zero 'Late' payment records.",
        "sql": """SELECT t.tenant_id, t.name AS tenant_name, t.phone, p.name AS property_name
FROM Tenant t
JOIN Unit u ON t.unit_id = u.unit_id
JOIN Property p ON u.property_id = p.property_id
WHERE NOT EXISTS (
    SELECT 1 FROM RentPayment rp
    WHERE rp.tenant_id = t.tenant_id AND rp.status = 'Late'
);""",
    },
    "q9": {
        "title": "9. Sync Unit Status to 'Occupied' (UPDATE)",
        "description": "Synchronizes Unit.status to 'Occupied' for every unit that has an active tenant.",
        "sql": """UPDATE Unit
SET status = 'Occupied'
WHERE unit_id IN (SELECT unit_id FROM Tenant);""",
        "is_write": True,
    },
    "q10": {
        "title": "10. Vacant Units View (vw_vacant_units)",
        "description": "Queries the pre-defined SQL VIEW vw_vacant_units.",
        "sql": """SELECT * FROM vw_vacant_units ORDER BY monthly_rent ASC;""",
    },
    "bonus": {
        "title": "Bonus: RANK() Properties by Total Income",
        "description": "Ranks all properties by total collected rent using the SQL RANK() window function.",
        "sql": """SELECT p.property_id, p.name AS property_name, p.city,
       COALESCE(SUM(CASE WHEN rp.status = 'Paid' THEN rp.amount ELSE 0 END), 0) AS total_income,
       RANK() OVER (
           ORDER BY COALESCE(SUM(CASE WHEN rp.status = 'Paid' THEN rp.amount ELSE 0 END), 0) DESC
       ) AS income_rank
FROM Property p
LEFT JOIN Unit u ON p.property_id = u.property_id
LEFT JOIN Tenant t ON u.unit_id = t.unit_id
LEFT JOIN RentPayment rp ON t.tenant_id = rp.tenant_id
GROUP BY p.property_id, p.name, p.city;""",
    },
}


class RentalHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=STATIC_DIR, **kwargs)

    def send_json(self, payload, status=200):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def read_json(self):
        length = int(self.headers.get("Content-Length", 0))
        if length == 0:
            return {}
        return json.loads(self.rfile.read(length).decode("utf-8"))

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path
        qs = parse_qs(parsed.query)

        if path == "/api/overview":
            conn = get_db()
            cur = conn.cursor()
            total_properties = cur.execute("SELECT COUNT(*) FROM Property").fetchone()[0]
            total_units = cur.execute("SELECT COUNT(*) FROM Unit").fetchone()[0]
            vacant_units = cur.execute("SELECT COUNT(*) FROM Unit WHERE status = 'Vacant'").fetchone()[0]
            occupied_units = cur.execute("SELECT COUNT(*) FROM Unit WHERE status = 'Occupied'").fetchone()[0]
            active_tenants = cur.execute("SELECT COUNT(*) FROM Tenant").fetchone()[0]
            overdue_count = cur.execute("SELECT COUNT(*) FROM RentPayment WHERE status IN ('Pending', 'Late')").fetchone()[0]
            total_collected = cur.execute("SELECT COALESCE(SUM(amount), 0) FROM RentPayment WHERE status = 'Paid'").fetchone()[0]
            conn.close()
            return self.send_json({
                "total_properties": total_properties,
                "total_units": total_units,
                "vacant_units": vacant_units,
                "occupied_units": occupied_units,
                "active_tenants": active_tenants,
                "overdue_count": overdue_count,
                "total_collected": total_collected,
            })

        if path == "/api/properties":
            conn = get_db()
            rows = conn.execute("""
                SELECT p.property_id, p.name, p.city, p.owner_name,
                       COUNT(u.unit_id) AS total_units,
                       SUM(CASE WHEN u.status = 'Vacant' THEN 1 ELSE 0 END) AS vacant_units,
                       SUM(CASE WHEN u.status = 'Occupied' THEN 1 ELSE 0 END) AS occupied_units
                FROM Property p
                LEFT JOIN Unit u ON p.property_id = u.property_id
                GROUP BY p.property_id
                ORDER BY p.property_id
            """).fetchall()
            conn.close()
            return self.send_json([dict(r) for r in rows])

        if path == "/api/units":
            city = qs.get("city", [""])[0]
            unit_type = qs.get("unit_type", [""])[0]
            vacant_only = qs.get("vacant", [""])[0] == "true"
            sql = """
                SELECT u.unit_id, u.property_id, p.name AS property_name, p.city, p.owner_name,
                       u.unit_type, u.monthly_rent, u.status, t.name AS tenant_name
                FROM Unit u
                JOIN Property p ON u.property_id = p.property_id
                LEFT JOIN Tenant t ON u.unit_id = t.unit_id
                WHERE 1=1
            """
            params = []
            if city:
                sql += " AND p.city = ?"
                params.append(city)
            if unit_type:
                sql += " AND u.unit_type = ?"
                params.append(unit_type)
            if vacant_only:
                sql += " AND u.status = 'Vacant'"
            sql += " ORDER BY u.unit_id"
            conn = get_db()
            rows = conn.execute(sql, params).fetchall()
            conn.close()
            return self.send_json([dict(r) for r in rows])

        if path == "/api/tenants":
            conn = get_db()
            rows = conn.execute("""
                SELECT t.tenant_id, t.name, t.phone, t.unit_id, t.move_in_date,
                       u.unit_type, u.monthly_rent, p.name AS property_name, p.city,
                       COALESCE(SUM(CASE WHEN rp.status = 'Paid' THEN rp.amount ELSE 0 END), 0) AS total_paid,
                       COALESCE(SUM(CASE WHEN rp.status IN ('Pending', 'Late') THEN 1 ELSE 0 END), 0) AS pending_months
                FROM Tenant t
                JOIN Unit u ON t.unit_id = u.unit_id
                JOIN Property p ON u.property_id = p.property_id
                LEFT JOIN RentPayment rp ON t.tenant_id = rp.tenant_id
                GROUP BY t.tenant_id
                ORDER BY t.tenant_id
            """).fetchall()
            conn.close()
            return self.send_json([dict(r) for r in rows])

        if path == "/api/payments":
            conn = get_db()
            rows = conn.execute("""
                SELECT rp.payment_id, rp.tenant_id, t.name AS tenant_name, t.phone,
                       p.name AS property_name, p.city, u.unit_id, u.unit_type,
                       rp.pay_month, rp.amount, rp.status
                FROM RentPayment rp
                JOIN Tenant t ON rp.tenant_id = t.tenant_id
                JOIN Unit u ON t.unit_id = u.unit_id
                JOIN Property p ON u.property_id = p.property_id
                ORDER BY rp.pay_month DESC, rp.payment_id DESC
            """).fetchall()
            conn.close()
            return self.send_json([dict(r) for r in rows])

        if path == "/api/queries":
            meta = {
                k: {"title": v["title"], "description": v["description"]}
                for k, v in CORE_QUERIES.items()
            }
            return self.send_json(meta)

        if path.startswith("/api/queries/"):
            qid = path.split("/")[-1]
            if qid not in CORE_QUERIES:
                return self.send_json({"error": "Unknown query ID"}, 404)
            q = CORE_QUERIES[qid]
            conn = get_db()
            try:
                if q.get("is_write"):
                    conn.execute("BEGIN")
                    cur = conn.execute(q["sql"])
                    affected = cur.rowcount
                    conn.commit()
                    rows = conn.execute("SELECT unit_id, property_id, unit_type, monthly_rent, status FROM Unit ORDER BY unit_id").fetchall()
                    cols = ["unit_id", "property_id", "unit_type", "monthly_rent", "status"]
                    data_rows = [dict(r) for r in rows]
                    desc = f"{q['description']} (Rows affected: {affected})"
                else:
                    cur = conn.execute(q["sql"])
                    cols = [d[0] for d in cur.description] if cur.description else []
                    data_rows = [dict(r) for r in cur.fetchall()]
                    desc = q["description"]
                return self.send_json({
                    "title": q["title"],
                    "description": desc,
                    "sql": q["sql"],
                    "columns": cols,
                    "rows": data_rows,
                })
            except Exception as exc:
                conn.rollback()
                return self.send_json({"error": str(exc)}, 400)
            finally:
                conn.close()

        return super().do_GET()

    def do_POST(self):
        parsed = urlparse(self.path)
        path = parsed.path

        try:
            body = self.read_json()
        except Exception:
            return self.send_json({"error": "Invalid JSON body"}, 400)

        if path == "/api/move-in":
            name = (body.get("name") or "").strip()
            phone = (body.get("phone") or "").strip()
            unit_id = body.get("unit_id")
            move_in_date = (body.get("move_in_date") or "").strip()
            initial_month = (body.get("pay_month") or "").strip()
            payment_status = (body.get("payment_status") or "Paid").strip()

            if not name or not phone or not unit_id or not move_in_date:
                return self.send_json({"error": "Name, phone, unit, and move-in date are required."}, 400)

            conn = get_db()
            try:
                conn.execute("BEGIN IMMEDIATE")
                unit = conn.execute("SELECT unit_id, monthly_rent, status FROM Unit WHERE unit_id = ?", (unit_id,)).fetchone()
                if not unit:
                    raise ValueError("Selected unit does not exist.")
                if unit["status"] != "Vacant":
                    raise ValueError("Selected unit is already Occupied.")

                cur = conn.execute(
                    "INSERT INTO Tenant (name, phone, unit_id, move_in_date) VALUES (?, ?, ?, ?)",
                    (name, phone, unit_id, move_in_date),
                )
                tenant_id = cur.lastrowid
                conn.execute("UPDATE Unit SET status = 'Occupied' WHERE unit_id = ?", (unit_id,))

                if initial_month:
                    conn.execute(
                        "INSERT INTO RentPayment (tenant_id, pay_month, amount, status) VALUES (?, ?, ?, ?)",
                        (tenant_id, initial_month, unit["monthly_rent"], payment_status),
                    )
                conn.commit()
                return self.send_json({"message": f"Tenant '{name}' moved into Unit #{unit_id} (Transaction COMMITTED)."})
            except sqlite3.IntegrityError as exc:
                conn.rollback()
                return self.send_json({"error": f"Constraint violation (ROLLBACK): {exc}"}, 400)
            except Exception as exc:
                conn.rollback()
                return self.send_json({"error": f"Transaction failed (ROLLBACK): {exc}"}, 400)
            finally:
                conn.close()

        if path.startswith("/api/tenants/") and path.endswith("/vacate"):
            tenant_id = path.split("/")[-2]
            conn = get_db()
            try:
                conn.execute("BEGIN IMMEDIATE")
                row = conn.execute("SELECT name, unit_id FROM Tenant WHERE tenant_id = ?", (tenant_id,)).fetchone()
                if not row:
                    raise ValueError("Tenant not found.")
                conn.execute("DELETE FROM Tenant WHERE tenant_id = ?", (tenant_id,))
                conn.execute("UPDATE Unit SET status = 'Vacant' WHERE unit_id = ?", (row["unit_id"],))
                conn.commit()
                return self.send_json({"message": f"Tenant '{row['name']}' vacated Unit #{row['unit_id']} (Unit is now Vacant)."})
            except Exception as exc:
                conn.rollback()
                return self.send_json({"error": str(exc)}, 400)
            finally:
                conn.close()

        if path == "/api/payments":
            tenant_id = body.get("tenant_id")
            pay_month = (body.get("pay_month") or "").strip()
            amount = body.get("amount")
            status = (body.get("status") or "Paid").strip()
            if not tenant_id or not pay_month or not amount:
                return self.send_json({"error": "Tenant, month, and positive amount are required."}, 400)
            conn = get_db()
            try:
                conn.execute(
                    "INSERT INTO RentPayment (tenant_id, pay_month, amount, status) VALUES (?, ?, ?, ?)",
                    (tenant_id, pay_month, float(amount), status),
                )
                conn.commit()
                return self.send_json({"message": f"Rent entry for {pay_month} recorded ({status})."})
            except Exception as exc:
                conn.rollback()
                return self.send_json({"error": str(exc)}, 400)
            finally:
                conn.close()

        if path.startswith("/api/payments/") and path.endswith("/status"):
            payment_id = path.split("/")[-2]
            new_status = (body.get("status") or "").strip()
            if new_status not in ("Paid", "Pending", "Late"):
                return self.send_json({"error": "Invalid payment status."}, 400)
            conn = get_db()
            try:
                conn.execute("UPDATE RentPayment SET status = ? WHERE payment_id = ?", (new_status, payment_id))
                conn.commit()
                return self.send_json({"message": f"Payment #{payment_id} updated to {new_status}."})
            except Exception as exc:
                conn.rollback()
                return self.send_json({"error": str(exc)}, 400)
            finally:
                conn.close()

        if path == "/api/properties":
            name = (body.get("name") or "").strip()
            city = (body.get("city") or "").strip()
            owner_name = (body.get("owner_name") or "").strip()
            if not name or not city or not owner_name:
                return self.send_json({"error": "Property name, city, and owner name are required."}, 400)
            conn = get_db()
            try:
                conn.execute("INSERT INTO Property (name, city, owner_name) VALUES (?, ?, ?)", (name, city, owner_name))
                conn.commit()
                return self.send_json({"message": f"Property '{name}' added."})
            except Exception as exc:
                conn.rollback()
                return self.send_json({"error": str(exc)}, 400)
            finally:
                conn.close()

        if path == "/api/units":
            property_id = body.get("property_id")
            unit_type = (body.get("unit_type") or "").strip()
            monthly_rent = body.get("monthly_rent")
            if not property_id or not unit_type or not monthly_rent:
                return self.send_json({"error": "Property, unit type, and monthly rent are required."}, 400)
            conn = get_db()
            try:
                conn.execute(
                    "INSERT INTO Unit (property_id, unit_type, monthly_rent, status) VALUES (?, ?, ?, 'Vacant')",
                    (property_id, unit_type, float(monthly_rent)),
                )
                conn.commit()
                return self.send_json({"message": f"New {unit_type} unit added."})
            except Exception as exc:
                conn.rollback()
                return self.send_json({"error": str(exc)}, 400)
            finally:
                conn.close()

        if path == "/api/sql":
            sql = (body.get("sql") or "").strip()
            if not sql:
                return self.send_json({"error": "SQL query cannot be empty."}, 400)
            first_word = sql.lstrip("(").split()[0].upper()
            if first_word not in ("SELECT", "WITH", "PRAGMA", "EXPLAIN"):
                return self.send_json({"error": "Only read-only SELECT / WITH / PRAGMA queries are permitted here."}, 400)
            conn = get_db()
            try:
                cur = conn.execute(sql)
                cols = [d[0] for d in cur.description] if cur.description else []
                rows = [dict(r) for r in cur.fetchall()]
                return self.send_json({"columns": cols, "rows": rows})
            except Exception as exc:
                return self.send_json({"error": str(exc)}, 400)
            finally:
                conn.close()

        return self.send_json({"error": "Endpoint not found"}, 404)


if __name__ == "__main__":
    init_db()
    server = ThreadingHTTPServer(("127.0.0.1", 8000), RentalHandler)
    print("RentEase — Rental Property Management System running at http://127.0.0.1:8000")
    server.serve_forever()
