import streamlit as st
import sys
import os
import logging
import pandas as pd
from datetime import datetime

# Ensure project root is on path
_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)


from agents.order_agent import OrderAgent, OrderValidationError, OrderNotFoundError
from frontend.app import check_auth, render_sidebar

check_auth()
#render_sidebar()

st.title("📋 Order Management")

order_agent = OrderAgent()

# Sub-tab structure
tabs = st.tabs(["View Orders", "Add New Order", "Update Order Status"])

# Tab 1: View / Search Orders
with tabs[0]:
    st.subheader("Order Database")
    
    # Search controls
    search_query = st.text_input("Search orders by Customer Name or Order ID")
    
    orders = order_agent.view_order_history()
    if search_query:
        # filter by query
        query = search_query.lower().strip()
        orders = [
            o for o in orders 
            if query in o.customer_name.lower() or query in o.order_id.lower()
        ]
        
    if orders:
        data = [o.to_dict() for o in orders]
        st.dataframe(pd.DataFrame(data), use_container_width=True)
    else:
        st.write("No matching orders found.")

# Tab 2: Add New Order
with tabs[1]:
    st.subheader("Record a New Tailoring Order")
    with st.form("add_order_form", clear_on_submit=True):
        customer_name = st.text_input("Customer Name")
        phone_number = st.text_input("Phone Number")
        dress_type = st.selectbox("Dress Type", ["Shirt", "Trouser", "Suit", "Gown", "Kurta", "Sherwani"])
        order_date = st.date_input("Order Date", value=datetime.today())
        delivery_date = st.date_input("Target Delivery Date", value=datetime.today())
        estimated_cost = st.number_input("Estimated Stitching Cost ($)", min_value=0.0, step=10.0)
        submitted = st.form_submit_button("Submit Order")
        
        if submitted:
            try:
                new_order = order_agent.add_order(
                    customer_name=customer_name,
                    phone_number=phone_number,
                    dress_type=dress_type,
                    order_date=order_date.strftime("%Y-%m-%d"),
                    delivery_date=delivery_date.strftime("%Y-%m-%d"),
                    estimated_cost=estimated_cost
                )
                st.success(f"Successfully recorded Order {new_order.order_id} for {customer_name}!")
            except OrderValidationError as e:
                st.error(f"Validation Error: {e}")
            except Exception as e:
                st.error(f"Failed to save order: {e}")

# Tab 3: Update Order Status / Cancel
with tabs[2]:
    st.subheader("Manage Order Progress")
    order_id = st.text_input("Enter Order ID to modify (e.g. ORD-001)")
    new_status = st.selectbox("Select New Status", ["Pending", "In Progress", "Completed", "Cancelled"])
    
    col_btn1, col_btn2 = st.columns(2)
    with col_btn1:
        if st.button("Update Status"):
            if order_id:
                try:
                    updated = order_agent.update_order_status(order_id, new_status)
                    st.success(f"Order {order_id} status updated to {updated.order_status}!")
                except OrderNotFoundError as e:
                    st.error(str(e))
                except OrderValidationError as e:
                    st.error(str(e))
            else:
                st.warning("Please provide a valid Order ID.")
    with col_btn2:
        if st.button("Cancel Order", type="primary"):
            if order_id:
                try:
                    cancelled = order_agent.cancel_order(order_id)
                    st.success(f"Order {order_id} has been marked as Cancelled.")
                except Exception as e:
                    st.error(str(e))
            else:
                st.warning("Please provide a valid Order ID.")
