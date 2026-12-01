import os
import tempfile
import unittest

from database import Database


class DatabaseTests(unittest.TestCase):
    def setUp(self):
        handle, self.db_path = tempfile.mkstemp(suffix=".db")
        os.close(handle)
        os.unlink(self.db_path)
        self.db = Database(self.db_path)

    def tearDown(self):
        self.db.close()
        if os.path.exists(self.db_path):
            os.unlink(self.db_path)

    def test_default_admin_login(self):
        user = self.db.authenticate("admin", "admin123")
        self.assertIsNotNone(user)
        self.assertIsNone(self.db.authenticate("admin", "wrong"))

    def test_customer_create_search_and_delete(self):
        self.db.save_customer("Ana Santos", "09123456789", "Tagum City")
        rows = self.db.list_customers("Ana")
        self.assertEqual(len(rows), 1)
        self.db.delete_customer(rows[0]["id"])
        self.assertEqual(len(self.db.list_customers("Ana")), 0)

    def test_rental_starts_occupies_and_ends(self):
        unit = self.db.list_units()[0]
        self.db.start_rental(unit["id"])
        occupied = self.db.list_units()[0]
        self.assertEqual(occupied["status"], "Occupied")
        sessions = self.db.active_sessions()
        self.assertEqual(len(sessions), 1)
        result = self.db.end_rental(sessions[0]["id"], 100)
        self.assertGreaterEqual(result["fee"], 0)
        self.assertEqual(result["change"], 100 - result["fee"])
        with self.assertRaises(ValueError):
            self.db.end_rental(sessions[0]["id"], 100)

    def test_rental_quote_uses_active_session_rate(self):
        unit = self.db.list_units()[0]
        self.db.start_rental(unit["id"])
        session = self.db.active_sessions()[0]
        quote = self.db.rental_quote(session["id"])
        self.assertEqual(quote["minutes"], 1)
        self.assertGreater(quote["fee"], 0)

    def test_service_payment_rejects_insufficient_amount(self):
        with self.assertRaises(ValueError):
            self.db.create_service_transaction(None, "Printing", 10, 5, 20)


if __name__ == "__main__":
    unittest.main()
