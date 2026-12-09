"""Shared look and reusable building blocks for every ComShop page.

Pages call these helpers instead of writing their own HTML/CSS, so spacing,
fonts, and colors stay the same everywhere. Colors and font sizes live in
.streamlit/config.toml; this file only adds the few touches the theme can't.
"""

import base64
from datetime import datetime
from pathlib import Path

import altair as alt
import streamlit as st

IMAGES_DIR = Path(__file__).parent / "images"

GOLD = "#FFC928"
SURFACE = "#151821"
MUTED_TEXT = "#9AA1AD"

# How each computer status is labeled and colored everywhere in the app.
UNIT_STATUS_STYLE = {
    "Available": ("Available", "green", ":material/check_circle:"),
    "Occupied": ("In use", "blue", ":material/play_circle:"),
    "Maintenance": ("Maintenance", "red", ":material/build:"),
}

_CSS = f"""
<style>
/* Page width and breathing room */
[data-testid="stMainBlockContainer"] {{
    max-width: 1320px;
    padding: 2.25rem 2.5rem 3rem;
}}
h1, h2, h3 {{ letter-spacing: -0.015em; }}

/* Gold buttons need dark text to stay readable (disabled ones keep the default) */
[data-testid^="stBaseButton-primary"]:not(:disabled),
[data-testid^="stBaseButton-primary"]:not(:disabled) p {{
    color: #14161C !important;
    font-weight: 600;
}}

/* Cards: metrics and bordered panels share one surface color */
[data-testid="stMetric"],
[class*="st-key-panel_"] {{
    background: {SURFACE};
}}
[data-testid="stMetricLabel"] p {{ color: {MUTED_TEXT}; font-weight: 500; }}
[class*="st-key-panel_"] {{ padding: 1.25rem 1.4rem; }}
[class*="st-key-panel_"] h3 {{ padding-top: 0; }}

/* Hide the "Press Enter to submit form" hint and Edge's extra password eye */
[data-testid="InputInstructions"] {{ display: none; }}
input[type="password"]::-ms-reveal,
input[type="password"]::-ms-clear {{ display: none; }}

/* Sidebar navigation */
[data-testid="stSidebarNavLink"] {{ border-radius: 8px; }}
[data-testid="stSidebarNavLink"][aria-current="page"] {{
    background: rgba(255, 201, 40, 0.12);
}}
[data-testid="stSidebarNavLink"][aria-current="page"] span {{ color: {GOLD}; }}

@media (max-width: 768px) {{
    [data-testid="stMainBlockContainer"] {{ padding: 1.25rem 1rem 2rem; }}
}}
</style>
"""


def apply_theme():
    """Add the shared finishing touches. Call once per run, before the page."""
    st.html(_CSS)


# ---------------------------------------------------------------- formatting

def money(value):
    """Format a number as Philippine pesos, e.g. ₱1,250.00."""
    return f"₱{(value or 0):,.2f}"


def format_datetime(iso_text, short=False):
    """Turn a stored timestamp into 'Dec 8, 2026 · 3:45 PM' (or 'Dec 8 · 3:45 PM')."""
    if not iso_text:
        return "—"
    moment = datetime.fromisoformat(iso_text)
    day = f"{moment:%b} {moment.day}" if short else f"{moment:%b} {moment.day}, {moment.year}"
    return f"{day} · {moment.strftime('%I').lstrip('0')}:{moment:%M %p}"


def format_minutes(minutes):
    """Turn a number of minutes into '45m', '2h 05m', or '1d 3h'."""
    minutes = max(0, int(minutes))
    hours, mins = divmod(minutes, 60)
    if hours >= 24:
        days, hours = divmod(hours, 24)
        return f"{days}d {hours}h"
    return f"{hours}h {mins:02d}m" if hours else f"{mins}m"


def minutes_since(iso_text, until=None):
    """Minutes between a stored timestamp and now (or ``until``)."""
    end = datetime.fromisoformat(until) if until else datetime.now()
    return (end - datetime.fromisoformat(iso_text)).total_seconds() // 60


# ------------------------------------------------------------------ session

def current_user():
    """The signed-in user as a dict with id, username, and role."""
    return st.session_state.get("comshop_user") or {}


