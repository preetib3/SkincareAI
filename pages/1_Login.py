
"""Login and Registration page."""

import streamlit as st

from auth.auth_service import authenticate_user, register_user
from auth.guards import (
    clear_user_session,
    is_logged_in,
    restore_user_session,
    set_user_session,
)
from database.db import get_session, init_db


st.set_page_config(
    page_title="Login – SkincareAI",
    page_icon="🧴",
    layout="centered",
)

init_db()

# Restore the browser session before checking login status.
restore_user_session()

st.title("🧴 SkincareAI – Login / Register")


# ---------- Already logged in ----------
if is_logged_in():
    st.success(
        f"You are logged in as **{st.session_state.get('user_name', 'User')}**."
    )

    st.write("Use the sidebar to navigate to other pages.")

    if st.button("Log out", type="primary"):
        clear_user_session()
        st.rerun()

    st.stop()


# ---------- Login / Register tabs ----------
tab_login, tab_register = st.tabs(["Login", "Register"])


with tab_login:
    st.subheader("Sign in to your account")

    with st.form("login_form", clear_on_submit=False):
        login_email = st.text_input("Email", key="login_email")
        login_password = st.text_input(
            "Password",
            type="password",
            key="login_password",
        )

        login_submit = st.form_submit_button("Login", type="primary")

    if login_submit:
        session = get_session()

        try:
            success, message, user = authenticate_user(
                session,
                login_email,
                login_password,
            )

            if success and user is not None:
                set_user_session(
                    user.id,
                    user.email,
                    user.full_name,
                )

                st.success(message)
                st.rerun()

            else:
                st.error(message)

        finally:
            session.close()


with tab_register:
    st.subheader("Create a new account")

    with st.form("register_form", clear_on_submit=False):
        reg_name = st.text_input("Full name", key="reg_name")
        reg_email = st.text_input("Email", key="reg_email")

        reg_password = st.text_input(
            "Password",
            type="password",
            key="reg_password",
        )

        reg_password2 = st.text_input(
            "Confirm password",
            type="password",
            key="reg_password2",
        )

        reg_submit = st.form_submit_button("Register", type="primary")

    if reg_submit:
        if reg_password != reg_password2:
            st.error("Passwords do not match.")

        else:
            session = get_session()

            try:
                success, message, user = register_user(
                    session,
                    reg_email,
                    reg_password,
                    reg_name,
                )

                if success:
                    st.success(message)
                    st.info("Switch to the **Login** tab to sign in.")

                else:
                    st.error(message)

            finally:
                session.close()
