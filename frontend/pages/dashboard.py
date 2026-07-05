"""
Dashboard page — Smart Tailoring Business Assistant.

Shows live KPI metric cards, monthly revenue chart, order-status donut chart,
recent orders table, and upcoming deliveries section.

Design: Dark SaaS dashboard with glassmorphic metric cards, Altair charts,
and a responsive layout that gracefully degrades when data is sparse.

All agent objects are converted to plain dicts inside @st.cache_data to
ensure full serialisation compatibility with Streamlit's caching layer.
"""

import streamlit as st
import sys
import os
import logging
import datetime
import pandas as pd

# ── Path setup ────────────────────────────────────────────────────────────────
_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

from agents.order_agent import OrderAgent
from agents.reminder_agent import ReminderAgent
from agents.profit_agent import ProfitAgent
from frontend.app import check_auth, render_sidebar, load_global_css

logger = logging.getLogger("smart-tailoring-assistant.dashboard")

# ── Auth & Styling ────────────────────────────────────────────────────────────
check_auth()
render_sidebar()
load_global_css()

# ── Page header ───────────────────────────────────────────────────────────────
st.markdown(
    """
    <div class="page-title">📊 Business Dashboard</div>
    <div class="page-subtitle">Real-time overview of your tailoring operations</div>
    """,
    unsafe_allow_html=True,
)

# ── Data Loading ──────────────────────────────────────────────────────────────

@st.cache_data(ttl=60)
def load_dashboard_data():
    """Load and aggregate all dashboard metrics. Cached for 60 s.

    All model objects (Order, Reminder) are converted to plain dicts before
    being returned so that Streamlit's caching layer can serialize them safely.
    """
    order_agent    = OrderAgent()
    reminder_agent = ReminderAgent()
    profit_agent   = ProfitAgent()

    all_orders    = order_agent.view_order_history()
    current_month = datetime.datetime.now().strftime("%Y-%m")

    # ── KPI values ──────────────────────────────────────────────────────────
    total_orders = len(all_orders)

    pending_deliveries = len([
        o for o in all_orders
        if o.order_status in ("Pending", "In Progress")
    ])

    # Unique clients
    active_clients = len({o.customer_name for o in all_orders})

    # Revenue from completed orders this month
    try:
        profit_data     = profit_agent.calculate_monthly_profit(current_month)
        monthly_revenue = profit_data.get("total_income", 0.0)
        net_profit      = profit_data.get("net_profit", 0.0)
    except Exception:
        monthly_revenue = net_profit = 0.0

    # Reminders
    try:
        reminder_agent.load_reminders()
        pending_reminders = len([
            r for r in reminder_agent.reminders
            if r.reminder_status == "Pending"
        ])
    except Exception:
        pending_reminders = 0

    # ── Monthly revenue chart data (last 6 months) ──────────────────────────
    revenue_rows = []
    today = datetime.date.today()
    for i in range(5, -1, -1):
        month_dt    = today.replace(day=1) - datetime.timedelta(days=i * 28)
        month_str   = month_dt.strftime("%Y-%m")
        month_label = month_dt.strftime("%b %Y")
        try:
            d   = profit_agent.calculate_monthly_profit(month_str)
            rev = d.get("total_income", 0.0)
        except Exception:
            rev = 0.0
        revenue_rows.append({"Month": month_label, "Revenue": rev})

    revenue_df = pd.DataFrame(revenue_rows)

    # ── Order status distribution ────────────────────────────────────────────
    statuses = [o.order_status for o in all_orders]
    if statuses:
        status_counts = pd.Series(statuses).value_counts().reset_index()
        status_counts.columns = ["Status", "Count"]
    else:
        # Placeholder so chart always renders
        status_counts = pd.DataFrame({"Status": ["No Orders Yet"], "Count": [1]})

    # ── Recent orders (last 8) — plain dicts for cache serialisation ─────────
    recent_orders_objs = sorted(all_orders, key=lambda o: o.order_date, reverse=True)[:8]
    recent_orders      = [o.to_dict() for o in recent_orders_objs]

    # ── Upcoming deliveries (next 7 days) — plain dicts ─────────────────────
    today_dt = datetime.date.today()
    cutoff   = today_dt + datetime.timedelta(days=7)
    upcoming = []
    for o in all_orders:
        if o.order_status in ("Pending", "In Progress"):
            try:
                d_date = datetime.datetime.strptime(o.delivery_date, "%Y-%m-%d").date()
                if today_dt <= d_date <= cutoff:
                    upcoming.append(o.to_dict())
            except ValueError:
                pass
    upcoming.sort(key=lambda d: d["delivery_date"])

    return {
        "total_orders":       total_orders,
        "pending_deliveries": pending_deliveries,
        "active_clients":     active_clients,
        "monthly_revenue":    monthly_revenue,
        "net_profit":         net_profit,
        "pending_reminders":  pending_reminders,
        "revenue_df":         revenue_df,
        "status_counts":      status_counts,
        "recent_orders":      recent_orders,   # list[dict]
        "upcoming":           upcoming,         # list[dict]
        "current_month":      current_month,
    }


