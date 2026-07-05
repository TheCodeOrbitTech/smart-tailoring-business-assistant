"""
Smart Tailoring Business Assistant — Streamlit Application Entry Point.

This module is the root app loaded by `streamlit run frontend/app.py`.
It also exports `check_auth()`, `render_sidebar()`, and `load_global_css()`
so that Streamlit page modules (frontend/pages/*.py) can import and call
them at the top of each page to enforce authentication, consistent navigation,
and global CSS styling.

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
# Global CSS loader — reads style.css and injects it
# ---------------------------------------------------------------------------

def load_global_css() -> None:
    """
    Loads the global CSS from frontend/style.css and injects it into the page.
    Safe to call multiple times — Streamlit deduplicates injected HTML.
    """
    css_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "style.css")
    if os.path.exists(css_path):
        with open(css_path, "r", encoding="utf-8") as f:
            css_content = f.read()
        st.markdown(f"<style>{css_content}</style>", unsafe_allow_html=True)
    else:
        # Fallback minimal dark theme so the app never looks broken
        st.markdown(
            """
            <style>
            .stApp { background-color: #0E1117 !important; color: #F1F5F9 !important; }
            section[data-testid="stSidebar"] { background-color: #111827 !important; }
            h1,h2,h3,h4,h5,h6 { color: #F1F5F9 !important; }
            </style>
            """,
            unsafe_allow_html=True,
        )


# Inject CSS immediately on load
load_global_css()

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

    If the user is not logged in, renders a premium styled login form and halts
    page execution with ``st.stop()``.  Pages should call this at the top of
    their script before rendering any content.
    """
    # Always ensure CSS is injected first
    load_global_css()

    if not st.session_state.logged_in:
        # ── Premium login layout ──────────────────────────────────────────
        st.markdown(
            """
            <div style="
                max-width: 420px;
                margin: 3rem auto 0 auto;
                padding: 2.5rem 2rem;
                background: linear-gradient(135deg, #1E293B 0%, #162032 100%);
                border: 1px solid rgba(255,255,255,0.07);
                border-radius: 18px;
                box-shadow: 0 4px 40px rgba(0,0,0,0.4);
                text-align: center;
            ">
                <div style="font-size:3rem;margin-bottom:0.5rem;">✂️</div>
                <div style="font-size:1.4rem;font-weight:800;color:#F1F5F9;margin-bottom:0.3rem;
                            font-family:'Inter',sans-serif;letter-spacing:-0.02em;">
                    Smart Tailoring
                </div>
                <div style="font-size:0.85rem;color:#94A3B8;margin-bottom:0.25rem;
                            font-family:'Inter',sans-serif;">
                    Business Assistant
                </div>
                <div style="width:48px;height:2px;background:linear-gradient(90deg,#0EA5E9,transparent);
                            margin:0.75rem auto 1.5rem auto;border-radius:9999px;"></div>
                <div style="font-size:0.88rem;color:#64748B;margin-bottom:1.5rem;
                            font-family:'Inter',sans-serif;">
                    Sign in to your dashboard
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # Centre the login form with columns
        _, col, _ = st.columns([1, 2, 1])
        with col:
            with st.form("login_form", clear_on_submit=False):
                username = st.text_input("Username", placeholder="e.g. admin")
                password = st.text_input("Password", type="password", placeholder="••••••••")
                submitted = st.form_submit_button("Sign In →", use_container_width=True)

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
                                    f"Welcome back, **{curr['username']}**! Redirecting…"
                                )
                                st.rerun()
                        except Exception as exc:
                            logger.warning("Login failed for user '%s': %s", username, exc)
                            st.error(f"Login failed: {exc}")

            # Hint for default credentials
            st.markdown(
                """
                <div style="text-align:center;font-size:0.78rem;color:#475569;
                            margin-top:0.75rem;font-family:'Inter',sans-serif;">
                    Default credentials — admin / admin123 &nbsp;·&nbsp; staff / staff123
                </div>
                """,
                unsafe_allow_html=True,
            )

        st.stop()


def render_sidebar() -> None:
    """
    Render the premium sidebar navigation and logout button.

    Pages should call this after ``check_auth()`` to ensure consistent
    navigation across all pages.
    """
    with st.sidebar:
        # Brand block
        st.markdown(
            """
            <div class="sidebar-brand">
                <span class="sidebar-brand-icon">✂️</span>
                <div>
                    <div class="sidebar-brand-name">Smart Tailoring</div>
                    <div class="sidebar-brand-tagline">Business Assistant</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # User info block
        username = st.session_state.get("username", "User")
        role = st.session_state.get("role", "Staff")
        avatar_letter = username[0].upper() if username else "U"

        st.markdown(
            f"""
            <div class="sidebar-user-block">
                <div class="sidebar-user-avatar">{avatar_letter}</div>
                <div>
                    <div class="sidebar-user-name">{username}</div>
                    <div class="sidebar-user-role">{role}</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # Navigation hint
        st.markdown(
            "<div style='font-size:0.72rem;color:#475569;font-weight:600;"
            "text-transform:uppercase;letter-spacing:0.08em;margin:0.75rem 0 0.4rem 0;"
            "font-family:Inter,sans-serif;'>Navigation</div>",
            unsafe_allow_html=True,
        )
        st.caption("Use the pages listed above to manage your tailoring business.")

        st.divider()

        # Logout button
        if st.button("🚪  Sign Out", key="sidebar_logout", use_container_width=True):
            st.session_state.auth_manager.logout_user()
            st.session_state.logged_in = False
            st.session_state.username = None
            st.session_state.role = None
            logger.info("User logged out.")
            st.rerun()


# ---------------------------------------------------------------------------
# Main page content (shown when app.py is the active page)
# ---------------------------------------------------------------------------

# Always enforce auth and render sidebar for the root page too.
if __name__ == "__main__":
    check_auth()
    render_sidebar()

    # ── Page Header ──────────────────────────────────────────────────────────────
    st.markdown(
        """
        <div class="page-title">✂️ Smart Tailoring Business Assistant</div>
        <div class="page-subtitle">Your AI-powered management hub for a modern tailoring business</div>
        """,
        unsafe_allow_html=True,
    )

    st.divider()

    # ── Module Grid ──────────────────────────────────────────────────────────────
    col1, col2, col3 = st.columns(3)

    modules = [
        ("📊", "Dashboard",              "Live business overview with KPIs and charts"),
        ("📋", "Orders",                 "Create, view, update, and cancel tailoring orders"),
        ("📏", "Measurements",           "Record and look up customer body measurements"),
        ("🧾", "Invoices",               "Estimate costs and generate detailed invoices"),
        ("💡", "Design Recommendations", "AI-powered fashion & fabric suggestions"),
        ("📈", "Profit Analytics",       "Expense tracking and monthly profit reports (Admin)"),
        ("🔔", "Reminders",              "Delivery reminders and overdue order alerts"),
    ]

    for i, (icon, name, desc) in enumerate(modules):
        col = [col1, col2, col3][i % 3]
        with col:
            st.markdown(
                f"""
                <div class="info-card" style="margin-bottom:1rem;">
                    <div style="font-size:1.5rem;margin-bottom:0.4rem;">{icon}</div>
                    <div class="info-card-title">{name}</div>
                    <div class="info-card-sub">{desc}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    st.divider()

    st.info(
        "💡 This application uses Google Gemini AI for design recommendations. "
        "Ensure `GEMINI_API_KEY` is set in your `.env` file to enable AI features.",
        icon="ℹ️",
    )

