import tkinter as tk

from app import ComShopApp
from database import Database


def main():
    db = Database()
    root = tk.Tk()
    app = ComShopApp(root, db)
    root.protocol("WM_DELETE_WINDOW", lambda: (db.close(), root.destroy()))
    root.mainloop()


if __name__ == "__main__":
    main()
