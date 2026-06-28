import streamlit as st
import sys
import os
import pandas as pd

# Ensure project root is on path
_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)


from agents.measurement_agent import MeasurementAgent, MeasurementValidationError, MeasurementNotFoundError
from frontend.app import check_auth, render_sidebar

check_auth()
#render_sidebar()

st.title("📏 Customer Measurements")

measurement_agent = MeasurementAgent()

tabs = st.tabs(["Find Profile", "New Measurement Profile"])

# Tab 1: Find Profile
with tabs[0]:
    st.subheader("Look Up Measurements")
    phone_search = st.text_input("Enter customer phone number to search")
    
    if phone_search:
        try:
            profile = measurement_agent.get_measurement_by_phone(phone_search.strip())
            st.success(f"Profile found for: **{profile.customer_name}**")
            
            # Display metrics nicely
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Bust / Chest", f"{profile.bust}\"")
                st.metric("Waist", f"{profile.waist}\"")
            with col2:
                st.metric("Hip", f"{profile.hip}\"")
                st.metric("Shoulder Width", f"{profile.shoulder}\"")
            with col3:
                st.metric("Sleeve Length", f"{profile.sleeve_length}\"")
                st.metric("Neck Size", f"{profile.neck_size}\"")
                
            st.text_area("Customer Notes", profile.notes, disabled=True)
        except MeasurementNotFoundError:
            st.error("No measurement profile found for this phone number.")
        except Exception as e:
            st.error(f"Error: {e}")

# Tab 2: New Profile
with tabs[1]:
    st.subheader("Record New Profile measurements")
    with st.form("new_measurement_form", clear_on_submit=True):
        customer_name = st.text_input("Customer Name")
        phone_number = st.text_input("Phone Number")
        
        col_m1, col_m2 = st.columns(2)
        with col_m1:
            bust = st.number_input("Bust / Chest (inches)", min_value=0.0, step=0.5)
            waist = st.number_input("Waist (inches)", min_value=0.0, step=0.5)
            hip = st.number_input("Hip (inches)", min_value=0.0, step=0.5)
        with col_m2:
            shoulder = st.number_input("Shoulder Width (inches)", min_value=0.0, step=0.5)
            sleeve_length = st.number_input("Sleeve Length (inches)", min_value=0.0, step=0.5)
            neck_size = st.number_input("Neck Size (inches)", min_value=0.0, step=0.5)
            
        notes = st.text_area("Tailoring notes / fit specifications")
        submitted = st.form_submit_button("Save Measurements")
        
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
                    notes=notes
                )
                st.success(f"Saved measurements for {customer_name} successfully!")
            except MeasurementValidationError as e:
                st.error(f"Validation Error: {e}")
            except Exception as e:
                st.error(f"Failed to save profile: {e}")
