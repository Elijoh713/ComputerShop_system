from datetime import date

import streamlit as st

from streamlit_db import get_db

db = get_db()
today = date.today().isoformat()
customers = db.list_customers()
units = db.list_units()
active_rentals = db.active_sessions()
sales = db.sales_report(today, today)
sales_today = sum(row["total_sales"] or 0 for row in sales)
available_units = sum(row["status"] == "Available" for row in units)

st.title("Overview")
st.caption("A quick look at today's shop activity.")
cols = st.columns(4)
cols[0].metric("Customers", len(customers), border=True)
cols[1].metric("Available computers", available_units, border=True)
cols[2].metric("Active rentals", len(active_rentals), border=True)
cols[3].metric("Sales today", f"PHP {sales_today:,.2f}", border=True)

st.subheader("Active rentals")
if active_rentals:
    st.dataframe(
        [
            {
                "Computer": row["unit_number"],
                "Customer": row["customer_name"] or "Walk-in",
                "Started": row["start_time"].replace("T", " "),
                "Hourly rate": row["hourly_rate"],
            }
            for row in active_rentals
        ],
        hide_index=True,
        alt="Currently active computer rentals",
    )
else:
    st.info("There are no active rentals.")

st.subheader("Computer availability")
st.dataframe(
    [
        {
            "Computer": row["unit_number"],
            "Status": row["status"],
            "Hourly rate": row["hourly_rate"],
        }
        for row in units
    ],
    hide_index=True,
    alt="Computer availability and hourly rates",
)
