import csv
import io
from datetime import date, timedelta

import streamlit as st

from streamlit_db import get_db

db = get_db()
st.title("Reports")

today = date.today()
period = st.segmented_control(
    "Reporting period", ["Daily", "Weekly", "Monthly", "Custom"],
    default="Monthly",
)
if period == "Daily":
    start_date = end_date = today
elif period == "Weekly":
    start_date, end_date = today - timedelta(days=today.weekday()), today
elif period == "Monthly":
    start_date, end_date = today.replace(day=1), today
else:
    left, right = st.columns(2)
    start_date = left.date_input("Start date", value=today.replace(day=1))
    end_date = right.date_input("End date", value=today)
st.caption(f"Period: {start_date:%b %d, %Y} - {end_date:%b %d, %Y}")

if start_date > end_date:
    st.error("Start date must be on or before the end date.")
    st.stop()

sales = db.sales_report(start_date.isoformat(), end_date.isoformat())
usage = db.usage_report(start_date.isoformat(), end_date.isoformat())
total_sales = sum(row["total_sales"] or 0 for row in sales)
total_transactions = sum(row["transaction_count"] for row in sales)
metrics = st.columns(2)
metrics[0].metric("Total sales", f"PHP {total_sales:,.2f}", border=True)
metrics[1].metric("Transactions", total_transactions, border=True)

st.subheader("Sales by type")
sales_rows = [
    {
        "Type": row["transaction_type"],
        "Transactions": row["transaction_count"],
        "Sales (PHP)": row["total_sales"] or 0,
    }
    for row in sales
]
st.dataframe(sales_rows, hide_index=True, alt="Sales summary grouped by transaction type")

st.subheader("Computer usage")
usage_rows = [
    {
        "Computer": row["unit_number"],
        "Sessions": row["session_count"] or 0,
        "Rental income (PHP)": row["rental_income"] or 0,
    }
    for row in usage
]
st.dataframe(usage_rows, hide_index=True, alt="Computer rental sessions and income")

output = io.StringIO()
writer = csv.writer(output)
writer.writerow(["Sales report", start_date.isoformat(), end_date.isoformat()])
writer.writerow(["Total sales (PHP)", f"{total_sales:.2f}"])
writer.writerow(["Total transactions", total_transactions])
writer.writerow([])
writer.writerow(["Type", "Transactions", "Sales (PHP)"])
for row in sales_rows:
    writer.writerow(row.values())
writer.writerow([])
writer.writerow(["Computer usage"])
writer.writerow(["Computer", "Sessions", "Rental income (PHP)"])
for row in usage_rows:
    writer.writerow(row.values())
st.download_button(
    "Download report as CSV",
    data=output.getvalue(),
    file_name=f"comshop_report_{start_date.isoformat()}_{end_date.isoformat()}.csv",
    mime="text/csv",
    icon=":material/download:",
)
