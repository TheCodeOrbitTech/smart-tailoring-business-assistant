"""
Profit Analytics & Expense Tracker page.
Admin-only page for recording expenses and viewing monthly profit reports.
"""
import streamlit as st
import sys
import os
import pandas as pd
from datetime import datetime

# Ensure project root is on path
_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

from agents.profit_agent import ProfitAgent, ProfitValidationError, Expense
from frontend.app import check_auth, render_sidebar

check_auth()
#render_sidebar()

st.title("📈 Financial & Profit Analytics")

# Role Restriction: Only Admin can access financial records
if st.session_state.role != "Admin":
    st.error(
        "🔒 Access Denied: Only users with the **Admin** role can view "
        "financial metrics and reports."
    )
    st.stop()

profit_agent = ProfitAgent()

tabs = st.tabs(["📊 Monthly Profit Reports", "💸 Expenses Tracker"])

# ---------------------------------------------------------------------------
# Tab 1: Monthly Profit Reports
# ---------------------------------------------------------------------------
with tabs[0]:
    st.subheader("Generate & View Profit Reports")
    target_month = st.text_input(
        "Enter Month (YYYY-MM)",
        value=datetime.today().strftime("%Y-%m"),
        help="Format: YYYY-MM e.g. 2026-06",
    )

    if st.button("📋 Generate Monthly Report"):
        try:
            report = profit_agent.calculate_monthly_profit(target_month)
            st.success(f"Report for **{target_month}** generated!")

            col_m1, col_m2, col_m3 = st.columns(3)
            with col_m1:
                st.metric("Total Income", f"${report['total_income']:.2f}")
            with col_m2:
                st.metric("Total Expenses", f"${report['total_expenses']:.2f}")
            with col_m3:
                st.metric(
                    "Net Profit",
                    f"${report['net_profit']:.2f}",
                    delta=f"${report['net_profit']:.2f}",
                )

            st.write(
                f"Completed orders in {target_month}: **{report['order_count']}**"
            )
        except ProfitValidationError as e:
            st.error(str(e))
        except Exception as e:
            st.error(f"Error generating report: {e}")

# ---------------------------------------------------------------------------
# Tab 2: Expenses Tracker
# ---------------------------------------------------------------------------
with tabs[1]:
    st.subheader("Record Business Expenses")

    # Bug fix: use Expense.VALID_CATEGORIES directly (class attribute) instead
    # of profit_agent.expenses[0].VALID_CATEGORIES which crashes when empty.
    valid_categories = sorted(Expense.VALID_CATEGORIES)

    with st.form("expense_form", clear_on_submit=True):
        col_e1, col_e2 = st.columns(2)
        with col_e1:
            category = st.selectbox("Category", valid_categories)
            description = st.text_input("Description", placeholder="e.g. Cotton fabric roll")
        with col_e2:
            amount = st.number_input("Amount ($)", min_value=0.0, step=5.0)
            expense_date = st.date_input("Date Incurred", value=datetime.today())

        submitted = st.form_submit_button("💾 Record Expense")
        if submitted:
            try:
                new_exp = profit_agent.record_expense(
                    category=category,
                    description=description,
                    amount=amount,
                    expense_date=expense_date.strftime("%Y-%m-%d"),
                )
                st.success(f"✅ Recorded expense **{new_exp.expense_id}** (${amount:.2f})")
            except ProfitValidationError as e:
                st.error(str(e))
            except Exception as e:
                st.error(f"Failed to record expense: {e}")

    st.subheader("Logged Expenses")
    expenses = profit_agent.list_expenses()
    if expenses:
        data = [e.to_dict() for e in expenses]
        st.dataframe(pd.DataFrame(data), use_container_width=True)
    else:
        st.info("No recorded expenses found. Use the form above to add one.")