data = load_dashboard_data()

# ── KPI Metric Cards ──────────────────────────────────────────────────────────
st.markdown("<div style='margin-bottom:0.25rem;'></div>", unsafe_allow_html=True)

col1, col2, col3, col4 = st.columns(4, gap="medium")

def metric_card(col, icon, icon_color, label, value, trend_text, trend_dir):
    """Render a premium glassmorphic metric card."""
    trend_class = {"up": "up", "down": "down"}.get(trend_dir, "neutral")
    trend_icon  = {"up": "↑", "down": "↓"}.get(trend_dir, "→")
    with col:
        st.markdown(
            f"""
            <div class="metric-card">
                <div class="metric-card-bg-decor"></div>
                <div class="metric-card-icon {icon_color}">{icon}</div>
                <div class="metric-card-label">{label}</div>
                <div class="metric-card-value">{value}</div>
                <span class="metric-card-trend {trend_class}">
                    {trend_icon} {trend_text}
                </span>
            </div>
            """,
            unsafe_allow_html=True,
        )

revenue_dir = "up" if data["monthly_revenue"] > 0 else "neutral"
orders_dir  = "up" if data["total_orders"]   > 0 else "neutral"
clients_dir = "up" if data["active_clients"] > 0 else "neutral"
pending_dir = "down" if data["pending_deliveries"] > 5 else (
    "up" if data["pending_deliveries"] > 0 else "neutral"
)

metric_card(col1, "📋", "blue",   "Total Orders",
            str(data["total_orders"]),
            f"{data['total_orders']} total records", orders_dir)

metric_card(col2, "💰", "green",  "Monthly Revenue",
            f"${data['monthly_revenue']:,.0f}",
            f"Net ${data['net_profit']:,.0f}", revenue_dir)

metric_card(col3, "👥", "purple", "Active Clients",
            str(data["active_clients"]),
            f"{data['active_clients']} unique", clients_dir)

metric_card(col4, "📦", "orange", "Pending Deliveries",
            str(data["pending_deliveries"]),
            f"{len(data['upcoming'])} due this week", pending_dir)

st.markdown("<div style='margin-bottom:1.5rem;'></div>", unsafe_allow_html=True)

# ── Charts Row ────────────────────────────────────────────────────────────────
chart_col1, chart_col2 = st.columns([3, 2], gap="medium")

