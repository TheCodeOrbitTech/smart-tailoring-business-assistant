import streamlit as st
import sys
import os
import pandas as pd
from datetime import datetime

# Ensure project root is on path
_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)


from agents.reminder_agent import ReminderAgent, ReminderValidationError, ReminderNotFoundError
from frontend.app import check_auth, render_sidebar

check_auth()
render_sidebar()

st.title("🔔 Delivery Reminders")

reminder_agent = ReminderAgent()

tabs = st.tabs(["Active Reminders", "Overdue & Upcoming Deliveries", "Create Manual Reminder"])

# Active Reminders
with tabs[0]:
    st.subheader("Pending Customer Notifications")
    
    # Reload fresh list
    reminder_agent.load_reminders()
    reminders = reminder_agent.reminders
    
    if reminders:
        # Create action interactive table
        for rem in reminders:
            col_msg, col_status, col_act = st.columns([6, 2, 2])
            with col_msg:
                st.write(f"**{rem.customer_name}** ({rem.delivery_date}): {rem.reminder_message}")
            with col_status:
                st.write(f"Status: `{rem.reminder_status}`")
            with col_act:
                if rem.reminder_status == "Pending":
                    if st.button("Mark Completed", key=f"btn_comp_{rem.reminder_id}"):
                        try:
                            reminder_agent.update_reminder_status(rem.reminder_id, "Sent")
                            st.success(f"Reminder {rem.reminder_id} completed!")
                            st.rerun()
                        except Exception as e:
                            st.error(str(e))
    else:
        st.write("No active reminders found.")

# Overdue & Upcoming Deliveries
with tabs[1]:
    st.subheader("Deadline Check")
    
    col1, col2 = st.columns(2)
    with col1:
        st.markdown("### ⚠️ Overdue Deliveries")
        try:
            overdue = reminder_agent.identify_overdue_deliveries()
            if overdue:
                overdue_data = [o.to_dict() for o in overdue]
                st.dataframe(pd.DataFrame(overdue_data), use_container_width=True)
            else:
                st.write("No overdue deliveries! Good job.")
        except Exception as e:
            st.error(str(e))
            
    with col2:
        st.markdown("### 📅 Upcoming Due (Next 3 Days)")
        try:
            upcoming = reminder_agent.show_upcoming_deliveries()
            if upcoming:
                upcoming_data = [o.to_dict() for o in upcoming]
                st.dataframe(pd.DataFrame(upcoming_data), use_container_width=True)
            else:
                st.write("No deliveries scheduled within the next 3 days.")
        except Exception as e:
            st.error(str(e))

# Manual reminder creation
with tabs[2]:
    st.subheader("Generate manual notification")
    order_id = st.text_input("Enter Order ID to issue reminder")
    
    if st.button("Generate Reminder"):
        if order_id:
            try:
                new_rem = reminder_agent.generate_delivery_reminder(order_id.strip())
                st.success(f"Generated Reminder {new_rem.reminder_id} for order {order_id}!")
                st.write(new_rem.reminder_message)
            except Exception as e:
                st.error(f"Error generating reminder: {e}")
        else:
            st.warning("Please specify an Order ID.")
