"""Customers: search the directory, add new customers, edit or delete one."""

import pandas as pd
import streamlit as st

import ui
from streamlit_db import get_db

db = get_db()
all_customers = db.list_customers()
stats = db.customer_stats()


def refresh_list():
    """Clear the table selection after a change, since row positions may shift."""
    st.session_state["customer_list_version"] = st.session_state.get("customer_list_version", 0) + 1


def delete_customer(customer_id):
    db.delete_customer(customer_id)
    refresh_list()


ui.page_header("Customers", "Keep customer contact details up to date.")

ui.stat_cards([
    (":material/group:", "Total customers", f"{len(all_customers):,}"),
    (":material/person_add:", "New today", f"{stats['new_today']}"),
    (":material/timer:", "Renting right now", f"{stats['renting_now']}"),
])

list_column, form_column = st.columns([1.6, 1], gap="medium")

with list_column, ui.panel("Customer list", ":material/contacts:", "Click a row to edit that customer."):
    query = st.text_input(
        "Search", placeholder="Search by name, contact number, or address",
        icon=":material/search:", label_visibility="collapsed", key="customer_search",
        type="search", live=True,  # filter as you type, no Enter needed
    ).strip()
    customers = db.list_customers(query)
    selected = None
    if customers:
        table = st.dataframe(
            pd.DataFrame([{
                "Name": row["name"],
                "Contact number": row["contact"] or "—",
                "Address": row["address"] or "—",
                "Added": ui.format_datetime(row["created_at"]).split(" · ")[0],
            } for row in customers]),
            hide_index=True, width="stretch",
            on_select="rerun", selection_mode="single-row",
            key=f"customer_table_{query}_{st.session_state.get('customer_list_version', 0)}",
        )
        if table.selection.rows:
            selected = customers[table.selection.rows[0]]
        st.caption(f"{len(customers)} of {len(all_customers)} customers shown")
    elif query:
        st.info("No customers match your search.", icon=":material/search_off:")
    else:
        st.info("No customers yet. Add your first one on the right.", icon=":material/info:")

with form_column:
    if selected:
        with ui.panel(f"Edit {selected['name']}", ":material/edit:"):
            with st.form(f"edit_customer_{selected['id']}", border=False):
                name = st.text_input("Name *", value=selected["name"])
                contact = st.text_input("Contact number", value=selected["contact"] or "")
                address = st.text_input("Address", value=selected["address"] or "")
                saved = st.form_submit_button("Save changes", type="primary", width="stretch")
            if saved:
                try:
                    db.save_customer(name, contact, address, selected["id"])
                    refresh_list()
                    ui.flash("Customer details saved.")
                    st.rerun()
                except ValueError as exc:
                    st.error(str(exc))
            if st.button("Delete customer", icon=":material/delete:", width="stretch"):
                ui.confirm_dialog(
                    f"Delete **{selected['name']}**? This can't be undone.",
                    "Delete",
                    lambda: delete_customer(selected["id"]),
                    "Customer deleted.",
                )

    with ui.panel("Add a customer", ":material/person_add:"):
        with st.form("add_customer", border=False, clear_on_submit=True):
            name = st.text_input("Name *", placeholder="e.g. Juan Dela Cruz")
            contact = st.text_input("Contact number", placeholder="e.g. 0912 345 6789")
            address = st.text_input("Address", placeholder="e.g. Tagum City")
            added = st.form_submit_button("Add customer", type="primary", width="stretch",
                                          icon=":material/add:")
        if added:
            try:
                db.save_customer(name, contact, address)
                refresh_list()
                ui.flash(f"Added {name.strip()}.")
                st.rerun()
            except ValueError as exc:
                st.error(str(exc))
