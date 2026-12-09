"""Printing and scanning: record a job, take payment, and see recent jobs."""

import pandas as pd
import streamlit as st

import ui
from database import SERVICE_TYPES
from streamlit_db import get_db

db = get_db()
user = ui.current_user()
form = st.session_state  # the fields below store their values here


def record_service():
    """Save the job typed into the fields, then reset them for the next customer."""
    try:
        receipt = db.create_service_transaction(
            form["service_customer"], form["service_type"], form["service_quantity"],
            form["service_price"], form["service_paid"], user.get("id"),
        )
    except ValueError as exc:
        form["service_error"] = str(exc)
        return
    form["last_service_receipt"] = {
        **receipt,
        "service_type": form["service_type"],
        "quantity": form["service_quantity"],
        "unit_price": form["service_price"],
    }
    ui.flash(f"Payment recorded. Change: {ui.money(receipt['change'])}")
    form["service_quantity"] = 1
    form["service_paid"] = 0.0


ui.page_header("Printing and scanning", "Record print and scan jobs and collect payment.")

counts = db.service_counts()
ui.stat_cards([
    (":material/receipt:", "Jobs today", f"{sum(counts.values())}"),
    (":material/print:", "Print jobs today", f"{counts.get('Printing', 0)}"),
    (":material/scanner:", "Scan jobs today", f"{counts.get('Scanning', 0)}"),
])

form_column, history_column = st.columns([1, 1.5], gap="medium")

with form_column:
    with ui.panel("New job", ":material/add_task:"):
        ui.customer_select("Customer", db.list_customers(), "service_customer")
        st.segmented_control("Service", SERVICE_TYPES, default=SERVICE_TYPES[0],
                             required=True, key="service_type", width="stretch")
        quantity_column, price_column = st.columns(2)
        quantity = quantity_column.number_input("Pages / quantity", min_value=1, value=1, step=1,
                                                key="service_quantity")
        price = price_column.number_input("Price each (₱)", min_value=0.0, value=5.0, step=1.0,
                                          format="%.2f", key="service_price")
        total = round(quantity * price, 2)
        st.metric("Amount due", ui.money(total), border=True)
        paid = st.number_input("Amount paid (₱)", min_value=0.0, value=0.0, step=10.0,
                               format="%.2f", key="service_paid")
        if paid >= total:
            st.caption(f"Change to give: **{ui.money(paid - total)}**")
        else:
            st.caption(f"Waiting for payment · short by {ui.money(total - paid)}")
        st.button("Record payment", type="primary", width="stretch", icon=":material/check:",
                  disabled=paid < total, on_click=record_service)
        if error := form.pop("service_error", None):
            st.error(error)

    if receipt := form.get("last_service_receipt"):
        ui.receipt_card(f"Receipt #{receipt['transaction_id']}", [
            ("Service", f"{receipt['service_type']} × {receipt['quantity']}"),
            ("Price each", ui.money(receipt["unit_price"])),
            ("Total", f"**{ui.money(receipt['total'])}**"),
            ("Paid", ui.money(receipt["amount_paid"])),
            ("Change", ui.money(receipt["change"])),
        ])

with history_column, ui.panel("Recent jobs", ":material/history:"):
    recent = db.list_transactions(limit=10, transaction_type="Service")
    if recent:
        st.dataframe(
            pd.DataFrame([{
                "Receipt": f"#{row['id']}",
                "When": ui.format_datetime(row["created_at"]),
                "Customer": row["customer_name"] or "Walk-in",
                "Job": row["description"].replace(" service - ", " · "),
                "Total": ui.money(row["amount"]),
            } for row in recent]),
            hide_index=True, width="stretch",
        )
    else:
        st.caption("No print or scan jobs recorded yet.")
