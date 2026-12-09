"""Computer units: see every PC's status, add new ones, edit or remove them."""

import streamlit as st

import ui
from streamlit_db import get_db

db = get_db()
units = db.list_units()
units_by_id = {unit["id"]: unit for unit in units}


def count(status):
    return sum(unit["status"] == status for unit in units)


def close_editor():
    st.session_state.pop("edit_unit_id", None)


def delete_unit(unit_id):
    db.delete_unit(unit_id)
    close_editor()


ui.page_header("Computer units", "Check availability, set hourly rates, and manage shop computers.")

ui.stat_cards([
    (":material/computer:", "Total computers", f"{len(units)}"),
    (":material/check_circle:", "Available", f"{count('Available')}"),
    (":material/play_circle:", "In use", f"{count('Occupied')}"),
    (":material/build:", "Maintenance", f"{count('Maintenance')}"),
])

grid_column, form_column = st.columns([1.6, 1], gap="medium")

with grid_column, ui.panel("All computers", ":material/grid_view:", "Click Edit on a computer to change it."):
    if not units:
        st.info("No computers yet. Add one on the right.", icon=":material/info:")
    grid = st.columns(4, gap="small")
    for index, unit in enumerate(units):
        with grid[index % 4]:
            with st.container(border=True, gap="small"):
                st.markdown(f"**{unit['unit_number']}**")
                ui.unit_status_badge(unit["status"])
                st.caption(f"{ui.money(unit['hourly_rate'])} per hour")
                if st.button("Edit", key=f"edit_unit_{unit['id']}", icon=":material/edit:",
                             type="tertiary"):
                    st.session_state["edit_unit_id"] = unit["id"]
                    st.rerun()

with form_column:
    editing = units_by_id.get(st.session_state.get("edit_unit_id"))
    if editing:
        with ui.panel(f"Edit {editing['unit_number']}", ":material/edit:"):
            with st.form(f"edit_unit_{editing['id']}", border=False):
                number = st.text_input("Computer number", value=editing["unit_number"])
                rate = st.number_input("Hourly rate (₱)", min_value=1.0, step=1.0,
                                       value=float(editing["hourly_rate"]), format="%.2f")
                new_status = None
                if editing["status"] == "Occupied":
                    st.info("This computer is in use, so its status can't change until "
                            "the rental ends.", icon=":material/info:")
                else:
                    new_status = st.segmented_control(
                        "Status", ["Available", "Maintenance"], default=editing["status"],
                        required=True,
                    )
                saved = st.form_submit_button("Save changes", type="primary", width="stretch")
            if saved:
                try:
                    db.save_unit(number, rate, editing["id"], new_status)
                    ui.flash("Computer details saved.")
                    close_editor()
                    st.rerun()
                except ValueError as exc:
                    st.error(str(exc))
            cancel, delete = st.columns(2)
            cancel.button("Close", width="stretch", on_click=close_editor)
            if delete.button("Delete", icon=":material/delete:", width="stretch"):
                ui.confirm_dialog(
                    f"Delete **{editing['unit_number']}**? This can't be undone.",
                    "Delete",
                    lambda: delete_unit(editing["id"]),
                    "Computer deleted.",
                )

    with ui.panel("Add a computer", ":material/add_circle:"):
        with st.form("add_unit", border=False, clear_on_submit=True):
            number = st.text_input("Computer number", placeholder=f"e.g. PC-{len(units) + 1:02d}")
            rate = st.number_input("Hourly rate (₱)", min_value=1.0, value=20.0, step=1.0,
                                   format="%.2f")
            added = st.form_submit_button("Add computer", type="primary", width="stretch",
                                          icon=":material/add:")
        if added:
            try:
                db.save_unit(number, rate)
                ui.flash(f"Added {number.strip().upper()}.")
                st.rerun()
            except ValueError as exc:
                st.error(str(exc))
