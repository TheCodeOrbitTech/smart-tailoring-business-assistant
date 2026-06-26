"""
Smart Tailoring Business Assistant — Streamlit Application Entry Point.

This module is the root app loaded by `streamlit run frontend/app.py`.
It also exports `check_auth()` and `render_sidebar()` so that Streamlit
page modules (frontend/pages/*.py) can import and call them at the top
of each page to enforce authentication and consistent navigation.

Usage:
    streamlit run frontend/app.py
"""

import streamlit as st
import sys
import os
import logging

# ---------------------------------------------------------------------------
# Path fix — ensure the project root is on sys.path so imports like
# `from agents.order_agent import ...` work regardless of CWD.
# ---------------------------------------------------------------------------
_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

from frontend.auth import AuthenticationManager

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("smart-tailoring-assistant.app")

# ---------------------------------------------------------------------------
# Streamlit page configuration — MUST be the very first Streamlit call.
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="Smart Tailoring Business Assistant",
    page_icon="✂️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------------------------
# Global CSS styling
# ---------------------------------------------------------------------------
st.markdown(
    """
    <style>
    .metric-card {
        background-color: #f8f9fa;
        border: 1px solid #dee2e6;
        border-radius: 10px;
        padding: 20px;
        text-align: center;
        box-shadow: 2px 2px 5px rgba(0,0,0,0.05);
    }
    .metric-card h3 {
        margin: 0;
        color: #6c757d;
        font-size: 16px;
    }
    .metric-card p {
        margin: 10px 0 0 0;
        color: #212529;
        font-size: 28px;
        font-weight: bold;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------------------
# Session state initialisation
# ---------------------------------------------------------------------------
if "auth_manager" not in st.session_state:
    st.session_state.auth_manager = AuthenticationManager()
    logger.info("AuthenticationManager initialised.")

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
if "username" not in st.session_state:
    st.session_state.username = None
if "role" not in st.session_state:
    st.session_state.role = None


# ---------------------------------------------------------------------------
# Shared helpers — exported for import by page modules
# ---------------------------------------------------------------------------

def check_auth() -> None:
    """
    Enforce authentication gate.

    If the user is not logged in, renders the login form and halts page
    execution with ``st.stop()``.  Pages should call this at the top of
    their script before rendering any content.
    """
    if not st.session_state.logged_in:
        st.subheader("✂️ Smart Tailoring Business Assistant — Login")
        st.markdown("Please log in to access the dashboard.")

        with st.form("login_form"):
            username = st.text_input("Username", placeholder="e.g. admin")
            password = st.text_input("Password", type="password")
            submitted = st.form_submit_button("Login")

            if submitted:
                if not username or not password:
                    st.error("Username and password are required.")
                else:
                    try:
                        if st.session_state.auth_manager.authenticate_user(username, password):
                            curr = st.session_state.auth_manager.get_current_user()
                            st.session_state.logged_in = True
                            st.session_state.username = curr["username"]
                            st.session_state.role = curr["role"]
                            logger.info(
                                "User '%s' (%s) logged in successfully.",
                                curr["username"],
                                curr["role"],
                            )
                            st.success(
                                f"Welcome, **{curr['username']}** ({curr['role']})! Redirecting…"
                            )
                            st.rerun()
                    except Exception as exc:
                        logger.warning("Login failed for user '%s': %s", username, exc)
                        st.error(f"Login failed: {exc}")
        st.stop()


def render_sidebar() -> None:
    """
    Render the sidebar navigation and logout button.

    Pages should call this after ``check_auth()`` to ensure consistent
    navigation across all pages.
    """
    st.sidebar.title("✂️ Smart Tailoring")
    st.sidebar.write(
        f"👤 **{st.session_state.username}** — *{st.session_state.role}*"
    )

    if st.sidebar.button("🚪 Logout", key="sidebar_logout"):
        st.session_state.auth_manager.logout_user()
        st.session_state.logged_in = False
        st.session_state.username = None
        st.session_state.role = None
        logger.info("User logged out.")
        st.rerun()

    st.sidebar.divider()
    st.sidebar.subheader("Navigation")
    st.sidebar.caption(
        "Use the pages listed above to manage your tailoring business."
    )


# ---------------------------------------------------------------------------
# Main page content (shown when app.py is the active page)
# ---------------------------------------------------------------------------

# Always enforce auth and render sidebar for the root page too.
check_auth()
render_sidebar()

st.title("✂️ Smart Tailoring Business Assistant")
st.markdown(
    """
    Welcome to the **Smart Tailoring Business Assistant** — your AI-powered
    management hub for a modern tailoring business.

    ### 📋 Available Modules

    | Module | Description |
    |--------|-------------|
    | 📊 **Dashboard** | Live business overview with KPIs and charts |
    | 📋 **Orders** | Create, view, update, and cancel tailoring orders |
    | 📏 **Measurements** | Record and look up customer body measurements |
    | 🧾 **Invoices** | Estimate costs and generate detailed invoices |
    | 💡 **Design Recommendations** | AI-powered fashion & fabric suggestions |
    | 📈 **Profit Analytics** | Expense tracking and monthly profit reports *(Admin only)* |
    | 🔔 **Reminders** | Delivery reminders and overdue order alerts |

    > **Tip:** Use the sidebar to navigate between pages.
    """
)

st.info(
    "💡 This application uses Google Gemini AI for design recommendations. "
    "Ensure `GEMINI_API_KEY` is set in your `.env` file to enable AI features.",
    icon="ℹ️",
)
