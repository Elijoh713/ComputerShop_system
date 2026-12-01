import sqlite3

import streamlit as st

from streamlit_db import get_db

db = get_db()
customers = db.list_customers()
st.title("Printing and scanning")
st.caption("Record a service, collect payment, and generate a transaction receipt.")

customer_options = [None] + [row["id"] for row in customers]
with st.form("service_form"):
    customer_id = st.selectbox(
        "Customer",
        customer_options,
        format_func=lambda value: "Walk-in" if value is None else next(
            row["name"] for row in customers if row["id"] == value
        ),
    )
    service_type = st.selectbox("Service", ["Printing", "Scanning"])
    quantity = st.number_input("Quantity / pages", min_value=1, value=1, step=1)
    unit_price = st.number_input("Price per unit (PHP)", min_value=0.0, value=5.0, step=1.0)
    amount_paid = st.number_input("Amount paid (PHP)", min_value=0.0, value=5.0, step=10.0)
    submitted = st.form_submit_button("Process payment", type="primary")

if submitted:
    try:
        receipt = db.create_service_transaction(
            customer_id, service_type, quantity, unit_price, amount_paid
        )
        st.session_state["last_service_receipt"] = {
            **receipt,
            "service_type": service_type,
            "quantity": quantity,
            "unit_price": unit_price,
        }
        st.success(
            f"Payment recorded. Total: PHP {receipt['total']:.2f}; "
            f"change: PHP {receipt['change']:.2f}."
        )
        st.rerun()
    except (ValueError, sqlite3.Error) as exc:
        st.error(f"Could not process payment: {exc}")

receipt = st.session_state.get("last_service_receipt")
if receipt:
    with st.container(border=True):
        st.subheader("Last service receipt")
        st.write(f"Transaction: #{receipt['transaction_id']}")
        st.write(f"Service: {receipt['service_type']}")
        st.write(
            f"Quantity: {receipt['quantity']} x PHP {receipt['unit_price']:.2f}"
        )
        st.write(f"Total: PHP {receipt['total']:.2f}")
        st.write(f"Paid: PHP {receipt['amount_paid']:.2f}")
        st.write(f"Change: PHP {receipt['change']:.2f}")
