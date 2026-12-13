
"""SkincareAI – main Streamlit entry point."""

import streamlit as st

from auth.guards import (
    clear_user_session,
    get_current_user_name,
    is_logged_in,
    restore_user_session,
)
from database.db import init_db


st.set_page_config(
    page_title="SkincareAI",
    page_icon="🧴",
    layout="wide",
    initial_sidebar_state="expanded",
)

init_db()

# Restore authentication before displaying the page.
restore_user_session()

st.title("🧴 SkincareAI")
st.caption("Personalized Skincare Recommendation System")

if is_logged_in():
    name = get_current_user_name()

    st.success(f"Welcome back, **{name}**!")

    st.markdown(
        """
        You are logged in. Use the sidebar to open the application pages.
        """
    )

    st.divider()

    if st.button("Log out"):
        clear_user_session()
        st.rerun()

else:
    st.info("You are not logged in.")

    st.markdown(
        """
        ### Get started

        1. Open the **Login** page from the sidebar.
        2. Register a new account or sign in with an existing one.
        3. After login, access the other application pages.
        """
    )

    st.page_link(
        "pages/1_Login.py",
        label="Go to Login / Register",
        icon="🔐",
    )
