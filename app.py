"""Tkinter desktop interface for managing the computer shop."""

from datetime import datetime
import tkinter as tk
from tkinter import filedialog, messagebox, ttk


class ComShopApp:
    """Build the desktop screens and connect them to the shared database."""

    def __init__(self, root, db):
        root.title("Computer Shop Management System")
        root.geometry("1100x700")
        root.minsize(900, 600)

        self.root = root
        self.db = db
        self.current_user = None
        self.show_login()

    @staticmethod
    def clear_tree(tree):
        for item in tree.get_children():
            tree.delete(item)

    def clear(self):
        for widget in self.root.winfo_children():
            widget.destroy()

    def show_login(self):
        self.current_user = None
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
            if user["must_change_password"]:
                self.show_password_change(user, password.get())
            else:
                self.show_main(user)

        ttk.Button(frame, text="Login", command=login).grid(row=3, column=0, columnspan=2, pady=15)
        password.bind("<Return>", login)
        username.focus_set()

    def show_password_change(self, user, current_password):
        """Make a flagged user choose their own password before using the app."""
        self.clear()
        frame = ttk.Frame(self.root, padding=30)
        frame.place(relx=0.5, rely=0.5, anchor="center")
        ttk.Label(frame, text="Choose a new password", font=("Segoe UI", 16, "bold")).grid(
            row=0, column=0, columnspan=2, pady=(0, 6)
        )
        ttk.Label(
            frame, text="For security, replace the password you were given.",
        ).grid(row=1, column=0, columnspan=2, pady=(0, 16))
        ttk.Label(frame, text="New password").grid(row=2, column=0, sticky="w", pady=5)
        new = ttk.Entry(frame, width=30, show="*")
        new.grid(row=2, column=1, pady=5)
        ttk.Label(frame, text="Repeat new password").grid(row=3, column=0, sticky="w", pady=5)
        repeat = ttk.Entry(frame, width=30, show="*")
        repeat.grid(row=3, column=1, pady=5)

        def save(event=None):
            if new.get() != repeat.get():
                messagebox.showerror("Password", "The new passwords don't match.")
                return
            try:
                self.db.change_own_password(user["id"], current_password, new.get())
            except ValueError as exc:
                messagebox.showerror("Password", str(exc))
                return
            messagebox.showinfo("Password", "Password changed.")
            self.show_main(user)

        ttk.Button(frame, text="Save and continue", command=save).grid(
            row=4, column=0, columnspan=2, pady=15
        )
        ttk.Button(frame, text="Back to login", command=self.show_login).grid(
            row=5, column=0, columnspan=2
        )
        repeat.bind("<Return>", save)
        new.focus_set()

    def show_main(self, user):
        self.current_user = user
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
        # Staff get the front-desk tabs only, matching the web app's staff view.
        if user["role"] == "admin":
            self.create_customers_tab(notebook)
            self.create_units_tab(notebook)
        self.create_rental_tab(notebook)
        self.create_services_tab(notebook)
        if user["role"] == "admin":
            self.create_transactions_tab(notebook)
            self.create_reports_tab(notebook)

    def create_customers_tab(self, notebook):
        tab = ttk.Frame(notebook, padding=10)
        notebook.add(tab, text="Customers")
        search = ttk.Entry(tab)
        search.pack(side="top", fill="x")

        columns = ("id", "name", "contact", "address")
        tree = ttk.Treeview(tab, columns=columns, show="headings")
        for column, width in zip(columns, (50, 220, 180, 300)):
            tree.heading(column, text=column.title())
            tree.column(column, width=width)
        tree.pack(fill="both", expand=True, pady=8)
        controls = ttk.Frame(tab)
        controls.pack(fill="x")

        def refresh(event=None):
            self.clear_tree(tree)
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
            self.clear_tree(tree)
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
            ttk.Label(dialog, text="Status").grid(row=2, column=0, padx=10, pady=5)
            status_values = ["Occupied"] if row[2] == "Occupied" else ["Available", "Maintenance"]
            status = ttk.Combobox(dialog, state="readonly", values=status_values)
            status.grid(row=2, column=1, padx=10, pady=5)
            number.insert(0, row[1])
            rate.insert(0, row[3])
            status.set(row[2])

            def save():
                try:
                    status_to_save = None if row[2] == "Occupied" else status.get()
                    self.db.save_unit(
                        number.get(), rate.get(), int(row[0]), status_to_save
                    )
                    dialog.destroy()
                    refresh()
                except Exception as exc:
                    messagebox.showerror("Save failed", str(exc))

            ttk.Button(dialog, text="Save", command=save).grid(
                row=3, column=0, columnspan=2, pady=10
            )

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

        columns = ("id", "unit", "customer", "start", "rate", "minutes", "due_now")
        tree = ttk.Treeview(left, columns=columns, show="headings")
        for column, width in zip(columns, (40, 80, 150, 160, 70, 70, 90)):
            tree.heading(column, text=column.replace("_", " ").title())
            tree.column(column, width=width)
        tree.pack(fill="both", expand=True)

        ttk.Label(right, text="Available Unit").grid(row=0, column=0, sticky="w")
        unit_combo = ttk.Combobox(right, state="readonly", width=20)
        unit_combo.grid(row=0, column=1, pady=5)
        ttk.Label(right, text="Customer").grid(row=1, column=0, sticky="w")
        customer_combo = ttk.Combobox(right, state="readonly", width=20)
        customer_combo.grid(row=1, column=1, pady=5)

        def refresh():
            self.clear_tree(tree)
            for row in self.db.active_sessions():
                quote = self.db.rental_quote(row["id"])  # estimate at the saved rate
                tree.insert("", "end", values=(
                    row["id"], row["unit_number"], row["customer_name"] or "Walk-in",
                    row["start_time"][:16].replace("T", " "), f"{row['hourly_rate']:.2f}",
                    quote["minutes"], f"{quote['fee']:.2f}",
                ))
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
                result = self.db.end_rental(
                    rental_id, paid_entry.get(), self.current_user["id"]
                )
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
        ttk.Button(right, text="Refresh estimates", command=refresh).grid(row=5, column=0, columnspan=2, pady=5)
        refresh()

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
                    customer_id, service.get(), quantity.get(), price.get(), paid.get(),
                    self.current_user["id"],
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
        filters = ttk.Frame(tab)
        filters.pack(fill="x", pady=(0, 8))

        ttk.Label(filters, text="From (YYYY-MM-DD)").pack(side="left")
        start = ttk.Entry(filters, width=12)
        start.pack(side="left", padx=(4, 10))
        ttk.Label(filters, text="To").pack(side="left")
        end = ttk.Entry(filters, width=12)
        end.pack(side="left", padx=(4, 10))
        transaction_type = ttk.Combobox(
            filters, state="readonly", width=12,
            values=["All", "Rental", "Service"],
        )
        transaction_type.set("All")
        transaction_type.pack(side="left", padx=(0, 10))
        handlers = self.db.list_transaction_handlers()
        handler_options = ["All staff"] + [
            f"{row['id']}: {row['username']}" for row in handlers
        ]
        handler = ttk.Combobox(
            filters, state="readonly", width=20, values=handler_options
        )
        handler.set("All staff")
        handler.pack(side="left", padx=(0, 10))

        columns = (
            "id", "date", "type", "description", "customer", "handled_by",
            "amount", "paid", "change",
        )
        tree = ttk.Treeview(tab, columns=columns, show="headings")
        widths = (50, 160, 85, 210, 130, 115, 90, 90, 90)
        for column, width in zip(columns, widths):
            tree.heading(column, text=column.replace("_", " ").title())
            tree.column(column, width=width)
        tree.pack(fill="both", expand=True)

        def refresh():
            self.clear_tree(tree)
            start_date = start.get().strip() or None
            end_date = end.get().strip() or None
            try:
                if start_date:
                    datetime.strptime(start_date, "%Y-%m-%d")
                if end_date:
                    datetime.strptime(end_date, "%Y-%m-%d")
                if start_date and end_date and start_date > end_date:
                    raise ValueError("Start date must be on or before end date.")
                handler_id = (
                    int(handler.get().split(":", 1)[0])
                    if handler.get() != "All staff" else None
                )
                rows = self.db.list_transactions(
                    limit=1000,
                    start_date=start_date,
                    end_date=end_date,
                    transaction_type=(
                        None if transaction_type.get() == "All"
                        else transaction_type.get()
                    ),
                    handled_by_user_id=handler_id,
                )
            except ValueError as exc:
                messagebox.showerror("Invalid filter", str(exc))
                return
            for row in rows:
                tree.insert("", "end", values=(
                    row["id"], row["created_at"], row["transaction_type"],
                    ("[VOIDED] " if row["voided_at"] else "") + row["description"],
                    row["customer_name"] or "Walk-in",
                    row["handled_by_username"] or "Not recorded",
                    f"{row['amount']:.2f}", f"{row['amount_paid']:.2f}",
                    f"{row['change_due']:.2f}",
                ))

        ttk.Button(filters, text="Apply filters", command=refresh).pack(side="left")
        refresh()

    def create_reports_tab(self, notebook):
        tab = ttk.Frame(notebook, padding=10)
        notebook.add(tab, text="Reports")
        controls = ttk.Frame(tab)
        controls.pack(fill="x")
        ttk.Label(controls, text="Start Date (YYYY-MM-DD)").pack(side="left")
        start = ttk.Entry(controls, width=12)
        start.pack(side="left", padx=5)
        ttk.Label(controls, text="End Date").pack(side="left", padx=(10, 0))
        end = ttk.Entry(controls, width=12)
        end.pack(side="left", padx=5)
        transaction_type = ttk.Combobox(
            controls, state="readonly", width=11,
            values=["All", "Rental", "Service"],
        )
        transaction_type.set("All")
        transaction_type.pack(side="left", padx=5)
        handlers = self.db.list_transaction_handlers()
        handler_options = ["All staff"] + [
            f"{row['id']}: {row['username']}" for row in handlers
        ]
        handler = ttk.Combobox(
            controls, state="readonly", width=18, values=handler_options
        )
        handler.set("All staff")
        handler.pack(side="left", padx=5)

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

        def selected_handler_id():
            return (
                int(handler.get().split(":", 1)[0])
                if handler.get() != "All staff" else None
            )

        def generate():
            try:
                start_date = start.get().strip()
                end_date = end.get().strip()
                datetime.strptime(start_date, "%Y-%m-%d")
                datetime.strptime(end_date, "%Y-%m-%d")
                if start_date > end_date:
                    raise ValueError("Start date must be on or before end date.")
                for tree in (sales_tree, usage_tree):
                    self.clear_tree(tree)
                type_filter = (
                    None if transaction_type.get() == "All"
                    else transaction_type.get()
                )
                handler_id = selected_handler_id()
                sales = self.db.sales_report(
                    start_date, end_date, type_filter, handler_id
                )
                for row in sales:
                    sales_tree.insert("", "end", values=(
                        row["transaction_type"], row["transaction_count"],
                        f"{row['total_sales'] or 0:.2f}",
                    ))
                usage = self.db.usage_report(start_date, end_date, handler_id)
                for row in usage:
                    usage_tree.insert("", "end", values=(
                        row["unit_number"], row["session_count"] or 0,
                        f"{row['rental_income'] or 0:.2f}",
                    ))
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
            try:
                start_date, end_date = start.get().strip(), end.get().strip()
                datetime.strptime(start_date, "%Y-%m-%d")
                datetime.strptime(end_date, "%Y-%m-%d")
                type_filter = None if transaction_type.get() == "All" else transaction_type.get()
                report = self.db.report_csv(
                    start_date, end_date, type_filter, selected_handler_id(), handler.get(),
                )
            except ValueError as exc:
                messagebox.showerror("Export failed", f"Enter valid dates first. ({exc})")
                return
            with open(path, "w", newline="", encoding="utf-8") as file:
                file.write(report)
            messagebox.showinfo("Export Complete", f"Report exported to: {path}")

        ttk.Button(controls, text="Export CSV", command=export_csv).pack(side="right")
