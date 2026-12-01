import gc
import os
import tempfile
import unittest
from pathlib import Path

from streamlit.testing.v1 import AppTest


class StreamlitAppTests(unittest.TestCase):
    def test_login_and_all_pages_render(self):
        previous_db_path = os.environ.get("COMSHOP_DB_PATH")
        handle, db_path = tempfile.mkstemp(suffix=".db")
        os.close(handle)
        os.unlink(db_path)
        os.environ["COMSHOP_DB_PATH"] = db_path
        app = None
        try:
            app_path = Path(__file__).with_name("streamlit_app.py").resolve()
            app = AppTest.from_file(str(app_path), default_timeout=20).run()
            self.assertFalse(app.exception)

            app.text_input[0].set_value("admin")
            app.text_input[1].set_value("admin123")
            app.button[0].click().run(timeout=20)
            self.assertFalse(app.exception)
            self.assertEqual([title.value for title in app.title], ["Overview"])

            pages = {
                "app_pages/customers.py": "Customers",
                "app_pages/units.py": "Computer units",
                "app_pages/rentals.py": "Rentals",
                "app_pages/services.py": "Printing and scanning",
                "app_pages/transactions.py": "Transactions",
                "app_pages/reports.py": "Reports",
            }
            for path, expected_title in pages.items():
                app.switch_page(path).run(timeout=20)
                self.assertFalse(app.exception, path)
                self.assertEqual([title.value for title in app.title], [expected_title])
        finally:
            if app is not None and "comshop_db" in app.session_state:
                app.session_state["comshop_db"].close()
            del app
            gc.collect()
            if previous_db_path is None:
                os.environ.pop("COMSHOP_DB_PATH", None)
            else:
                os.environ["COMSHOP_DB_PATH"] = previous_db_path
            if os.path.exists(db_path):
                os.unlink(db_path)


if __name__ == "__main__":
    unittest.main()
