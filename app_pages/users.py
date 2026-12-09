"""Staff accounts (admins only): create logins, reset passwords, remove accounts."""

import pandas as pd
import streamlit as st

import ui
from database import MIN_PASSWORD_LENGTH, ROLES
from streamlit_db import get_db

db = get_db()
me = ui.current_user()
users = db.list_users()


def refresh_list():
    st.session_state["user_list_version"] = st.session_state.get("user_list_version", 0) + 1


def delete_user(user_id):
    db.delete_user(user_id, me.get("id"))
    refresh_list()


ui.page_header("Staff accounts", "Create logins for your staff and manage their passwords.")

ui.stat_cards([
    (":material/badge:", "Accounts", f"{len(users)}"),
    (":material/shield_person:", "Admins", f"{sum(u['role'] == 'admin' for u in users)}"),
    (":material/person:", "Staff", f"{sum(u['role'] == 'staff' for u in users)}"),
])

list_column, form_column = st.columns([1.3, 1], gap="medium")

selected = None
with list_column, ui.panel("Accounts", ":material/group:", "Click a row to manage that account."):
    table = st.dataframe(
        pd.DataFrame([{
            "Username": row["username"] + ("  (you)" if row["id"] == me.get("id") else ""),
            "Role": row["role"].title(),
        } for row in users]),
        hide_index=True, width="stretch",
        on_select="rerun", selection_mode="single-row",
        key=f"user_table_{st.session_state.get('user_list_version', 0)}",
    )
    if table.selection.rows:
        selected = users[table.selection.rows[0]]
    st.caption("Admins can use every page. Staff can use the dashboard, rentals, "
               "and printing and scanning.")

with form_column:
    if selected and selected["id"] == me.get("id"):
        with ui.panel("This is your account", ":material/manage_accounts:"):
            st.caption("Change your own password on the My account page.")
            st.page_link("app_pages/account.py", label="Go to My account",
                         icon=":material/arrow_forward:")
    elif selected:
        with ui.panel(f"Manage {selected['username']}", ":material/manage_accounts:"):
            with st.form(f"reset_password_{selected['id']}", border=False, clear_on_submit=True):
                new_password = st.text_input("New password", type="password",
                                             help=f"At least {MIN_PASSWORD_LENGTH} characters.")
                reset = st.form_submit_button("Set new password", type="primary", width="stretch")
            if reset:
                try:
                    db.set_password(selected["id"], new_password)
                    ui.flash(f"Password reset. {selected['username']} will choose a new one "
                             "at next sign-in.")
                    st.rerun()
                except ValueError as exc:
                    st.error(str(exc))
            if st.button("Delete account", icon=":material/delete:", width="stretch"):
                ui.confirm_dialog(
                    f"Delete the account **{selected['username']}**? Their past "
                    "transactions are kept.",
                    "Delete",
                    lambda: delete_user(selected["id"]),
                    "Account deleted.",
                )

    with ui.panel("Add an account", ":material/person_add:"):
        with st.form("add_user", border=False, clear_on_submit=True):
            username = st.text_input("Username", placeholder="e.g. maria")
            password = st.text_input("Password", type="password",
                                     help=f"At least {MIN_PASSWORD_LENGTH} characters.")
            role = st.segmented_control("Role", ROLES, default="staff", required=True,
                                        format_func=str.title)
            added = st.form_submit_button("Create account", type="primary", width="stretch",
                                          icon=":material/add:")
        if added:
            try:
                db.create_user(username, password, role)
                refresh_list()
                ui.flash(f"Account created. {username.strip()} will choose their own password "
                         "at first sign-in.")
                st.rerun()
            except ValueError as exc:
                st.error(str(exc))
