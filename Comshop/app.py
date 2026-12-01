import csv
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import streamlit as st

from database import Database


class ComShopApp:
    def __init__(self, root, db):
        root.title("Computer Shop Management System")
        root.geometry("1100x700")
        root.minsize(900, 600)

        self.root = root
        self.db = db
        self.logged_in = False
        self.show_login()

    def clear(self):
        for widget in self.root.winfo_children():
            widget.destroy()

    def show_login(self):
        self.clear()
        frame = ttk.Frame(self.root, padding=30)
        frame.place(relx=0.5, rely=0.5, anchor="center")
        ttk.Label(frame, text="ComputerShop Management System", font=("Segoe UI", 18, "bold")).grid(
            row=0, column=0, columnspan=2, pady=(0, 20)
        )
        ttk.Label(frame, text="Username").grid(row=1, column=0, sticky="w", pady=5)
        username = ttk.Entry(frame, width=30)
        username.grid(row=1, column=1, pady=5)
        ttk.Label(frame, text="Password").grid(row=2, column=0, sticky="w", pady=5)
        password = ttk.Entry(frame, width=30, show="*")
        password.grid(row=2, column=1, pady=5)

        def login(event=None):
            user = self.db.authenticate(username.get().strip(), password.get())
            if not user:
                messagebox.showerror("Login failed", "Invalid username or password.")
                return
            self.logged_in = True
            self.show_main(user)

        ttk.Button(frame, text="Login", command=login).grid(row=3, column=0, columnspan=2, pady=15)
        password.bind("<Return>", login)
        username.focus_set()

    def show_main(self, user):
        self.clear()
        top = ttk.Frame(self.root, padding=10)
        top.pack(fill="x")
        ttk.Label(
            top,
            text=f"Computer Shop Management System  |  Logged in: {user['username']} ({user['role']})",
            font=("Segoe UI", 12, "bold"),
        ).pack(side="left")
        ttk.Button(top, text="Logout", command=self.show_login).pack(side="right")

        notebook = ttk.Notebook(self.root)
        notebook.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        self.create_customers_tab(notebook)
        self.create_units_tab(notebook)
        self.create_rental_tab(notebook)
        self.create_services_tab(notebook)
        self.create_transactions_tab(notebook)
        self.create_reports_tab(notebook)

    def create_customers_tab(self, notebook):
        tab = ttk.Frame(notebook, padding=10)
        notebook.add(tab, text="Customers")
        search = ttk.Entry(tab)
        search.pack(side="top", fill="x")
        self.customer_search = search

        columns = ("id", "name", "contact", "address")
        tree = ttk.Treeview(tab, columns=columns, show="headings")
        for column, width in zip(columns, (50, 220, 180, 300)):
            tree.heading(column, text=column.title())
            tree.column(column, width=width)
        tree.pack(fill="both", expand=True, pady=8)
        self.customer_tree = tree
        controls = ttk.Frame(tab)
        controls.pack(fill="x")

        def refresh(event=None):
            for item in tree.get_children():
                tree.delete(item)
            for row in self.db.list_customers(search.get()):
                tree.insert("", "end", values=(row["id"], row["name"], row["contact"] or "", row["address"] or ""))

        def add_or_edit(edit=False):
            row = None
            if edit:
                selected = tree.selection()
                if not selected:
                    messagebox.showwarning("Customer", "Select a customer first.")
                    return
                row = tree.item(selected[0], "values")
            dialog = tk.Toplevel(self.root)
            dialog.title("Edit Customer" if edit else "Add Customer")
            dialog.transient(self.root)
            dialog.grab_set()
            fields = {}
            for index, (label, key) in enumerate((("Name", "name"), ("Contact", "contact"), ("Address", "address"))):
                ttk.Label(dialog, text=label).grid(row=index, column=0, sticky="w", padx=10, pady=5)
                entry = ttk.Entry(dialog, width=40)
                entry.grid(row=index, column=1, padx=10, pady=5)
                fields[key] = entry
                if row:
                    entry.insert(0, row[index + 1])

            def save():
                try:
                    self.db.save_customer(
                        fields["name"].get(),
                        fields["contact"].get(),
                        fields["address"].get(),
                        int(row[0]) if row else None,
                    )
                    dialog.destroy()
                    refresh()
                except Exception as exc:
                    messagebox.showerror("Save failed", str(exc))

            ttk.Button(dialog, text="Save", command=save).grid(row=3, column=0, columnspan=2, pady=10)

        def delete():
            selected = tree.selection()
            if not selected:
                messagebox.showwarning("Customer", "Select a customer first.")
                return
            row = tree.item(selected[0], "values")
            if messagebox.askyesno("Delete Customer", f"Delete {row[1]}?"):
                self.db.delete_customer(int(row[0]))
                refresh()

        ttk.Button(controls, text="Add", command=lambda: add_or_edit(False)).pack(side="left")
        ttk.Button(controls, text="Edit", command=lambda: add_or_edit(True)).pack(side="left", padx=5)
        ttk.Button(controls, text="Delete", command=delete).pack(side="left")
        search.bind("<KeyRelease>", refresh)
        refresh()

    def create_units_tab(self, notebook):
        tab = ttk.Frame(notebook, padding=10)
        notebook.add(tab, text="Computer Units")
        columns = ("id", "unit_number", "status", "hourly_rate")
        tree = ttk.Treeview(tab, columns=columns, show="headings")
        for column, width in zip(columns, (50, 180, 150, 150)):
            tree.heading(column, text=column.replace("_", " ").title())
            tree.column(column, width=width)
        tree.pack(fill="both", expand=True)

        def refresh():
            for item in tree.get_children():
                tree.delete(item)
            for row in self.db.list_units():
                tree.insert("", "end", values=(row["id"], row["unit_number"], row["status"], f"{row['hourly_rate']:.2f}"))

        def edit_unit(delete=False):
            selected = tree.selection()
            row = tree.item(selected[0], "values") if selected else None
            if not row and not delete:
                messagebox.showwarning("Computer Unit", "Select a unit first.")
                return
            if delete:
                if not row:
                    messagebox.showwarning("Computer Unit", "Select a unit first.")
                    return
                if messagebox.askyesno("Delete Unit", f"Delete {row[1]}?"):
                    try:
                        self.db.delete_unit(int(row[0]))
                        refresh()
                    except Exception as exc:
                        messagebox.showerror("Delete failed", str(exc))
                return
            dialog = tk.Toplevel(self.root)
            dialog.title("Edit Unit")
            ttk.Label(dialog, text="Unit Number").grid(row=0, column=0, padx=10, pady=5)
            number = ttk.Entry(dialog)
            number.grid(row=0, column=1, padx=10, pady=5)
            ttk.Label(dialog, text="Hourly Rate").grid(row=1, column=0, padx=10, pady=5)
            rate = ttk.Entry(dialog)
            rate.grid(row=1, column=1, padx=10, pady=5)
            number.insert(0, row[1])
            rate.insert(0, row[3])

            def save():
                try:
                    self.db.save_unit(number.get(), rate.get(), int(row[0]))
                    dialog.destroy()
                    refresh()
                except Exception as exc:
                    messagebox.showerror("Save failed", str(exc))

            ttk.Button(dialog, text="Save", command=save).grid(row=2, column=0, columnspan=2, pady=10)

        controls = ttk.Frame(tab)
        controls.pack(fill="x", pady=8)
        ttk.Button(controls, text="Edit", command=lambda: edit_unit(False)).pack(side="left")
        ttk.Button(controls, text="Delete", command=lambda: edit_unit(True)).pack(side="left", padx=5)

        def add_unit():
            dialog = tk.Toplevel(self.root)
            dialog.title("Add Unit")
            ttk.Label(dialog, text="Unit Number").grid(row=0, column=0, padx=10, pady=5)
            number = ttk.Entry(dialog)
            number.grid(row=0, column=1, padx=10, pady=5)
            ttk.Label(dialog, text="Hourly Rate").grid(row=1, column=0, padx=10, pady=5)
            rate = ttk.Entry(dialog)
            rate.insert(0, "20")
            rate.grid(row=1, column=1, padx=10, pady=5)

            def save():
                try:
                    self.db.save_unit(number.get(), rate.get())
                    dialog.destroy()
                    refresh()
                except Exception as exc:
                    messagebox.showerror("Save failed", str(exc))

            ttk.Button(dialog, text="Save", command=save).grid(row=2, column=0, columnspan=2, pady=10)

        ttk.Button(controls, text="Add", command=add_unit).pack(side="right")
        refresh()

    def create_rental_tab(self, notebook):
        tab = ttk.Frame(notebook, padding=10)
        notebook.add(tab, text="Rentals")
        left = ttk.Frame(tab)
        left.pack(side="left", fill="both", expand=True)
        right = ttk.Frame(tab)
        right.pack(side="right", fill="y", padx=(10, 0))

        columns = ("id", "unit", "customer", "start", "rate")
        tree = ttk.Treeview(left, columns=columns, show="headings")
        for column, width in zip(columns, (50, 100, 180, 200, 100)):
            tree.heading(column, text=column.title())
            tree.column(column, width=width)
        tree.pack(fill="both", expand=True)

        ttk.Label(right, text="Available Unit").grid(row=0, column=0, sticky="w")
        unit_combo = ttk.Combobox(right, state="readonly", width=20)
        unit_combo.grid(row=0, column=1, pady=5)
        ttk.Label(right, text="Customer").grid(row=1, column=0, sticky="w")
        customer_combo = ttk.Combobox(right, state="readonly", width=20)
        customer_combo.grid(row=1, column=1, pady=5)

        def refresh():
            for item in tree.get_children():
                tree.delete(item)
            for row in self.db.active_sessions():
                tree.insert("", "end", values=(row["id"], row["unit_number"], row["customer_name"] or "Walk-in", row["start_time"], f"{row['hourly_rate']:.2f}"))
            units = [(row["id"], row["unit_number"]) for row in self.db.list_units() if row["status"] == "Available"]
            unit_combo["values"] = [f"{id}: {number}" for id, number in units]
            customers = [(row["id"], row["name"]) for row in self.db.list_customers()]
            customer_combo["values"] = [f"{id}: {name}" for id, name in customers]

        def start_rental():
            if not unit_combo.get():
                messagebox.showwarning("Rental", "Select an available unit.")
                return
            unit_id = int(unit_combo.get().split(":", 1)[0])
            customer_id = int(customer_combo.get().split(":", 1)[0]) if customer_combo.get() else None
            try:
                self.db.start_rental(unit_id, customer_id)
                refresh()
            except Exception as exc:
                messagebox.showerror("Rental failed", str(exc))

        ttk.Button(right, text="Start Rental", command=start_rental).grid(row=2, column=0, columnspan=2, pady=10)
        ttk.Label(right, text="Amount Paid").grid(row=3, column=0, sticky="w")
        paid_entry = ttk.Entry(right, width=22)
        paid_entry.grid(row=3, column=1, pady=5)

        def end_rental():
            selected = tree.selection()
            if not selected:
                messagebox.showwarning("Rental", "Select an active rental.")
                return
            rental_id = int(tree.item(selected[0], "values")[0])
            if not paid_entry.get():
                messagebox.showwarning("Rental", "Enter the amount paid.")
                return
            try:
                result = self.db.end_rental(rental_id, paid_entry.get())
                refresh()
                paid_entry.delete(0, "end")
                self.show_receipt(
                    "COMPUTER RENTAL RECEIPT",
                    result["unit_number"],
                    result["minutes"],
                    result["fee"],
                    result["amount_paid"],
                    result["change"],
                    result["transaction_id"],
                )
            except Exception as exc:
                messagebox.showerror("End rental failed", str(exc))

        ttk.Button(right, text="End & Pay", command=end_rental).grid(row=4, column=0, columnspan=2, pady=5)
        refresh()
        self.rental_refresh = refresh

    def create_services_tab(self, notebook):
        tab = ttk.Frame(notebook, padding=15)
        notebook.add(tab, text="Printing / Scanning")
        form = ttk.Frame(tab)
        form.pack(anchor="n")
        ttk.Label(form, text="Customer").grid(row=0, column=0, sticky="w", pady=5)
        customer = ttk.Combobox(form, state="readonly", width=35)
        customer.grid(row=0, column=1, pady=5)
        ttk.Label(form, text="Service").grid(row=1, column=0, sticky="w", pady=5)
        service = ttk.Combobox(form, state="readonly", values=["Printing", "Scanning"], width=35)
        service.grid(row=1, column=1, pady=5)
        ttk.Label(form, text="Quantity / Pages").grid(row=2, column=0, sticky="w", pady=5)
        quantity = ttk.Entry(form, width=38)
        quantity.insert(0, "1")
        quantity.grid(row=2, column=1, pady=5)
        ttk.Label(form, text="Unit Price").grid(row=3, column=0, sticky="w", pady=5)
        price = ttk.Entry(form, width=38)
        price.insert(0, "5")
        price.grid(row=3, column=1, pady=5)
        ttk.Label(form, text="Amount Paid").grid(row=4, column=0, sticky="w", pady=5)
        paid = ttk.Entry(form, width=38)
        paid.grid(row=4, column=1, pady=5)

        def refresh_customers():
            customer["values"] = [
                f"{row['id']}: {row['name']}" for row in self.db.list_customers()
            ]

        def process():
            if not service.get():
                messagebox.showwarning("Service", "Select a service.")
                return
            if not paid.get():
                messagebox.showwarning("Service", "Enter the amount paid.")
                return
            customer_id = int(customer.get().split(":", 1)[0]) if customer.get() else None
            try:
                result = self.db.create_service_transaction(
                    customer_id, service.get(), quantity.get(), price.get(), paid.get()
                )
                paid.delete(0, "end")
                self.show_receipt(
                    f"{service.get().upper()} RECEIPT",
                    f"{quantity.get()} x PHP {float(price.get()):.2f}",
                    None,
                    result["total"],
                    result["amount_paid"],
                    result["change"],
                    result["transaction_id"],
                )
            except Exception as exc:
                messagebox.showerror("Service failed", str(exc))

        ttk.Button(form, text="Process Payment", command=process).grid(row=5, column=0, columnspan=2, pady=15)
        refresh_customers()

    def show_receipt(self, title, detail, minutes, total, paid, change, transaction_id):
        dialog = tk.Toplevel(self.root)
        dialog.title("Receipt")
        dialog.geometry("420x360")
        dialog.transient(self.root)
        ttk.Label(dialog, text=title, font=("Segoe UI", 13, "bold")).pack(pady=(15, 5))
        ttk.Label(dialog, text=f"Transaction #: {transaction_id}").pack(pady=3)
        if minutes is not None:
            ttk.Label(dialog, text=f"Unit: {detail}").pack(pady=3)
            ttk.Label(dialog, text=f"Duration: {minutes} minute(s)").pack(pady=3)
        else:
            ttk.Label(dialog, text=f"Details: {detail}").pack(pady=3)
        ttk.Separator(dialog).pack(fill="x", padx=30, pady=10)
        ttk.Label(dialog, text=f"Total: PHP {total:.2f}", font=("Segoe UI", 11)).pack(pady=3)
        ttk.Label(dialog, text=f"Amount Paid: PHP {paid:.2f}").pack(pady=3)
        ttk.Label(dialog, text=f"Change: PHP {change:.2f}").pack(pady=3)
        ttk.Label(dialog, text="Thank you!", font=("Segoe UI", 11, "italic")).pack(pady=15)

    def create_transactions_tab(self, notebook):
        tab = ttk.Frame(notebook, padding=10)
        notebook.add(tab, text="Transaction History")
        columns = ("id", "date", "type", "description", "customer", "amount", "paid", "change")
        tree = ttk.Treeview(tab, columns=columns, show="headings")
        widths = (50, 180, 100, 220, 150, 100, 100, 100)
        for column, width in zip(columns, widths):
            tree.heading(column, text=column.title())
            tree.column(column, width=width)
        tree.pack(fill="both", expand=True)

        def refresh():
            for item in tree.get_children():
                tree.delete(item)
            for row in self.db.list_transactions():
                tree.insert("", "end", values=(
                    row["id"], row["created_at"], row["transaction_type"],
                    row["description"], row["customer_name"] or "Walk-in",
                    f"{row['amount']:.2f}", f"{row['amount_paid']:.2f}", f"{row['change_due']:.2f}",
                ))

        ttk.Button(tab, text="Refresh", command=refresh).pack(anchor="e", pady=5)
        refresh()

    def create_reports_tab(self, notebook):
        tab = ttk.Frame(notebook, padding=10)
        notebook.add(tab, text="Reports")
        controls = ttk.Frame(tab)
        controls.pack(fill="x")
        ttk.Label(controls, text="Start Date (YYYY-MM-DD)").pack(side="left")
        start = ttk.Entry(controls, width=12)
        start.pack(side="left", padx=5)
        ttk.Label(controls, text="End Date (YYYY-MM-DD)").pack(side="left", padx=(10, 0))
        end = ttk.Entry(controls, width=12)
        end.pack(side="left", padx=5)

        sales_columns = ("type", "count", "sales")
        sales_tree = ttk.Treeview(tab, columns=sales_columns, show="headings", height=6)
        for column, width in zip(sales_columns, (200, 150, 180)):
            sales_tree.heading(column, text=column.title())
            sales_tree.column(column, width=width)
        sales_tree.pack(fill="x", pady=8)
        ttk.Label(tab, text="Computer Usage").pack(anchor="w")
        usage_columns = ("unit", "sessions", "income")
        usage_tree = ttk.Treeview(tab, columns=usage_columns, show="headings", height=10)
        for column, width in zip(usage_columns, (200, 150, 180)):
            usage_tree.heading(column, text=column.title())
            usage_tree.column(column, width=width)
        usage_tree.pack(fill="x", pady=5)

        def generate():
            try:
                for tree in (sales_tree, usage_tree):
                    for item in tree.get_children():
                        tree.delete(item)
                sales = self.db.sales_report(start.get().strip(), end.get().strip())
                for row in sales:
                    sales_tree.insert("", "end", values=(row["transaction_type"], row["transaction_count"], f"{row['total_sales']:.2f}"))
                usage = self.db.usage_report(start.get().strip(), end.get().strip())
                for row in usage:
                    usage_tree.insert("", "end", values=(row["unit_number"], row["session_count"] or 0, f"{row['rental_income'] or 0:.2f}"))
            except Exception as exc:
                messagebox.showerror("Report failed", str(exc))

        ttk.Button(controls, text="Generate", command=generate).pack(side="left", padx=5)

        def export_csv():
            path = filedialog.asksaveasfilename(
                defaultextension=".csv",
                filetypes=[("CSV files", "*.csv")],
                initialfile="comshop_report.csv",
            )
            if not path:
                return
            with open(path, "w", newline="", encoding="utf-8") as file:
                writer = csv.writer(file)
                writer.writerow(["Sales Report", start.get(), end.get()])
                writer.writerow(["Type", "Transactions", "Sales"])
                for item in sales_tree.get_children():
                    writer.writerow(sales_tree.item(item, "values"))
                writer.writerow([])
                writer.writerow(["Computer Usage"])
                writer.writerow(["Unit", "Sessions", "Income"])
                for item in usage_tree.get_children():
                    writer.writerow(usage_tree.item(item, "values"))
            messagebox.showinfo("Export Complete", f"Report exported to:\n{path}")

        ttk.Button(controls, text="Export CSV", command=export_csv).pack(side="right")