# ── Monthly Revenue Area Chart ────────────────────────────────────────────────
with chart_col1:
    st.markdown(
        '<div class="dash-card"><div class="dash-card-header">📈 Monthly Revenue</div>',
        unsafe_allow_html=True,
    )

    revenue_df  = data["revenue_df"]
    has_revenue = revenue_df["Revenue"].sum() > 0

    if has_revenue:
        try:
            import altair as alt

            chart = (
                alt.Chart(revenue_df)
                .mark_area(
                    line={"color": "#0EA5E9", "strokeWidth": 2.5},
                    color=alt.Gradient(
                        gradient="linear",
                        stops=[
                            alt.GradientStop(color="rgba(14,165,233,0.35)", offset=0),
                            alt.GradientStop(color="rgba(14,165,233,0.0)",  offset=1),
                        ],
                        x1=1, x2=1, y1=1, y2=0,
                    ),
                    point={"color": "#0EA5E9", "size": 60, "filled": True},
                )
                .encode(
                    x=alt.X(
                        "Month:N",
                        sort=None,
                        axis=alt.Axis(
                            labelColor="#94A3B8", tickColor="#475569",
                            domainColor="#475569",
                            gridColor="rgba(255,255,255,0.05)",
                            labelFontSize=11, labelFont="Inter",
                            titleColor="#94A3B8",
                        ),
                        title="Month",
                    ),
                    y=alt.Y(
                        "Revenue:Q",
                        axis=alt.Axis(
                            labelColor="#94A3B8", tickColor="#475569",
                            domainColor="#475569",
                            gridColor="rgba(255,255,255,0.05)",
                            labelFontSize=11, labelFont="Inter",
                            format="$,.0f", titleColor="#94A3B8",
                        ),
                        title="Revenue ($)",
                    ),
                    tooltip=[
                        alt.Tooltip("Month:N",   title="Month"),
                        alt.Tooltip("Revenue:Q", title="Revenue", format="$,.2f"),
                    ],
                )
                .properties(height=240, background="transparent")
                .configure_view(strokeWidth=0, fill="transparent")
            )
            st.altair_chart(chart, use_container_width=True)

        except ImportError:
            # Altair not available — use Streamlit's built-in bar chart
            st.bar_chart(revenue_df.set_index("Month")["Revenue"])

    else:
        # Placeholder when no revenue data exists
        sample_df = pd.DataFrame({
            "Month":   ["Jan 2026","Feb 2026","Mar 2026","Apr 2026","May 2026","Jun 2026"],
            "Revenue": [1200, 1800, 1400, 2200, 1900, 2600],
        })
        try:
            import altair as alt
            chart = (
                alt.Chart(sample_df)
                .mark_area(
                    line={"color": "#475569", "strokeWidth": 2},
                    color=alt.Gradient(
                        gradient="linear",
                        stops=[
                            alt.GradientStop(color="rgba(71,85,105,0.30)", offset=0),
                            alt.GradientStop(color="rgba(71,85,105,0.0)",  offset=1),
                        ],
                        x1=1, x2=1, y1=1, y2=0,
                    ),
                )
                .encode(
                    x=alt.X("Month:N", sort=None,
                             axis=alt.Axis(labelColor="#64748B", labelFont="Inter")),
                    y=alt.Y("Revenue:Q",
                             axis=alt.Axis(labelColor="#64748B", format="$,.0f",
                                           labelFont="Inter")),
                )
                .properties(height=240, background="transparent")
                .configure_view(strokeWidth=0, fill="transparent")
            )
            st.altair_chart(chart, use_container_width=True)
        except ImportError:
            st.bar_chart(sample_df.set_index("Month"))

        st.caption("📊 Sample data shown — complete orders to see real revenue trends")

    st.markdown("</div>", unsafe_allow_html=True)

# ── Order Status Donut Chart ──────────────────────────────────────────────────
with chart_col2:
    st.markdown(
        '<div class="dash-card"><div class="dash-card-header">🍩 Order Status</div>',
        unsafe_allow_html=True,
    )

    status_df = data["status_counts"]

    try:
        import altair as alt

        STATUS_COLORS = {
            "Pending":      "#F59E0B",
            "In Progress":  "#8B5CF6",
            "Completed":    "#10B981",
            "Cancelled":    "#EF4444",
            "No Orders Yet":"#475569",
        }
        domain = status_df["Status"].tolist()
        range_ = [STATUS_COLORS.get(s, "#94A3B8") for s in domain]

        pie = (
            alt.Chart(status_df)
            .mark_arc(innerRadius=55, outerRadius=100, stroke="#0E1117", strokeWidth=3)
            .encode(
                theta=alt.Theta("Count:Q"),
                color=alt.Color(
                    "Status:N",
                    scale=alt.Scale(domain=domain, range=range_),
                    legend=alt.Legend(
                        orient="bottom",
                        labelColor="#94A3B8", labelFont="Inter",
                        labelFontSize=11, symbolSize=80,
                        titleColor="#94A3B8", columns=2,
                    ),
                ),
                tooltip=[
                    alt.Tooltip("Status:N"),
                    alt.Tooltip("Count:Q", title="Orders"),
                ],
            )
            .properties(height=240, background="transparent")
            .configure_view(strokeWidth=0, fill="transparent")
        )
        st.altair_chart(pie, use_container_width=True)

    except ImportError:
        st.bar_chart(status_df.set_index("Status")["Count"])

    st.markdown("</div>", unsafe_allow_html=True)

# ── Financial Summary Row ─────────────────────────────────────────────────────
st.markdown("<div style='margin-bottom:1rem;'></div>", unsafe_allow_html=True)

