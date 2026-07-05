"""
Profit Analytics & Expense Tracker page — Smart Tailoring Business Assistant.

Admin-only page for:
  - Viewing monthly profit reports (income, expenses, net profit)
  - Recording business expenses
  - Browsing expense history

All financial logic is handled by the ProfitAgent; this module is UI-only.
"""

import streamlit as st
import sys
import os
import logging
import pandas as pd
from datetime import datetime

# ── Path setup ────────────────────────────────────────────────────────────────
_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

from agents.profit_agent import ProfitAgent, ProfitValidationError, Expense
from frontend.app import check_auth, render_sidebar, load_global_css

logger = logging.getLogger("smart-tailoring-assistant.profit-analytics")

# ── Auth & Styling ────────────────────────────────────────────────────────────
check_auth()
render_sidebar()
load_global_css()

# ── Page header ───────────────────────────────────────────────────────────────
st.markdown(
    """
    <div class="page-title">📈 Financial & Profit Analytics</div>
    <div class="page-subtitle">Track income, expenses, and net profit by month</div>
    """,
    unsafe_allow_html=True,
)

# ── Role Restriction: Admin only ──────────────────────────────────────────────
if st.session_state.role != "Admin":
    st.markdown(
        """
        <div style="text-align:center;padding:3rem 2rem;
                    background:rgba(239,68,68,0.07);border-radius:14px;
                    border:1px solid rgba(239,68,68,0.18);margin-top:1rem;">
            <div style="font-size:3rem;margin-bottom:0.75rem;">🔒</div>
            <div style="font-size:1rem;font-weight:700;color:#EF4444;margin-bottom:0.4rem;">
                Access Denied
            </div>
            <div style="font-size:0.88rem;color:#94A3B8;max-width:420px;margin:0 auto;">
                Only users with the <strong style="color:#F1F5F9;">Admin</strong> role can
                view financial metrics and reports.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.stop()

profit_agent = ProfitAgent()

# ── Tabs ──────────────────────────────────────────────────────────────────────
tabs = st.tabs(["📊 Monthly Profit Reports", "💸 Expenses Tracker"])

# ── Tab 1: Monthly Profit Reports ─────────────────────────────────────────────
with tabs[0]:
    st.subheader("Generate & View Profit Reports")

    col_inp, _ = st.columns([1, 2])
    with col_inp:
        target_month = st.text_input(
            "Enter Month (YYYY-MM)",
            value=datetime.today().strftime("%Y-%m"),
            help="Format: YYYY-MM  e.g. 2026-06",
        )

    if st.button("📋 Generate Monthly Report"):
        try:
            report = profit_agent.calculate_monthly_profit(target_month)
            st.success(f"Report for **{target_month}** generated!")

            # Metric cards
            col_m1, col_m2, col_m3 = st.columns(3)
            with col_m1:
                st.metric(
                    "💰 Total Income",
                    f"${report['total_income']:.2f}",
                )
            with col_m2:
                st.metric(
                    "📉 Total Expenses",
                    f"${report['total_expenses']:.2f}",
                )
            with col_m3:
                net = report["net_profit"]
                st.metric(
                    "📊 Net Profit",
                    f"${net:.2f}",
                    delta=f"${net:.2f}",
                )

            st.markdown(
                f"""
                <div class="info-card" style="margin-top:1rem;">
                    <div class="info-card-title">Completed Orders in {target_month}</div>
                    <div style="font-size:2rem;font-weight:800;color:#0EA5E9;
                                margin-top:0.25rem;">{report['order_count']}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        except ProfitValidationError as e:
            st.error(str(e))
        except Exception as e:
            st.error(f"Error generating report: {e}")

# ── Tab 2: Expenses Tracker ───────────────────────────────────────────────────
with tabs[1]:
    st.subheader("Record Business Expenses")

    valid_categories = sorted(Expense.VALID_CATEGORIES)

    with st.form("expense_form", clear_on_submit=True):
        col_e1, col_e2 = st.columns(2)
        with col_e1:
            category    = st.selectbox("Category", valid_categories)
            description = st.text_input(
                "Description", placeholder="e.g. Cotton fabric roll"
            )
        with col_e2:
            amount       = st.number_input("Amount ($)", min_value=0.0, step=5.0)
            expense_date = st.date_input("Date Incurred", value=datetime.today())

        submitted = st.form_submit_button("💾 Record Expense", use_container_width=True)
        if submitted:
            try:
                new_exp = profit_agent.record_expense(
                    category=category,
                    description=description,
                    amount=amount,
                    expense_date=expense_date.strftime("%Y-%m-%d"),
                )
                st.success(
                    f"✅ Recorded expense **{new_exp.expense_id}** (${amount:.2f})"
                )
            except ProfitValidationError as e:
                st.error(str(e))
            except Exception as e:
                st.error(f"Failed to record expense: {e}")

    st.divider()
    st.subheader("Logged Expenses")

    expenses = profit_agent.list_expenses()
    if expenses:
        data = [e.to_dict() for e in expenses]
        st.dataframe(pd.DataFrame(data), use_container_width=True, hide_index=True)
        st.caption(f"Total: {len(expenses)} expense record(s)")
    else:
        st.markdown(
            """
            <div style="text-align:center;padding:2rem;color:#64748B;
                        background:rgba(30,41,59,0.5);border-radius:12px;
                        border:1px solid rgba(255,255,255,0.06);margin-top:1rem;">
                <div style="font-size:2rem;margin-bottom:0.5rem;">💼</div>
                <div style="font-size:0.95rem;font-weight:600;">No expenses recorded</div>
                <div style="font-size:0.82rem;margin-top:0.25rem;">
                    Use the form above to log your first business expense.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
