"""Reports: sales and computer usage for any period, with CSV export."""

from datetime import date, timedelta

import pandas as pd
import streamlit as st

import ui
from streamlit_db import get_db

db = get_db()
today = date.today()

ui.page_header("Reports", "Sales and computer usage for any period, ready to download.")

handlers = {row["id"]: row["username"] for row in db.list_transaction_handlers()}
with st.container(border=True, key="panel_report_filters"):
    period = st.segmented_control(
        "Period", ["Today", "This week", "This month", "Custom"], default="This month",
        required=True,
    )
    if period == "Today":
        start_date = end_date = today
    elif period == "This week":
        start_date, end_date = today - timedelta(days=today.weekday()), today
    elif period == "This month":
        start_date, end_date = today.replace(day=1), today
    else:
        start_column, end_column = st.columns(2)
        start_date = start_column.date_input("From", value=today.replace(day=1), format="MM/DD/YYYY")
        end_date = end_column.date_input("To", value=today, format="MM/DD/YYYY")
    type_column, staff_column = st.columns(2)
    kind = type_column.selectbox("Type", ["All types", "Rental", "Service"])
    handler_id = staff_column.selectbox(
        "Handled by", [None, *handlers], format_func=lambda uid: handlers.get(uid, "All staff"),
    )

if start_date > end_date:
    st.error("The From date must be on or before the To date.", icon=":material/error:")
    st.stop()

transaction_type = None if kind == "All types" else kind
sales = db.sales_report(start_date, end_date, transaction_type, handler_id)
usage = db.usage_report(start_date, end_date, handler_id) if kind != "Service" else []
total_sales = sum(row["total_sales"] or 0 for row in sales)
total_transactions = sum(row["transaction_count"] for row in sales)
total_sessions = sum(row["session_count"] for row in usage)

st.caption(f"{start_date:%b %d, %Y} – {end_date:%b %d, %Y} · {kind} · {handlers.get(handler_id, 'All staff')}")
ui.stat_cards([
    (":material/payments:", "Total sales", ui.money(total_sales)),
    (":material/receipt_long:", "Transactions", f"{total_transactions:,}"),
    (":material/computer:", "Rental sessions", f"{total_sessions:,}"),
])

if start_date != end_date:
    with ui.panel("Sales per day", ":material/bar_chart:"):
        per_day = db.sales_per_day(start_date, end_date, transaction_type, handler_id)
        days = [start_date + timedelta(days=n) for n in range((end_date - start_date).days + 1)]
        chart_data = pd.DataFrame({
            "Day": [day.strftime("%b %d") for day in days],
            "Sales (₱)": [per_day.get(day.isoformat(), 0) for day in days],
        })
        ui.bar_chart(chart_data, "Day", "Sales (₱)", money=True, height=260)

sales_column, usage_column = st.columns(2, gap="medium")

with sales_column, ui.panel("Sales by type", ":material/category:"):
    if sales:
        st.dataframe(
            pd.DataFrame([{
                "Type": row["transaction_type"],
                "Transactions": row["transaction_count"],
                "Sales": ui.money(row["total_sales"]),
            } for row in sales]),
            hide_index=True, width="stretch",
        )
    else:
        st.caption("No sales in this period.")

with usage_column, ui.panel("Computer usage", ":material/computer:"):
    if kind == "Service":
        st.caption("Computer usage is shown for rental reports only.")
    else:
        st.dataframe(
            pd.DataFrame([{
                "Computer": row["unit_number"],
                "Sessions": row["session_count"],
                "Rental income": ui.money(row["rental_income"]),
            } for row in usage]),
            hide_index=True, width="stretch",
        )

st.download_button(
    "Download report (CSV)", mime="text/csv",
    data=db.report_csv(start_date, end_date, transaction_type, handler_id,
                       handlers.get(handler_id, "All staff")),
    file_name=f"comshop_report_{start_date}_{end_date}.csv",
    icon=":material/download:", type="primary",
)