fc1, fc2, fc3 = st.columns(3, gap="medium")
with fc1:
    st.metric("💰 Monthly Income",    f"${data['monthly_revenue']:,.2f}")
with fc2:
    net = data["net_profit"]
    st.metric("📉 Net Profit",        f"${net:,.2f}", delta=f"${net:,.2f}")
with fc3:
    st.metric("🔔 Pending Reminders", str(data["pending_reminders"]))

st.markdown("<div style='margin-bottom:1.25rem;'></div>", unsafe_allow_html=True)

# ── Recent Orders Table ───────────────────────────────────────────────────────
st.markdown(
    '<div class="dash-card"><div class="dash-card-header">📋 Recent Orders</div>',
    unsafe_allow_html=True,
)

recent = data["recent_orders"]  # list of dicts

STATUS_BADGE = {
    "Pending":     "pending",
    "In Progress": "in-progress",
    "Completed":   "completed",
    "Cancelled":   "cancelled",
}

if recent:
    rows_html = ""
    for o in recent:
        badge_cls = STATUS_BADGE.get(o["order_status"], "neutral")
        rows_html += f"""
        <tr>
            <td><span style="font-family:monospace;font-size:0.8rem;
                              color:#94A3B8;">{o['order_id']}</span></td>
            <td style="font-weight:600;">{o['customer_name']}</td>
            <td>{o['dress_type']}</td>
            <td>{o['delivery_date']}</td>
            <td style="font-weight:600;">${float(o['estimated_cost']):,.0f}</td>
            <td><span class="status-badge {badge_cls}">{o['order_status']}</span></td>
        </tr>
        """

    st.markdown(
        f"""
        <div style="overflow-x:auto;">
        <table class="orders-table">
            <thead>
                <tr>
                    <th>Order ID</th><th>Customer</th><th>Dress Type</th>
                    <th>Delivery Date</th><th>Cost</th><th>Status</th>
                </tr>
            </thead>
            <tbody>{rows_html}</tbody>
        </table>
        </div>
        """,
        unsafe_allow_html=True,
    )
else:
    st.markdown(
        """
        <div style="text-align:center;padding:2rem;color:#64748B;font-size:0.9rem;">
            No orders recorded yet. Add your first order in the Orders page.
        </div>
        """,
        unsafe_allow_html=True,
    )

st.markdown("</div>", unsafe_allow_html=True)
st.markdown("<div style='margin-bottom:1.25rem;'></div>", unsafe_allow_html=True)

# ── Upcoming Deliveries ───────────────────────────────────────────────────────
st.markdown(
    """
    <div class="dash-card">
        <div class="dash-card-header">🚚 Upcoming Deliveries
            <span style="font-size:0.78rem;color:#94A3B8;font-weight:500;">
                (Next 7 Days)
            </span>
        </div>
    """,
    unsafe_allow_html=True,
)

upcoming = data["upcoming"]  # list of dicts

if upcoming:
    uc1, uc2 = st.columns(2, gap="medium")
    for i, o in enumerate(upcoming):
        col = uc1 if i % 2 == 0 else uc2
        today_dt = datetime.date.today()
        try:
            d_date    = datetime.datetime.strptime(o["delivery_date"], "%Y-%m-%d").date()
            days_left = (d_date - today_dt).days
        except ValueError:
            days_left = 0

        urgency_color = (
            "#EF4444" if days_left <= 1 else
            "#F59E0B" if days_left <= 3 else
            "#10B981"
        )

        with col:
            st.markdown(
                f"""
                <div class="info-card">
                    <div style="display:flex;justify-content:space-between;
                                align-items:flex-start;">
                        <div>
                            <div class="info-card-title">{o['customer_name']}</div>
                            <div class="info-card-sub">
                                {o['dress_type']} &nbsp;·&nbsp; {o['order_id']}
                            </div>
                        </div>
                        <div style="text-align:right;">
                            <div style="font-size:0.85rem;font-weight:700;
                                        color:{urgency_color};">
                                {days_left}d left
                            </div>
                            <div class="info-card-sub">{o['delivery_date']}</div>
                        </div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
else:
    st.markdown(
        """
        <div style="text-align:center;padding:1.5rem;color:#64748B;font-size:0.9rem;">
            🎉 No deliveries due in the next 7 days — you're all caught up!
        </div>
        """,
        unsafe_allow_html=True,
    )

st.markdown("</div>", unsafe_allow_html=True)
