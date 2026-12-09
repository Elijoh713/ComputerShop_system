import hashlib
import secrets
import sqlite3
from datetime import datetime
from pathlib import Path


class Database:
    def __init__(self, db_path="comshop.db"):
        self.db_path = str(Path(db_path).resolve())
        self.connection = sqlite3.connect(self.db_path, check_same_thread=False)
        self.connection.row_factory = sqlite3.Row
        self.connection.execute("PRAGMA foreign_keys = ON")
        self.create_tables()
        self.seed_data()

    def create_tables(self):
        self.connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                password_salt TEXT NOT NULL,
                role TEXT NOT NULL DEFAULT 'admin'
            );

            CREATE TABLE IF NOT EXISTS customers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                contact TEXT,
                address TEXT,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS computer_units (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                unit_number TEXT NOT NULL UNIQUE,
                status TEXT NOT NULL DEFAULT 'Available',
                hourly_rate REAL NOT NULL DEFAULT 20.0
            );

            CREATE TABLE IF NOT EXISTS rental_sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                customer_id INTEGER,
                unit_id INTEGER NOT NULL,
                start_time TEXT NOT NULL,
                end_time TEXT,
                status TEXT NOT NULL DEFAULT 'Active',
                hourly_rate REAL NOT NULL,
                rental_fee REAL NOT NULL DEFAULT 0,
                FOREIGN KEY (customer_id) REFERENCES customers(id),
                FOREIGN KEY (unit_id) REFERENCES computer_units(id)
            );

            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                customer_id INTEGER,
                transaction_type TEXT NOT NULL,
                description TEXT NOT NULL,
                amount REAL NOT NULL,
                amount_paid REAL NOT NULL DEFAULT 0,
                change_due REAL NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL,
                FOREIGN KEY (customer_id) REFERENCES customers(id)
            );

            CREATE TABLE IF NOT EXISTS transaction_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                transaction_id INTEGER NOT NULL,
                item_type TEXT NOT NULL,
                quantity INTEGER NOT NULL,
                unit_price REAL NOT NULL,
                line_total REAL NOT NULL,
                FOREIGN KEY (transaction_id) REFERENCES transactions(id) ON DELETE CASCADE
            );
            """
        )
        self.connection.commit()

    def seed_data(self):
        if not self.connection.execute("SELECT 1 FROM users").fetchone():
            self.create_user("admin", "admin123", "admin")
        unit_count = self.connection.execute("SELECT COUNT(*) FROM computer_units").fetchone()[0]
        if unit_count == 0:
            self.connection.executemany(
                "INSERT INTO computer_units (unit_number, status, hourly_rate) VALUES (?, 'Available', 20)",
                [(f"PC-{number:02d}",) for number in range(1, 11)],
            )
            self.connection.commit()

    @staticmethod
    def hash_password(password, salt=None):
        salt = salt or secrets.token_hex(16)
        password_hash = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), salt.encode("utf-8"), 120000
        ).hex()
        return password_hash, salt

    def create_user(self, username, password, role="staff"):
        password_hash, salt = self.hash_password(password)
        self.connection.execute(
            "INSERT INTO users (username, password_hash, password_salt, role) VALUES (?, ?, ?, ?)",
            (username, password_hash, salt, role),
        )
        self.connection.commit()

    def authenticate(self, username, password):
        row = self.connection.execute(
            "SELECT * FROM users WHERE username = ?", (username,)
        ).fetchone()
        if not row:
            return None
        password_hash, _ = self.hash_password(password, row["password_salt"])
        return row if secrets.compare_digest(password_hash, row["password_hash"]) else None

    def list_customers(self, search=""):
        if search:
            pattern = f"%{search}%"
            return self.connection.execute(
                """SELECT * FROM customers
                   WHERE name LIKE ? OR contact LIKE ? OR address LIKE ?
                   ORDER BY name""",
                (pattern, pattern, pattern),
            ).fetchall()
        return self.connection.execute(
            "SELECT * FROM customers ORDER BY name"
        ).fetchall()

    def save_customer(self, name, contact, address, customer_id=None):
        name = name.strip()
        if not name:
            raise ValueError("Customer name is required.")
        if customer_id:
            self.connection.execute(
                "UPDATE customers SET name=?, contact=?, address=? WHERE id=?",
                (name, contact.strip(), address.strip(), customer_id),
            )
        else:
            self.connection.execute(
                "INSERT INTO customers (name, contact, address, created_at) VALUES (?, ?, ?, ?)",
                (name, contact.strip(), address.strip(), datetime.now().isoformat()),
            )
        self.connection.commit()

    def delete_customer(self, customer_id):
        self.connection.execute("DELETE FROM customers WHERE id=?", (customer_id,))
        self.connection.commit()

    def list_units(self):
        return self.connection.execute(
            "SELECT * FROM computer_units ORDER BY unit_number"
        ).fetchall()

    def save_unit(self, unit_number, hourly_rate, unit_id=None):
        unit_number = unit_number.strip().upper()
        if not unit_number:
            raise ValueError("Unit number is required.")
        rate = float(hourly_rate)
        if rate <= 0:
            raise ValueError("Hourly rate must be greater than zero.")
        if unit_id:
            self.connection.execute(
                "UPDATE computer_units SET unit_number=?, hourly_rate=? WHERE id=?",
                (unit_number, rate, unit_id),
            )
        else:
            self.connection.execute(
                "INSERT INTO computer_units (unit_number, status, hourly_rate) VALUES (?, 'Available', ?)",
                (unit_number, rate),
            )
        self.connection.commit()

    def delete_unit(self, unit_id):
        if self.connection.execute(
            "SELECT 1 FROM rental_sessions WHERE unit_id=? AND status='Active'",
            (unit_id,),
        ).fetchone():
            raise ValueError("An active rental must be ended before deleting this unit.")
        self.connection.execute("DELETE FROM computer_units WHERE id=?", (unit_id,))
        self.connection.commit()

    def active_sessions(self):
        return self.connection.execute(
            """SELECT r.*, c.name AS customer_name, u.unit_number, u.hourly_rate AS current_rate
               FROM rental_sessions r
               LEFT JOIN customers c ON c.id=r.customer_id
               JOIN computer_units u ON u.id=r.unit_id
               WHERE r.status='Active'
               ORDER BY r.start_time DESC"""
        ).fetchall()

    def rental_quote(self, rental_id, at=None):
        rental = self.connection.execute(
               """SELECT start_time, hourly_rate FROM rental_sessions
                  WHERE id=? AND status='Active'""",
               (rental_id,),
        ).fetchone()
        if not rental:
               raise ValueError("Active rental session not found.")
        end_time = at or datetime.now()
        start = datetime.fromisoformat(rental["start_time"])
        minutes = max(1, int((end_time - start).total_seconds() // 60))
        fee = round(minutes / 60 * rental["hourly_rate"], 2)
        fee = round(fee + 0.004, 2)
        return {"minutes": minutes, "fee": fee}

    def start_rental(self, unit_id, customer_id=None):
        unit = self.connection.execute(
            "SELECT * FROM computer_units WHERE id=?", (unit_id,)
        ).fetchone()
        if not unit:
            raise ValueError("Computer unit not found.")
        if unit["status"] == "Occupied":
            raise ValueError("This computer unit is already occupied.")
        now = datetime.now().isoformat()
        self.connection.execute(
            """INSERT INTO rental_sessions
               (customer_id, unit_id, start_time, status, hourly_rate)
               VALUES (?, ?, ?, 'Active', ?)""",
            (customer_id or None, unit_id, now, unit["hourly_rate"]),
        )
        self.connection.execute(
            "UPDATE computer_units SET status='Occupied' WHERE id=?", (unit_id,)
        )
        self.connection.commit()

    def end_rental(self, rental_id, amount_paid):
        rental = self.connection.execute(
            """SELECT r.*, u.unit_number FROM rental_sessions r
               JOIN computer_units u ON u.id=r.unit_id
               WHERE r.id=? AND r.status='Active'""",
            (rental_id,),
        ).fetchone()
        if not rental:
            raise ValueError("Active rental session not found.")
        now = datetime.now()
        quote = self.rental_quote(rental_id, now)
        minutes = quote["minutes"]
        fee = quote["fee"]
        amount_paid = float(amount_paid)
        if amount_paid < fee:
            raise ValueError(
                f"Payment is insufficient. Total due is PHP {fee:.2f}."
            )
        change = round(amount_paid - fee, 2)
        description = f"Computer rental - {rental['unit_number']} ({minutes} minutes)"
        cursor = self.connection.execute(
            """INSERT INTO transactions
               (customer_id, transaction_type, description, amount, amount_paid, change_due, created_at)
               VALUES (?, 'Rental', ?, ?, ?, ?, ?)""",
            (rental["customer_id"], description, fee, amount_paid, change, now.isoformat()),
        )
        transaction_id = cursor.lastrowid
        self.connection.execute(
            "INSERT INTO transaction_items (transaction_id, item_type, quantity, unit_price, line_total) VALUES (?, 'Rental', 1, ?, ?)",
            (transaction_id, fee, fee),
        )
        self.connection.execute(
            """UPDATE rental_sessions SET end_time=?, status='Completed', rental_fee=?
               WHERE id=?""",
            (now.isoformat(), fee, rental_id),
        )
        self.connection.execute(
            "UPDATE computer_units SET status='Available' WHERE id=?", (rental["unit_id"],)
        )
        self.connection.commit()
        return {
            "transaction_id": transaction_id,
            "fee": fee,
            "amount_paid": amount_paid,
            "change": change,
            "minutes": minutes,
            "unit_number": rental["unit_number"],
        }

    def create_service_transaction(self, customer_id, service_type, quantity, unit_price, amount_paid):
        quantity = int(quantity)
        unit_price = float(unit_price)
        amount_paid = float(amount_paid)
        if quantity <= 0 or unit_price < 0:
            raise ValueError("Quantity and unit price must be valid.")
        total = round(quantity * unit_price, 2)
        if amount_paid < total:
            raise ValueError(f"Payment is insufficient. Total due is PHP {total:.2f}.")
        change = round(amount_paid - total, 2)
        now = datetime.now()
        description = f"{service_type} service - {quantity} unit(s)"
        cursor = self.connection.execute(
            """INSERT INTO transactions
               (customer_id, transaction_type, description, amount, amount_paid, change_due, created_at)
               VALUES (?, 'Service', ?, ?, ?, ?, ?)""",
            (customer_id or None, description, total, amount_paid, change, now.isoformat()),
        )
        transaction_id = cursor.lastrowid
        self.connection.execute(
            "INSERT INTO transaction_items (transaction_id, item_type, quantity, unit_price, line_total) VALUES (?, ?, ?, ?, ?)",
            (transaction_id, service_type, quantity, unit_price, total),
        )
        self.connection.commit()
        return {
            "transaction_id": transaction_id,
            "total": total,
            "amount_paid": amount_paid,
            "change": change,
        }

    def get_transaction(self, transaction_id):
        return self.connection.execute(
            """SELECT t.*, c.name AS customer_name
               FROM transactions t LEFT JOIN customers c ON c.id=t.customer_id
               WHERE t.id=?""",
            (transaction_id,),
        ).fetchone()

    def list_transactions(self, limit=200):
        return self.connection.execute(
            """SELECT t.*, c.name AS customer_name
               FROM transactions t LEFT JOIN customers c ON c.id=t.customer_id
               ORDER BY t.created_at DESC LIMIT ?""",
            (limit,),
        ).fetchall()

    def sales_report(self, start_date, end_date):
        start = f"{start_date}T00:00:00"
        end = f"{end_date}T23:59:59.999999"
        return self.connection.execute(
            """SELECT transaction_type, COUNT(*) AS transaction_count,
                      ROUND(SUM(amount), 2) AS total_sales
               FROM transactions
               WHERE created_at >= ? AND created_at <= ?
               GROUP BY transaction_type
               ORDER BY transaction_type""",
            (start, end),
        ).fetchall()

    def usage_report(self, start_date, end_date):
        start = f"{start_date}T00:00:00"
        end = f"{end_date}T23:59:59.999999"
        return self.connection.execute(
            """SELECT u.unit_number, COUNT(r.id) AS session_count,
                      ROUND(SUM(r.rental_fee), 2) AS rental_income
               FROM computer_units u
               LEFT JOIN rental_sessions r
                 ON r.unit_id=u.id AND r.status='Completed'
                 AND r.end_time >= ? AND r.end_time <= ?
               GROUP BY u.id, u.unit_number
               ORDER BY u.unit_number""",
            (start, end),
        ).fetchall()

    def close(self):
        self.connection.close()
