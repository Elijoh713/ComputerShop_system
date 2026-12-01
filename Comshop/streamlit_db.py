import os
from pathlib import Path

import streamlit as st

from database import Database


def get_db():
    if "comshop_db" not in st.session_state:
        db_path = os.environ.get(
            "COMSHOP_DB_PATH", str(Path(__file__).with_name("comshop.db"))
        )
        st.session_state["comshop_db"] = Database(db_path)
    return st.session_state["comshop_db"]
