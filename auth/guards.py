
"""Authentication guards and browser-session restoration."""

import streamlit as st

from auth.browser_cookie import (
    queue_cookie_set,
    queue_cookie_remove,
    render_pending_cookie_action,
)
from auth.session_service import (
    create_auth_session,
    validate_auth_session,
    revoke_auth_session,
)
from config.settings import (
    SESSION_LOGGED_IN,
    SESSION_USER_EMAIL,
    SESSION_USER_ID,
    SESSION_USER_NAME,
)

COOKIE_NAME = "skincareai_session"
SESSION_TOKEN_KEY = "_auth_session_token"


# Keys holding data that belongs to one user. Cleared on logout and on
# login, so the next user cannot see them.
USER_SCOPED_STATE_KEYS = (
    "assistant_messages",
    "pending_question",
    "generate_recommendations",
    "recommendation_mode",
    "recommendation_limit",
)

# Login and registration form fields. Their values, including a typed
# password, stay in session state, so they are cleared on logout only.
AUTH_FORM_STATE_KEYS = (
    "login_email",
    "login_password",
    "reg_name",
    "reg_email",
    "reg_password",
    "reg_password2",
)


def clear_user_scoped_state(include_auth_forms: bool = False) -> None:
    """
    Remove state that belongs to the current user.

    Pending cookie actions and application configuration are not touched.
    Form fields are cleared only when include_auth_forms is True, because
    Streamlit does not allow a widget's state to change after the widget
    has been created in the same run.
    """

    keys = list(USER_SCOPED_STATE_KEYS)

    if include_auth_forms:
        keys.extend(AUTH_FORM_STATE_KEYS)

    for key in keys:
        st.session_state.pop(key, None)


def is_logged_in() -> bool:
    return bool(st.session_state.get(SESSION_LOGGED_IN, False))


def restore_user_session() -> bool:
    """Restore login from the browser session cookie."""

    pending_action = render_pending_cookie_action()

    if pending_action == "remove":
        return False

    if is_logged_in():
        return True

    token = st.context.cookies.get(COOKIE_NAME)

    if not token:
        return False

    user = validate_auth_session(token)

    if user is None:
        return False

    st.session_state[SESSION_LOGGED_IN] = True
    st.session_state[SESSION_USER_ID] = user.id
    st.session_state[SESSION_USER_EMAIL] = user.email
    st.session_state[SESSION_USER_NAME] = user.full_name
    st.session_state[SESSION_TOKEN_KEY] = token

    return True


def require_login() -> None:
    if not restore_user_session():
        st.warning("You must be logged in to access this page.")
        st.info("Please go to the Login page to sign in or create an account.")
        st.stop()


def set_user_session(user_id: int, email: str, full_name: str) -> None:
    clear_user_scoped_state()

    token = create_auth_session(user_id)

    st.session_state[SESSION_LOGGED_IN] = True
    st.session_state[SESSION_USER_ID] = user_id
    st.session_state[SESSION_USER_EMAIL] = email
    st.session_state[SESSION_USER_NAME] = full_name
    st.session_state[SESSION_TOKEN_KEY] = token

    # Queue the cookie; it will be written on the next page render.
    queue_cookie_set(COOKIE_NAME, token)


def clear_user_session() -> None:
    token = st.session_state.get(SESSION_TOKEN_KEY)

    if not token:
        token = st.context.cookies.get(COOKIE_NAME)

    if token:
        revoke_auth_session(token)

    # Queue cookie removal for the next page render.
    queue_cookie_remove(COOKIE_NAME)

    for key in (
        SESSION_LOGGED_IN,
        SESSION_USER_ID,
        SESSION_USER_EMAIL,
        SESSION_USER_NAME,
        SESSION_TOKEN_KEY,
    ):
        st.session_state.pop(key, None)

    clear_user_scoped_state(include_auth_forms=True)


def get_current_user_id():
    if is_logged_in():
        return st.session_state.get(SESSION_USER_ID)
    return None


def get_current_user_name() -> str:
    return st.session_state.get(SESSION_USER_NAME, "")