def flash(message):
    """Queue a success message to show after the next rerun."""
    st.session_state["flash_message"] = message


def show_flash():
    """Show (once) any message queued with flash()."""
    if message := st.session_state.pop("flash_message", None):
        st.toast(message, icon=":material/check_circle:")


@st.cache_data(show_spinner=False)
def image_data_uri(file_name):
    """Read an image from images/ as a data URI (cached after the first read)."""
    data = base64.b64encode((IMAGES_DIR / file_name).read_bytes()).decode("ascii")
    return f"data:image/png;base64,{data}"


# ------------------------------------------------------------ page pieces

def page_header(title, description):
    """Page title and description on the left, a live clock on the right."""
    left, right = st.columns([3, 1], vertical_alignment="center")
    with left:
        st.title(title)
        st.caption(description)
    with right:
        _clock()
    show_flash()


@st.fragment(run_every="60s")
def _clock():
    """Today's date and the current time; refreshes itself every minute."""
    now = datetime.now()
    hour = now.strftime("%I").lstrip("0")
    with st.container(key="page_clock", horizontal_alignment="right"):
        st.badge(f"{now:%a, %b} {now.day} · {hour}:{now:%M %p}",
                 icon=":material/schedule:", color="gray")


def stat_cards(cards):
    """A row of KPI cards. ``cards`` is a list of (icon, label, value) tuples."""
    for column, (icon, label, value) in zip(st.columns(len(cards)), cards):
        column.metric(label, value, icon=icon, border=True)


def panel(title, icon=None, description=None):
    """A bordered card with a heading. Use it as ``with panel(...):``."""
    key = "panel_" + "".join(ch if ch.isalnum() else "_" for ch in title.lower())
    box = st.container(border=True, key=key)
    box.subheader(f"{icon} {title}" if icon else title, anchor=False)
    if description:
        box.caption(description)
    return box


def bar_chart(data, x, y, money=False, height=250):
    """A single-series gold bar chart with readable labels and hover tooltips."""
    value_format = ",.2f" if money else ",d"
    chart = (
        alt.Chart(data)
        .mark_bar(color=GOLD, cornerRadiusTopLeft=4, cornerRadiusTopRight=4)
        .encode(
            x=alt.X(f"{x}:N", sort=None, title=None, axis=alt.Axis(labelAngle=0)),
            y=alt.Y(f"{y}:Q", title=None,
                    axis=alt.Axis(format=",.0f" if money else "d", tickMinStep=1, tickCount=5)),
            tooltip=[alt.Tooltip(f"{x}:N"), alt.Tooltip(f"{y}:Q", format=value_format)],
        )
        .properties(height=height, background="transparent")
        .configure_view(strokeWidth=0)
    )
    st.altair_chart(chart, width="stretch")


def unit_status_badge(status):
    """Show a colored badge for a computer status."""
    label, color, icon = UNIT_STATUS_STYLE.get(status, (status, "gray", None))
    st.badge(label, color=color, icon=icon)


def unit_status_label(status):
    """Human-friendly name for a stored computer status."""
    return UNIT_STATUS_STYLE.get(status, (status,))[0]


def customer_select(label, customers, key):
    """Pick a customer, with 'Walk-in customer' (None) as the first choice."""
    names = {row["id"]: row["name"] for row in customers}
    return st.selectbox(
        label,
        [None, *names],
        format_func=lambda customer_id: names.get(customer_id, "Walk-in customer"),
        key=key,
    )


def receipt_card(title, rows):
    """A small receipt: a heading and a list of (label, value) lines."""
    with st.container(border=True, key="panel_receipt"):
        st.subheader(f":material/receipt_long: {title}", anchor=False)
        for label, value in rows:
            left, right = st.columns(2)
            left.caption(label)
            right.markdown(value, text_alignment="right")


@st.dialog("Please confirm")
def confirm_dialog(message, confirm_label, action, success_message):
    """Ask before a destructive action; run ``action()`` if the user agrees."""
    st.write(message)
    cancel, confirm = st.columns(2)
    if cancel.button("Cancel", width="stretch"):
        st.rerun()
    if confirm.button(confirm_label, type="primary", width="stretch"):
        try:
            action()
        except ValueError as exc:
            st.error(str(exc))
            return
        flash(success_message)
        st.rerun()
