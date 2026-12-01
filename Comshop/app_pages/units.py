import sqlite3

import streamlit as st

from streamlit_db import get_db

db = get_db()
units = db.list_units()
st.title("Computer units")
st.dataframe(
    [
        {
            "ID": row["id"],
            "Computer": row["unit_number"],
            "Status": row["status"],
            "Hourly rate": row["hourly_rate"],
        }
        for row in units
    ],
    hide_index=True,
    alt="Computer units, status, and hourly rates",
)

left, right = st.columns(2)
with left:
    with st.form("add_unit_form", clear_on_submit=True):
        st.subheader("Add computer")
        new_number = st.text_input("Computer number", placeholder="PC-11")
        new_rate = st.number_input("Hourly rate (PHP)", min_value=0.01, value=20.0, step=1.0)
        add_submitted = st.form_submit_button("Add computer", type="primary")
    if add_submitted:
        try:
            db.save_unit(new_number, new_rate)
            st.success(f"Added {new_number.strip().upper()}.")
            st.rerun()
        except ValueError as exc:
            st.error(str(exc))
        except sqlite3.IntegrityError as exc:
            st.error(f"Could not add computer: {exc}")

with right:
    st.subheader("Edit or delete")
    if units:
        selected_id = st.selectbox(
            "Computer",
            [row["id"] for row in units],
            format_func=lambda unit_id: next(
                row["unit_number"] for row in units if row["id"] == unit_id
            ),
            key="selected_unit_id",
        )
        selected = next(row for row in units if row["id"] == selected_id)
        with st.form("edit_unit_form"):
            number = st.text_input("Computer number", value=selected["unit_number"])
            rate = st.number_input(
                "Hourly rate (PHP)",
                min_value=0.01,
                value=float(selected["hourly_rate"]),
                step=1.0,
            )
            edit_submitted = st.form_submit_button("Save changes")
        if edit_submitted:
            try:
                db.save_unit(number, rate, selected_id)
                st.success("Computer unit updated.")
                st.rerun()
            except ValueError as exc:
                st.error(str(exc))
            except sqlite3.IntegrityError as exc:
                st.error(f"Could not update computer: {exc}")
        if st.button("Delete computer", key="delete_unit"):
            try:
                db.delete_unit(selected_id)
                st.success("Computer unit deleted.")
                st.rerun()
            except ValueError as exc:
                st.error(str(exc))
            except sqlite3.IntegrityError as exc:
                st.error(f"Computer has recorded rentals and cannot be deleted: {exc}")
    else:
        st.info("Add a computer unit to get started.")
