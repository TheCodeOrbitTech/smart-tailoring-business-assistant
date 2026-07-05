"""
Orders page — Smart Tailoring Business Assistant.

Allows users to view/search existing orders, create new orders,
and update or cancel order statuses.

All business logic and validation is handled by the OrderAgent; this module
only provides the UI presentation layer.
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

from agents.order_agent import OrderAgent, OrderValidationError, OrderNotFoundError
from frontend.app import check_auth, render_sidebar, load_global_css

logger = logging.getLogger("smart-tailoring-assistant.orders")

# ── Auth & Styling ────────────────────────────────────────────────────────────
check_auth()
render_sidebar()
load_global_css()

# ── Page header ───────────────────────────────────────────────────────────────
st.markdown(
    """
    <div class="page-title">📋 Order Management</div>
    <div class="page-subtitle">View, create, and manage tailoring orders</div>
    """,
    unsafe_allow_html=True,
)

order_agent = OrderAgent()

# ── Tabs ──────────────────────────────────────────────────────────────────────
tabs = st.tabs(["🔍 View Orders", "➕ Add New Order", "✏️ Update Status"])

# ── Tab 1: View / Search Orders ───────────────────────────────────────────────
with tabs[0]:
    st.subheader("Order Database")

    search_query = st.text_input(
        "Search orders",
        placeholder="Search by Customer Name or Order ID…",
        label_visibility="collapsed",
    )

    orders = order_agent.view_order_history()

    if search_query:
        query = search_query.lower().strip()
        orders = [
            o for o in orders
            if query in o.customer_name.lower() or query in o.order_id.lower()
        ]

    if orders:
        data = [o.to_dict() for o in orders]
        st.dataframe(pd.DataFrame(data), use_container_width=True, hide_index=True)
        st.caption(f"Showing {len(orders)} order(s)")
    else:
        st.markdown(
            """
            <div style="text-align:center;padding:2.5rem;color:#64748B;
                        background:rgba(30,41,59,0.5);border-radius:12px;
                        border:1px solid rgba(255,255,255,0.06);margin-top:1rem;">
                <div style="font-size:2rem;margin-bottom:0.5rem;">📭</div>
                <div style="font-size:0.95rem;font-weight:600;">No orders found</div>
                <div style="font-size:0.82rem;margin-top:0.25rem;">
                    Try adjusting your search, or add a new order.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

# ── Tab 2: Add New Order ──────────────────────────────────────────────────────
with tabs[1]:
    st.subheader("Record a New Tailoring Order")

    with st.form("add_order_form", clear_on_submit=True):
        col_a, col_b = st.columns(2)
        with col_a:
            customer_name = st.text_input("Customer Name", placeholder="e.g. Ayesha Khan")
            phone_number  = st.text_input("Phone Number",  placeholder="e.g. +92-300-1234567")
            dress_type    = st.selectbox(
                "Dress Type",
                ["Shirt", "Trouser", "Suit", "Gown", "Kurta", "Sherwani"],
            )
        with col_b:
            order_date      = st.date_input("Order Date",             value=datetime.today())
            delivery_date   = st.date_input("Target Delivery Date",   value=datetime.today())
            estimated_cost  = st.number_input(
                "Estimated Stitching Cost ($)", min_value=0.0, step=10.0
            )

        submitted = st.form_submit_button("Submit Order", use_container_width=True)

        if submitted:
            try:
                new_order = order_agent.add_order(
                    customer_name=customer_name,
                    phone_number=phone_number,
                    dress_type=dress_type,
                    order_date=order_date.strftime("%Y-%m-%d"),
                    delivery_date=delivery_date.strftime("%Y-%m-%d"),
                    estimated_cost=estimated_cost,
                )
                st.success(
                    f"✅ Order **{new_order.order_id}** recorded successfully for {customer_name}!"
                )
            except OrderValidationError as e:
                st.error(f"Validation Error: {e}")
            except Exception as e:
                st.error(f"Failed to save order: {e}")

# ── Tab 3: Update Order Status / Cancel ───────────────────────────────────────
with tabs[2]:
    st.subheader("Manage Order Progress")

    col_in1, col_in2 = st.columns(2)
    with col_in1:
        order_id   = st.text_input("Order ID", placeholder="e.g. ORD-001")
    with col_in2:
        new_status = st.selectbox(
            "New Status",
            ["Pending", "In Progress", "Completed", "Cancelled"],
        )

    st.markdown("<div style='margin-top:0.5rem;'></div>", unsafe_allow_html=True)
    col_btn1, col_btn2, _ = st.columns([1, 1, 2])

    with col_btn1:
        if st.button("✅ Update Status", use_container_width=True):
            if order_id:
                try:
                    updated = order_agent.update_order_status(order_id.strip(), new_status)
                    st.success(
                        f"Order **{order_id}** status updated to **{updated.order_status}**!"
                    )
                except OrderNotFoundError as e:
                    st.error(str(e))
                except OrderValidationError as e:
                    st.error(str(e))
            else:
                st.warning("Please provide a valid Order ID.")

    with col_btn2:
        if st.button("❌ Cancel Order", use_container_width=True):
            if order_id:
                try:
                    order_agent.cancel_order(order_id.strip())
                    st.success(f"Order **{order_id}** has been cancelled.")
                except Exception as e:
                    st.error(str(e))
            else:
                st.warning("Please provide a valid Order ID.")
