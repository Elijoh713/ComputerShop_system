"""Admin dashboard: today's numbers, the past week, and what's happening now."""

from datetime import date, timedelta

import pandas as pd
import streamlit as st

import ui
from streamlit_db import get_db

db = get_db()
today = date.today()
week = [today - timedelta(days=offset) for offset in range(6, -1, -1)]

units = db.list_units()
active = db.active_sessions()
sales_today = sum(row["total_sales"] or 0 for row in db.sales_report(today, today))
status_counts = {status: 0 for status in ui.UNIT_STATUS_STYLE}
for unit in units:
    status_counts[unit["status"]] = status_counts.get(unit["status"], 0) + 1

ui.page_header("Dashboard", "A quick look at today's sales, rentals, and computers.")

ui.stat_cards([
    (":material/payments:", "Sales today", ui.money(sales_today)),
    (":material/timer:", "Active rentals", f"{len(active)}"),
    (":material/computer:", "Available computers", f"{status_counts['Available']} of {len(units)}"),
    (":material/group:", "Customers", f"{len(db.list_customers()):,}"),
])

# Two independent columns, so a short card never leaves a gap under it.
left_column, right_column = st.columns([1.6, 1], gap="medium")

with left_column:
    with ui.panel("Last 7 days", ":material/bar_chart:"):
        measure = st.segmented_control(
            "Show", ["Sales", "Rentals"], default="Sales", required=True,
            key="home_chart_measure", label_visibility="collapsed",
        )
        if measure == "Sales":
            per_day = db.sales_per_day(week[0], today)
            y_label = "Sales (₱)"
        else:
            per_day = db.rentals_per_day(week[0], today)
            y_label = "Rentals"
        chart_data = pd.DataFrame({
            "Day": [day.strftime("%a") for day in week],
            y_label: [per_day.get(day.isoformat(), 0) for day in week],
        })
        ui.bar_chart(chart_data, "Day", y_label, money=measure == "Sales")

    with ui.panel("Active rentals", ":material/timer:"):
        if active:
            st.dataframe(
                pd.DataFrame([{
                    "Computer": row["unit_number"],
                    "Customer": row["customer_name"] or "Walk-in",
                    "Time used": ui.format_minutes(ui.minutes_since(row["start_time"])),
                    "Running total": ui.money(db.rental_quote(row["id"])["fee"]),
                } for row in active]),
                hide_index=True, width="stretch",
            )
        else:
            st.caption("No computers are being rented right now.")
        st.page_link("app_pages/rentals.py", label="Go to rentals", icon=":material/arrow_forward:")

with right_column:
    with ui.panel("Computer status", ":material/computer:"):
        for status, count in status_counts.items():
            badge_column, count_column = st.columns([2, 1], vertical_alignment="center")
            with badge_column:
                ui.unit_status_badge(status)
            count_column.markdown(f"**{count}** of {len(units)}", text_alignment="right")
        st.page_link("app_pages/units.py", label="Manage computers", icon=":material/arrow_forward:")

    with ui.panel("Latest payments", ":material/receipt_long:"):
        recent = db.list_transactions(limit=6)
        if recent:
            st.dataframe(
                pd.DataFrame([{
                    "When": ui.format_datetime(row["created_at"], short=True),
                    "Customer": row["customer_name"] or "Walk-in",
                    "Total": ui.money(row["amount"]),
                } for row in recent]),
                hide_index=True, width="stretch",
            )
        else:
            st.caption("No payments have been recorded yet.")
        st.page_link("app_pages/transactions.py", label="All transactions",
                     icon=":material/arrow_forward:")
