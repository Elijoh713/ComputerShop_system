import streamlit as st

from streamlit_db import get_db

st.set_page_config(page_title="ComShop management", page_icon=":material/storefront:", layout="wide")
st.session_state.setdefault("comshop_user", None)

# CUSTOM DESIGN
st.markdown("""
<style>

/* Main background */
.stApp {
    background-color: #0F172A;
    color: #F8FAFC;
}

/* Sidebar */
[data-testid="stSidebar"] {
    background-color: #111827;
    border-right: 1px solid #293548;
}

/* Sidebar text */
[data-testid="stSidebar"] p,
[data-testid="stSidebar"] label {
    color: #E2E8F0;
}

/* Main headings */
h1, h2, h3 {
    color: #F8FAFC !important;
    font-weight: 700;
}

/* Metric cards */
[data-testid="stMetric"] {
    background-color: #1E293B;
    padding: 22px;
    border-radius: 12px;
    border: 1px solid #334155;
}

/* Metric values */
[data-testid="stMetricValue"] {
    color: #60A5FA;
}

/* Buttons */
.stButton > button,
.stFormSubmitButton > button {
    background-color: #2563EB;
    color: white;
    border-radius: 8px;
    border: none;
    font-weight: 600;
}

/* Input fields */
.stTextInput input,
.stNumberInput input {
    background-color: #1E293B;
    color: white;
    border-radius: 8px;
}

/* Data tables */
[data-testid="stDataFrame"] {
    border: 1px solid #334155;
    border-radius: 10px;
}

/* Dividers */
hr {
    border-color: #334155;
}

</style>
""", unsafe_allow_html=True)


db = get_db()

if st.session_state["comshop_user"] is None:
    st.title("Computer Shop management")
    st.caption("Sign in to manage customers, computer rentals, services, and reports.")
    with st.form("login_form"):
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Sign in", type="primary")
    if submitted:
        user = db.authenticate(username.strip(), password)
        if user:
            st.session_state["comshop_user"] = {
                "username": user["username"],
                "role": user["role"],
            }
            st.rerun()
        else:
            st.error("Invalid username or password.")
    st.stop()

with st.sidebar:
    st.caption(
        f"Signed in as **{st.session_state['comshop_user']['username']}**"
    )
    if st.button("Log out", icon=":material/logout:", width="stretch"):
        st.session_state["comshop_user"] = None
        st.rerun()

page = st.navigation(
    {
        "Shop": [
            st.Page(
                "app_pages/home.py",
                title="Overview",
                icon=":material/dashboard:",
                help="See today's sales, available computers, and active rentals.",
            ),
            st.Page(
                "app_pages/customers.py",
                title="Customers",
                icon=":material/group:",
                help="Search, add, edit, and remove customer records.",
            ),
            st.Page(
                "app_pages/units.py",
                title="Computer units",
                icon=":material/computer:",
                help="Manage computer units, availability, and hourly rates.",
            ),
            st.Page(
                "app_pages/rentals.py",
                title="Rentals",
                icon=":material/timer:",
                help="Start computer rentals and settle active sessions.",
            ),
            st.Page(
                "app_pages/services.py",
                title="Printing and scanning",
                icon=":material/print:",
                help="Record printing or scanning work and take payment.",
            ),
            st.Page(
                "app_pages/transactions.py",
                title="Transactions",
                icon=":material/receipt_long:",
                help="Review recent rental and service payments.",
            ),
            st.Page(
                "app_pages/reports.py",
                title="Reports",
                icon=":material/analytics:",
                help="Review sales and computer usage for a selected date range.",
            ),
        ]
    },
    position="sidebar",
)
page.run()
