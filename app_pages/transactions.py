"""Transactions: filter payment history and open any receipt."""

from datetime import date

import pandas as pd
import streamlit as st

import ui
from streamlit_db import get_db

db = get_db()
today = date.today()
user = ui.current_user()


@st.dialog("Void transaction")
def void_dialog(transaction_id):
    st.write(f"Void receipt **#{transaction_id}**? It stays in the history, marked as "
             "voided, but no longer counts in sales or reports. This can't be undone.")
    reason = st.text_input("Reason *", placeholder="e.g. Wrong amount entered")
    cancel, confirm = st.columns(2)
    if cancel.button("Cancel", width="stretch"):
        st.rerun()
    if confirm.button("Void transaction", type="primary", width="stretch"):
        try:
            db.void_transaction(transaction_id, reason, user.get("id"))
        except ValueError as exc:
            st.error(str(exc))
            return
        ui.flash(f"Receipt #{transaction_id} voided.")
        st.rerun()


ui.page_header("Transactions", "Search payment history and open any receipt.")

handlers = {row["id"]: row["username"] for row in db.list_transaction_handlers()}
with st.container(border=True, key="panel_transaction_filters"):
    start_column, end_column, type_column, staff_column = st.columns(4)
    start_date = start_column.date_input("From", value=today.replace(day=1), format="MM/DD/YYYY")
    end_date = end_column.date_input("To", value=today, format="MM/DD/YYYY")
    kind = type_column.selectbox("Type", ["All types", "Rental", "Service"])
    handler_id = staff_column.selectbox(
        "Handled by", [None, *handlers], format_func=lambda uid: handlers.get(uid, "All staff"),
    )

if start_date > end_date:
    st.error("The From date must be on or before the To date.", icon=":material/error:")
    st.stop()

transactions = db.list_transactions(
    limit=1000, start_date=start_date, end_date=end_date,
    transaction_type=None if kind == "All types" else kind, handled_by_user_id=handler_id,
)
counted = [row for row in transactions if not row["voided_at"]]  # voided ones don't count
total = sum(row["amount"] for row in counted)
ui.stat_cards([
    (":material/receipt_long:", "Transactions", f"{len(counted):,}"),
    (":material/payments:", "Total sales", ui.money(total)),
    (":material/calculate:", "Average sale", ui.money(total / len(counted) if counted else 0)),
])

list_column, receipt_column = st.columns([1.8, 1], gap="medium")

selected_id = None
with list_column, ui.panel("Payment history", ":material/list_alt:", "Click a row to see its receipt."):
    if transactions:
        table = st.dataframe(
            pd.DataFrame([{
                "Receipt": f"#{row['id']}",
                "Status": "Voided" if row["voided_at"] else "Paid",
                "When": ui.format_datetime(row["created_at"]),
                "Description": row["description"],
                "Customer": row["customer_name"] or "Walk-in",
                "Total": ui.money(row["amount"]),
            } for row in transactions]),
            hide_index=True, width="stretch",
            on_select="rerun", selection_mode="single-row",
            key=f"transactions_{start_date}_{end_date}_{kind}_{handler_id}",
        )
        if table.selection.rows:
            selected_id = transactions[table.selection.rows[0]]["id"]
        if voided := len(transactions) - len(counted):
            st.caption(f"{voided} voided transaction(s) shown but not counted in the totals.")
    else:
        st.info("No transactions match these filters.", icon=":material/search_off:")

with receipt_column:
    if selected_id is None:
        with ui.panel("Receipt", ":material/receipt:"):
            st.caption("Select a transaction in the list to see its receipt here.")
    else:
        receipt = db.get_transaction(selected_id)
        lines = [
            ("Date", ui.format_datetime(receipt["created_at"])),
            ("Customer", receipt["customer_name"] or "Walk-in"),
            ("Handled by", receipt["handled_by_username"] or "—"),
        ]
        for item in db.transaction_items(selected_id):
            lines.append((f"{item['item_type']} × {item['quantity']}", ui.money(item["line_total"])))
        lines += [
            ("Total", f"**{ui.money(receipt['amount'])}**"),
            ("Paid", ui.money(receipt["amount_paid"])),
            ("Change", ui.money(receipt["change_due"])),
        ]
        if receipt["voided_at"]:
            lines += [
                ("Status", ":red-badge[:material/block: Voided]"),
                ("Voided", f"{ui.format_datetime(receipt['voided_at'])} by "
                           f"{receipt['voided_by_username'] or '—'}"),
                ("Reason", receipt["void_reason"]),
            ]
        ui.receipt_card(f"Receipt #{receipt['id']}", lines)
        if not receipt["voided_at"] and user.get("role") == "admin":
            if st.button("Void transaction", icon=":material/block:", width="stretch"):
                void_dialog(receipt["id"])
