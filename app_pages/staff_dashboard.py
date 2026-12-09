"""Staff dashboard: today's work at a glance and shortcuts to front-desk tasks."""

from datetime import date

import pandas as pd
import streamlit as st

import ui
from streamlit_db import get_db

db = get_db()
today = date.today()
user = ui.current_user()

units = db.list_units()
active = db.active_sessions()
my_sales = db.sales_report(today, today, handled_by_user_id=user.get("id"))
available = sum(unit["status"] == "Available" for unit in units)

ui.page_header("Dashboard", "Your shift at a glance and quick access to daily tasks.")

ui.stat_cards([
    (":material/payments:", "My sales today", ui.money(sum(r["total_sales"] or 0 for r in my_sales))),
    (":material/receipt:", "My transactions today", f"{sum(r['transaction_count'] for r in my_sales)}"),
    (":material/timer:", "Active rentals", f"{len(active)}"),
    (":material/computer:", "Available computers", f"{available} of {len(units)}"),
])

with st.container(horizontal=True, gap="small"):
    st.page_link("app_pages/rentals.py", label="Start or end a rental", icon=":material/timer:")
    st.page_link("app_pages/services.py", label="Record printing or scanning", icon=":material/print:")

left, right = st.columns([1.4, 1], gap="medium")

with left, ui.panel("Active rentals", ":material/timer:"):
    if active:
        st.dataframe(
            pd.DataFrame([{
                "Computer": row["unit_number"],
                "Customer": row["customer_name"] or "Walk-in",
                "Started": ui.format_datetime(row["start_time"]),
                "Time used": ui.format_minutes(ui.minutes_since(row["start_time"])),
                "Running total": ui.money(db.rental_quote(row["id"])["fee"]),
            } for row in active]),
            hide_index=True, width="stretch",
        )
    else:
        st.caption("No computers are being rented right now.")

with right, ui.panel("Computers", ":material/computer:"):
    with st.container(horizontal=True, gap="small"):
        for unit in units:
            label, color, icon = ui.UNIT_STATUS_STYLE.get(unit["status"], (unit["status"], "gray", None))
            st.badge(unit["unit_number"], color=color, icon=icon, help=label)
    st.caption("Green: available · Blue: in use · Red: maintenance")
