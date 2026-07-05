"""
Measurements page — Smart Tailoring Business Assistant.

Allows users to look up existing customer measurement profiles by phone number
and to record new measurement profiles.

All business logic and data validation is handled by the MeasurementAgent;
this module only provides the UI presentation layer.
"""

import streamlit as st
import sys
import os
import logging
import pandas as pd

# ── Path setup ────────────────────────────────────────────────────────────────
_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

from agents.measurement_agent import (
    MeasurementAgent,
    MeasurementValidationError,
    MeasurementNotFoundError,
)
from frontend.app import check_auth, render_sidebar, load_global_css

logger = logging.getLogger("smart-tailoring-assistant.measurements")

# ── Auth & Styling ────────────────────────────────────────────────────────────
check_auth()
render_sidebar()
load_global_css()

# ── Page header ───────────────────────────────────────────────────────────────
st.markdown(
    """
    <div class="page-title">📏 Customer Measurements</div>
    <div class="page-subtitle">Look up and record customer body measurement profiles</div>
    """,
    unsafe_allow_html=True,
)

measurement_agent = MeasurementAgent()

# ── Tabs ──────────────────────────────────────────────────────────────────────
tabs = st.tabs(["🔍 Find Profile", "➕ New Measurement Profile"])

# ── Tab 1: Find Profile ───────────────────────────────────────────────────────
with tabs[0]:
    st.subheader("Look Up Measurements")

    phone_search = st.text_input(
        "Customer Phone Number",
        placeholder="Enter phone number to search…",
    )

    if phone_search:
        try:
            profile = measurement_agent.get_measurement_by_phone(phone_search.strip())

            # Profile found — display in styled card
            st.markdown(
                f"""
                <div class="info-card" style="margin-bottom:1.25rem;">
                    <div style="display:flex;align-items:center;gap:0.75rem;">
                        <div style="width:48px;height:48px;border-radius:50%;
                                    background:linear-gradient(135deg,#0EA5E9,#0284C7);
                                    display:flex;align-items:center;justify-content:center;
                                    font-size:1.4rem;color:#fff;font-weight:700;flex-shrink:0;">
                            {profile.customer_name[0].upper()}
                        </div>
                        <div>
                            <div style="font-size:1rem;font-weight:700;color:#F1F5F9;">
                                {profile.customer_name}
                            </div>
                            <div style="font-size:0.82rem;color:#94A3B8;">
                                📞 {profile.phone_number}
                            </div>
                        </div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

            # Measurement metrics
            m1, m2, m3 = st.columns(3)
            with m1:
                st.metric("Bust / Chest",    f'{profile.bust}"')
                st.metric("Waist",           f'{profile.waist}"')
            with m2:
                st.metric("Hip",             f'{profile.hip}"')
                st.metric("Shoulder Width",  f'{profile.shoulder}"')
            with m3:
                st.metric("Sleeve Length",   f'{profile.sleeve_length}"')
                st.metric("Neck Size",       f'{profile.neck_size}"')

            if profile.notes:
                st.markdown("<div style='margin-top:0.75rem;'></div>", unsafe_allow_html=True)
                st.text_area("Tailoring Notes", profile.notes, disabled=True, height=100)

        except MeasurementNotFoundError:
            st.error("No measurement profile found for this phone number.")
        except Exception as e:
            st.error(f"Error: {e}")

# ── Tab 2: New Measurement Profile ────────────────────────────────────────────
with tabs[1]:
    st.subheader("Record New Measurement Profile")

    with st.form("new_measurement_form", clear_on_submit=True):
        col_top1, col_top2 = st.columns(2)
        with col_top1:
            customer_name = st.text_input("Customer Name", placeholder="e.g. Fatima Ali")
        with col_top2:
            phone_number  = st.text_input("Phone Number",  placeholder="e.g. +92-300-9876543")

        st.markdown(
            "<div style='font-size:0.82rem;font-weight:600;color:#94A3B8;"
            "text-transform:uppercase;letter-spacing:0.07em;margin:0.75rem 0 0.4rem;'>Body Measurements (inches)</div>",
            unsafe_allow_html=True,
        )

        col_m1, col_m2 = st.columns(2)
        with col_m1:
            bust          = st.number_input("Bust / Chest (inches)",  min_value=0.0, step=0.5)
            waist         = st.number_input("Waist (inches)",          min_value=0.0, step=0.5)
            hip           = st.number_input("Hip (inches)",            min_value=0.0, step=0.5)
        with col_m2:
            shoulder      = st.number_input("Shoulder Width (inches)", min_value=0.0, step=0.5)
            sleeve_length = st.number_input("Sleeve Length (inches)",  min_value=0.0, step=0.5)
            neck_size     = st.number_input("Neck Size (inches)",      min_value=0.0, step=0.5)

        notes = st.text_area("Tailoring Notes / Fit Specifications", placeholder="e.g. slightly loose on the left shoulder")

        submitted = st.form_submit_button("💾 Save Measurements", use_container_width=True)

        if submitted:
            try:
                new_m = measurement_agent.add_measurement(
                    customer_name=customer_name,
                    phone_number=phone_number,
                    bust=bust,
                    waist=waist,
                    hip=hip,
                    shoulder=shoulder,
                    sleeve_length=sleeve_length,
                    neck_size=neck_size,
                    notes=notes,
                )
                st.success(
                    f"✅ Measurements saved successfully for **{customer_name}**!"
                )
            except MeasurementValidationError as e:
                st.error(f"Validation Error: {e}")
            except Exception as e:
                st.error(f"Failed to save profile: {e}")
