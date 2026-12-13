
"""Browser session-cookie helper using Streamlit Components v2."""

import streamlit as st

PENDING_COOKIE_ACTION = "_pending_browser_cookie_action"

COOKIE_COMPONENT = st.components.v2.component(
    name="skincareai_browser_session_cookie",
    html="<div></div>",
    js="""
    export default function(component) {
        const { data } = component;

        if (!data || !data.name) {
            return;
        }

        const name = encodeURIComponent(data.name);
        const secure = window.location.protocol === "https:"
            ? "; Secure"
            : "";

        if (data.action === "set" && data.value) {
            const value = encodeURIComponent(data.value);

            document.cookie =
                `${name}=${value}; Path=/; SameSite=Strict${secure}`;
        }

        if (data.action === "remove") {
            document.cookie =
                `${name}=; Path=/; Max-Age=0; SameSite=Strict${secure}`;
        }
    }
    """,
)


def queue_cookie_set(name: str, value: str) -> None:
    st.session_state[PENDING_COOKIE_ACTION] = {
        "action": "set",
        "name": name,
        "value": value,
    }


def queue_cookie_remove(name: str) -> None:
    st.session_state[PENDING_COOKIE_ACTION] = {
        "action": "remove",
        "name": name,
    }


def render_pending_cookie_action() -> str | None:
    """Mount the component during a normal page render."""

    action = st.session_state.get(PENDING_COOKIE_ACTION)

    if not action:
        return None

    COOKIE_COMPONENT(
        data=action,
        key="skincareai_cookie_writer",
    )

    return action.get("action")
