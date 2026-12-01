import sqlite3

import streamlit as st

from streamlit_db import get_db

db = get_db()
units = db.list_units()
customers = db.list_customers()
active = db.active_sessions()
st.title("Rentals")

st.subheader("Start a rental")
available = [row for row in units if row["status"] == "Available"]
if available:
    with st.form("start_rental_form"):
        selected_unit = st.selectbox(
            "Available computer",
            [row["id"] for row in available],
            format_func=lambda unit_id: next(
                f"{row['unit_number']} - PHP {row['hourly_rate']:.2f}/hour"
                for row in available
                if row["id"] == unit_id
            ),
        )
        customer_options = [None] + [row["id"] for row in customers]
        selected_customer = st.selectbox(
            "Customer",
            customer_options,
            format_func=lambda customer_id: "Walk-in" if customer_id is None else next(
                row["name"] for row in customers if row["id"] == customer_id
            ),
        )
        start_submitted = st.form_submit_button("Start rental", type="primary")
    if start_submitted:
        try:
            db.start_rental(selected_unit, selected_customer)
            st.success("Rental started.")
            st.rerun()
        except (ValueError, sqlite3.Error) as exc:
            st.error(f"Could not start rental: {exc}")
else:
    st.info("No computer units are currently available.")

st.subheader("Active rentals")
if active:
    st.dataframe(
        [
            {
                "ID": row["id"],
                "Computer": row["unit_number"],
                "Customer": row["customer_name"] or "Walk-in",
                "Started": row["start_time"].replace("T", " "),
                "Hourly rate": row["hourly_rate"],
            }
            for row in active
        ],
        hide_index=True,
        alt="Active computer rentals",
    )
    selected_rental_id = st.selectbox(
        "Rental to settle",
        [row["id"] for row in active],
        format_func=lambda rental_id: next(
            f"{row['unit_number']} - {row['customer_name'] or 'Walk-in'}"
            for row in active
            if row["id"] == rental_id
        ),
    )
    quote = db.rental_quote(selected_rental_id)
    st.caption(
        f"Current estimate: {quote['minutes']} minute(s), "
        f"PHP {quote['fee']:.2f}. The final amount is calculated when you settle."
    )
    with st.form("end_rental_form"):
        amount_paid = st.number_input(
            "Amount paid (PHP)", min_value=0.0, value=float(quote["fee"]), step=10.0
        )
        end_submitted = st.form_submit_button("End rental and take payment")
    if end_submitted:
        try:
            receipt = db.end_rental(selected_rental_id, amount_paid)
            st.session_state["last_rental_receipt"] = receipt
            st.success(
                f"Rental settled. Total: PHP {receipt['fee']:.2f}; "
                f"change: PHP {receipt['change']:.2f}."
            )
            st.rerun()
        except (ValueError, sqlite3.Error) as exc:
            st.error(f"Could not settle rental: {exc}")
else:
    st.info("There are no active rentals.")

receipt = st.session_state.get("last_rental_receipt")
if receipt:
    with st.container(border=True):
        st.subheader("Last rental receipt")
        st.write(f"Transaction: #{receipt['transaction_id']}")
        st.write(f"Computer: {receipt['unit_number']}")
        st.write(f"Duration: {receipt['minutes']} minute(s)")
        st.write(f"Total: PHP {receipt['fee']:.2f}")
        st.write(f"Paid: PHP {receipt['amount_paid']:.2f}")
        st.write(f"Change: PHP {receipt['change']:.2f}")
