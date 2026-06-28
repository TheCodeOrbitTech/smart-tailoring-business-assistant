import streamlit as st
import sys
import os
import pandas as pd

# Ensure project root is on path
_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)


from agents.cost_agent import CostAgent, CostValidationError, InvoiceNotFoundError
from frontend.app import check_auth, render_sidebar

check_auth()
#render_sidebar()

st.title("🧾 Cost Estimation & Invoices")

cost_agent = CostAgent()

tabs = st.tabs(["Stitching Cost Calculator", "Generate Invoice", "View Invoices"])

# Stitching Cost Calculator
with tabs[0]:
    st.subheader("Estimate Tailoring Costs")
    dress_type = st.selectbox("Dress Type", list(CostAgent.BASE_COSTS.keys()))
    fabric_type = st.selectbox("Fabric Type", list(CostAgent.FABRIC_SURCHARGES.keys()))
    embroidery_level = st.selectbox("Embroidery Complexity", list(CostAgent.EMBROIDERY_SURCHARGES.keys()))
    customization_level = st.selectbox("Customization Tier", list(CostAgent.CUSTOMIZATION_SURCHARGES.keys()))
    
    if st.button("Estimate stitching Cost"):
        try:
            estimate = cost_agent.calculate_cost(dress_type, fabric_type, embroidery_level, customization_level)
            st.success(f"Estimated Total: **${estimate['total_cost']:.2f}**")
            
            # Show Breakdown table
            breakdown = {
                "Item": ["Base Stitching Fee", "Fabric Surcharge", "Embroidery Surcharge", "Customization Surcharge", "Estimated Total Cost"],
                "Amount": [
                    f"${CostAgent.BASE_COSTS[dress_type]:.2f}",
                    f"${CostAgent.FABRIC_SURCHARGES[fabric_type]:.2f}",
                    f"${CostAgent.EMBROIDERY_SURCHARGES[embroidery_level]:.2f}",
                    f"${CostAgent.CUSTOMIZATION_SURCHARGES[customization_level]:.2f}",
                    f"${estimate['total_cost']:.2f}"
                ]
            }
            st.table(pd.DataFrame(breakdown))
        except CostValidationError as e:
            st.error(str(e))

# Generate Invoice
with tabs[1]:
    st.subheader("Record Invoice & Receipt")
    with st.form("invoice_form", clear_on_submit=True):
        customer_name = st.text_input("Customer Name")
        dress_type = st.selectbox("Dress Type", list(CostAgent.BASE_COSTS.keys()), key="inv_dress")
        fabric_type = st.selectbox("Fabric Type", list(CostAgent.FABRIC_SURCHARGES.keys()), key="inv_fabric")
        embroidery_level = st.selectbox("Embroidery", list(CostAgent.EMBROIDERY_SURCHARGES.keys()), key="inv_emb")
        customization_level = st.selectbox("Customization", list(CostAgent.CUSTOMIZATION_SURCHARGES.keys()), key="inv_cust")
        submitted = st.form_submit_button("Generate Invoice")
        
        if submitted:
            try:
                invoice = cost_agent.generate_invoice(
                    customer_name=customer_name,
                    dress_type=dress_type,
                    fabric_type=fabric_type,
                    embroidery_level=embroidery_level,
                    customization_level=customization_level
                )
                st.success(f"Successfully generated invoice **{invoice.invoice_id}** for {customer_name}!")
                st.json(invoice.to_dict())
            except CostValidationError as e:
                st.error(str(e))
            except Exception as e:
                st.error(f"Failed to save invoice: {e}")

# View Invoices
with tabs[2]:
    st.subheader("Past Invoices")
    invoices = cost_agent.list_invoices()
    if invoices:
        data = [i.to_dict() for i in invoices]
        st.dataframe(pd.DataFrame(data), use_container_width=True)
    else:
        st.write("No saved invoices found.")
