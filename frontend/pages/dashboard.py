import streamlit as st
import sys
import os
import logging
import pandas as pd

# Ensure project root is on path
_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

from agents.order_agent import OrderAgent
from agents.reminder_agent import ReminderAgent
from agents.profit_agent import ProfitAgent
from frontend.app import check_auth, render_sidebar

logger = logging.getLogger("smart-tailoring-assistant.dashboard")

check_auth()
#render_sidebar()

st.title("📊 Business Dashboard")

# Instantiate agents
order_agent = OrderAgent()
reminder_agent = ReminderAgent()
profit_agent = ProfitAgent()

# Fetch Metrics data
all_orders = order_agent.view_order_history()
total_orders_count = len(all_orders)
pending_deliveries = len([o for o in all_orders if o.order_status in ["Pending", "In Progress"]])

# Reminders for today
try:
    today_reminders = reminder_agent.reminders # Reminders loaded during init
except Exception:
    today_reminders = []

active_reminders_count = len([r for r in today_reminders if r.reminder_status == "Pending"])

# Monthly profit calculation
import datetime
current_month = datetime.datetime.now().strftime("%Y-%m")
try:
    profit_data = profit_agent.calculate_monthly_profit(current_month)
    total_profit = profit_data.get("net_profit", 0.0)
    income = profit_data.get("total_income", 0.0)
    expenses = profit_data.get("total_expenses", 0.0)
except Exception:
    total_profit = 0.0
    income = 0.0
    expenses = 0.0

# Render Summary Metric Cards
col1, col2, col3, col4 = st.columns(4)
with col1:
    st.markdown(f'<div class="metric-card"><h3>Total Orders</h3><p>{total_orders_count}</p></div>', unsafe_allow_html=True)
with col2:
    st.markdown(f'<div class="metric-card"><h3>Pending Deliveries</h3><p>{pending_deliveries}</p></div>', unsafe_allow_html=True)
with col3:
    st.markdown(f'<div class="metric-card"><h3>Monthly Profit ({current_month})</h3><p>${total_profit:,.2f}</p></div>', unsafe_allow_html=True)
with col4:
    st.markdown(f'<div class="metric-card"><h3>Active Reminders</h3><p>{active_reminders_count}</p></div>', unsafe_allow_html=True)

st.divider()

# Charts & Data Visuals
col_chart1, col_chart2 = st.columns(2)
with col_chart1:
    st.subheader("Financial Breakdown")
    fin_df = pd.DataFrame({
        "Category": ["Income", "Expenses", "Profit"],
        "Amount": [income, expenses, total_profit]
    })
    st.bar_chart(fin_df.set_index("Category"))

with col_chart2:
    st.subheader("Order Status Overview")
    statuses = [o.order_status for o in all_orders]
    status_counts = pd.Series(statuses).value_counts()
    if not status_counts.empty:
        st.bar_chart(status_counts)
    else:
        st.write("No order status data available.")
