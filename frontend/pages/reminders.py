"""
Reminders page — Smart Tailoring Business Assistant.

Provides three tabs:
  1. Active Reminders           — list pending reminders with mark-complete action.
  2. Overdue & Upcoming         — identify overdue and upcoming deliveries.
  3. Create Manual Reminder     — generate a delivery reminder by Order ID.

All reminder logic is handled by the ReminderAgent; this module is UI-only.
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

from agents.reminder_agent import ReminderAgent, ReminderValidationError, ReminderNotFoundError
from frontend.app import check_auth, render_sidebar, load_global_css

logger = logging.getLogger("smart-tailoring-assistant.reminders")

# ── Auth & Styling ────────────────────────────────────────────────────────────
check_auth()
render_sidebar()
load_global_css()

# ── Page header ───────────────────────────────────────────────────────────────
st.markdown(
    """
    <div class="page-title">🔔 Delivery Reminders</div>
    <div class="page-subtitle">Manage customer notifications and delivery deadlines</div>
    """,
    unsafe_allow_html=True,
)

reminder_agent = ReminderAgent()

# ── Tabs ──────────────────────────────────────────────────────────────────────
tabs = st.tabs([
    "🔔 Active Reminders",
    "⚠️ Overdue & Upcoming",
    "➕ Create Manual Reminder",
])

# ── Tab 1: Active Reminders ───────────────────────────────────────────────────
with tabs[0]:
    st.subheader("Pending Customer Notifications")

    reminder_agent.load_reminders()
    reminders = reminder_agent.reminders

    if reminders:
        for rem in reminders:
            col_msg, col_status, col_act = st.columns([6, 2, 2])

            with col_msg:
                st.markdown(
                    f"""
                    <div style="padding:0.1rem 0;">
                        <div style="font-weight:600;color:#F1F5F9;font-size:0.92rem;">
                            {rem.customer_name}
                            <span style="color:#94A3B8;font-weight:400;
                                         font-size:0.82rem;margin-left:0.4rem;">
                                ({rem.delivery_date})
                            </span>
                        </div>
                        <div style="color:#94A3B8;font-size:0.82rem;margin-top:0.15rem;">
                            {rem.reminder_message}
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

            with col_status:
                badge_cls = "pending" if rem.reminder_status == "Pending" else "completed"
                st.markdown(
                    f'<span class="status-badge {badge_cls}">{rem.reminder_status}</span>',
                    unsafe_allow_html=True,
                )

            with col_act:
                if rem.reminder_status == "Pending":
                    if st.button("✅ Done", key=f"btn_comp_{rem.reminder_id}"):
                        try:
                            reminder_agent.update_reminder_status(rem.reminder_id, "Sent")
                            st.success(f"Reminder {rem.reminder_id} marked as completed!")
                            st.rerun()
                        except Exception as e:
                            st.error(str(e))

            st.markdown(
                "<hr style='border-color:rgba(255,255,255,0.05);margin:0.5rem 0;'>",
                unsafe_allow_html=True,
            )
    else:
        st.markdown(
            """
            <div style="text-align:center;padding:2rem;color:#64748B;
                        background:rgba(30,41,59,0.5);border-radius:12px;
                        border:1px solid rgba(255,255,255,0.06);margin-top:1rem;">
                <div style="font-size:2rem;margin-bottom:0.5rem;">🔕</div>
                <div style="font-size:0.95rem;font-weight:600;">No active reminders</div>
                <div style="font-size:0.82rem;margin-top:0.25rem;">
                    All caught up! No pending customer notifications.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

# ── Tab 2: Overdue & Upcoming Deliveries ─────────────────────────────────────
with tabs[1]:
    st.subheader("Deadline Check")

    col1, col2 = st.columns(2)

    with col1:
        st.markdown(
            """
            <div style="font-size:0.95rem;font-weight:700;color:#EF4444;
                        margin-bottom:0.75rem;display:flex;align-items:center;gap:0.4rem;">
                ⚠️ Overdue Deliveries
            </div>
            """,
            unsafe_allow_html=True,
        )
        try:
            overdue = reminder_agent.identify_overdue_deliveries()
            if overdue:
                overdue_data = [o.to_dict() for o in overdue]
                st.dataframe(
                    pd.DataFrame(overdue_data), use_container_width=True, hide_index=True
                )
                st.caption(f"{len(overdue)} overdue order(s)")
            else:
                st.markdown(
                    """
                    <div class="info-card" style="text-align:center;">
                        <div style="font-size:1.5rem;">🎉</div>
                        <div class="info-card-sub" style="margin-top:0.3rem;">
                            No overdue deliveries — great work!
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
        except Exception as e:
            st.error(str(e))

    with col2:
        st.markdown(
            """
            <div style="font-size:0.95rem;font-weight:700;color:#0EA5E9;
                        margin-bottom:0.75rem;display:flex;align-items:center;gap:0.4rem;">
                📅 Upcoming Due (Next 3 Days)
            </div>
            """,
            unsafe_allow_html=True,
        )
        try:
            upcoming = reminder_agent.show_upcoming_deliveries()
            if upcoming:
                upcoming_data = [o.to_dict() for o in upcoming]
                st.dataframe(
                    pd.DataFrame(upcoming_data), use_container_width=True, hide_index=True
                )
                st.caption(f"{len(upcoming)} upcoming delivery/ies")
            else:
                st.markdown(
                    """
                    <div class="info-card" style="text-align:center;">
                        <div style="font-size:1.5rem;">✨</div>
                        <div class="info-card-sub" style="margin-top:0.3rem;">
                            No deliveries due in the next 3 days.
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
        except Exception as e:
            st.error(str(e))

# ── Tab 3: Create Manual Reminder ─────────────────────────────────────────────
with tabs[2]:
    st.subheader("Generate Manual Notification")

    col_rem, _ = st.columns([1, 2])
    with col_rem:
        order_id = st.text_input(
            "Order ID",
            placeholder="e.g. ORD-001",
        )

    if st.button("🔔 Generate Reminder", use_container_width=False):
        if order_id:
            try:
                new_rem = reminder_agent.generate_delivery_reminder(order_id.strip())
                st.success(
                    f"✅ Generated Reminder **{new_rem.reminder_id}** for order **{order_id}**!"
                )
                st.markdown(
                    f"""
                    <div class="info-card" style="margin-top:0.75rem;">
                        <div style="font-size:0.82rem;font-weight:600;color:#0EA5E9;
                                    margin-bottom:0.4rem;">Reminder Message</div>
                        <div style="color:#F1F5F9;font-size:0.9rem;">{new_rem.reminder_message}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
            except Exception as e:
                st.error(f"Error generating reminder: {e}")
        else:
            st.warning("Please specify an Order ID.")
