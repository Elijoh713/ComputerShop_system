"""Start the legacy Tkinter version of the ComShop app."""

import tkinter as tk

from app import ComShopApp
from database import Database


def main():
    """Open the database and launch the desktop window."""
    db = Database()
    root = tk.Tk()
    ComShopApp(root, db)
    root.protocol("WM_DELETE_WINDOW", lambda: (db.close(), root.destroy()))
    root.mainloop()


if __name__ == "__main__":
    main()
