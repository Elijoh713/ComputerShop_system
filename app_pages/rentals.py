"""Rentals: start a computer session, watch active ones, and take payment."""

from datetime import date, datetime

import streamlit as st

import ui
from streamlit_db import get_db

db = get_db()
user = ui.current_user()
today = date.today()


@st.dialog("End rental and take payment")
def checkout(rental, billed_at):
    """The bill is locked at ``billed_at`` (when this window opened)."""
    quote = db.rental_quote(rental["id"], billed_at)
    st.markdown(f"**{rental['unit_number']}** · {rental['customer_name'] or 'Walk-in customer'}")
    locked_time = ui.format_datetime(billed_at.isoformat()).split(" · ")[1]
    st.caption(f":material/lock_clock: Bill locked at {locked_time}. "
               "Time after this isn't charged.")
    time_column, total_column = st.columns(2)
    time_column.metric("Time used", ui.format_minutes(quote["minutes"]), border=True)
    total_column.metric("Amount due", ui.money(quote["fee"]), border=True)
    paid = st.number_input("Amount paid (₱)", min_value=0.0, value=float(quote["fee"]),
                           step=10.0, format="%.2f")
    if paid >= quote["fee"]:
        st.caption(f"Change to give: **{ui.money(paid - quote['fee'])}**")
    else:
        st.caption(f":red[Short by {ui.money(quote['fee'] - paid)}]")
    if st.button("Confirm payment", type="primary", width="stretch", icon=":material/check:"):
        try:
            receipt = db.end_rental(rental["id"], paid, user.get("id"), billed_at=billed_at)
        except ValueError as exc:
            st.error(str(exc))
            return
        st.session_state["last_rental_receipt"] = receipt
        ui.flash(f"{receipt['unit_number']} is free again. Change: {ui.money(receipt['change'])}")
        st.rerun()


ui.page_header("Rentals", "Start computer sessions, track time, and settle payments.")

available = [unit for unit in db.list_units() if unit["status"] == "Available"]
rental_sales = db.sales_report(today, today, transaction_type="Rental")
ui.stat_cards([
    (":material/timer:", "Active rentals", f"{len(db.active_sessions())}"),
    (":material/check_circle:", "Available computers", f"{len(available)}"),
    (":material/payments:", "Rental sales today",
     ui.money(sum(row["total_sales"] or 0 for row in rental_sales))),
])

start_column, active_column = st.columns([1, 1.6], gap="medium")

with start_column:
    with ui.panel("Start a rental", ":material/play_circle:"):
        if available:
            units_by_id = {unit["id"]: unit for unit in available}
            with st.form("start_rental", border=False):
                unit_id = st.selectbox(
                    "Computer", list(units_by_id),
                    format_func=lambda uid: f"{units_by_id[uid]['unit_number']} · "
                                            f"{ui.money(units_by_id[uid]['hourly_rate'])}/hour",
                )
                customer_id = ui.customer_select("Customer", db.list_customers(), "rental_customer")
                started = st.form_submit_button("Start rental", type="primary", width="stretch",
                                                icon=":material/play_arrow:")
            if started:
                try:
                    db.start_rental(unit_id, customer_id)
                    ui.flash(f"Rental started on {units_by_id[unit_id]['unit_number']}.")
                    st.rerun()
                except ValueError as exc:
                    st.error(str(exc))
        else:
            st.info("All computers are in use or under maintenance.", icon=":material/info:")

    if receipt := st.session_state.get("last_rental_receipt"):
        ui.receipt_card(f"Receipt #{receipt['transaction_id']}", [
            ("Computer", receipt["unit_number"]),
            ("Time used", ui.format_minutes(receipt["minutes"])),
            ("Total", f"**{ui.money(receipt['fee'])}**"),
            ("Paid", ui.money(receipt["amount_paid"])),
            ("Change", ui.money(receipt["change"])),
        ])


@st.fragment(run_every="60s")
def active_rentals():
    """List running rentals; refreshes every minute so totals stay current."""
    active = db.active_sessions()
    with ui.panel("Active rentals", ":material/timer:", "Totals update every minute."):
        if not active:
            st.info("No computers are being rented right now.", icon=":material/info:")
        for rental in active:
            quote = db.rental_quote(rental["id"])
            with st.container(border=True):
                info, total, action = st.columns([2, 1.2, 1.4], vertical_alignment="center")
                info.markdown(f"**{rental['unit_number']}** · {rental['customer_name'] or 'Walk-in'}")
                info.caption(f"Started {ui.format_datetime(rental['start_time'])} · "
                             f"{ui.money(rental['hourly_rate'])}/hour")
                total.markdown(f"**{ui.money(quote['fee'])}**")
                total.caption(ui.format_minutes(quote["minutes"]))
                if action.button("End & pay", key=f"end_rental_{rental['id']}", type="primary",
                                 width="stretch"):
                    checkout(dict(rental), datetime.now())


with active_column:
    active_rentals()
