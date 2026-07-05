"""
Invoices page — Smart Tailoring Business Assistant.

Provides three tabs:
  1. Stitching Cost Calculator  — estimate cost from fabric/style/embroidery inputs.
  2. Generate Invoice           — create and persist an invoice record.
  3. View Invoices              — browse all past invoice records.

All business logic is handled by the CostAgent; this module is UI-only.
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

from agents.cost_agent import CostAgent, CostValidationError, InvoiceNotFoundError
from frontend.app import check_auth, render_sidebar, load_global_css

logger = logging.getLogger("smart-tailoring-assistant.invoices")

# ── Auth & Styling ────────────────────────────────────────────────────────────
check_auth()
render_sidebar()
load_global_css()

# ── Page header ───────────────────────────────────────────────────────────────
st.markdown(
    """
    <div class="page-title">🧾 Cost Estimation & Invoices</div>
    <div class="page-subtitle">Calculate stitching costs and manage invoice records</div>
    """,
    unsafe_allow_html=True,
)

cost_agent = CostAgent()

# ── Tabs ──────────────────────────────────────────────────────────────────────
tabs = st.tabs(["🧮 Stitching Cost Calculator", "📄 Generate Invoice", "📁 View Invoices"])

# ── Tab 1: Cost Calculator ────────────────────────────────────────────────────
with tabs[0]:
    st.subheader("Estimate Tailoring Costs")

    col_c1, col_c2 = st.columns(2)
    with col_c1:
        dress_type          = st.selectbox("Dress Type",            list(CostAgent.BASE_COSTS.keys()))
        fabric_type         = st.selectbox("Fabric Type",           list(CostAgent.FABRIC_SURCHARGES.keys()))
    with col_c2:
        embroidery_level    = st.selectbox("Embroidery Complexity", list(CostAgent.EMBROIDERY_SURCHARGES.keys()))
        customization_level = st.selectbox("Customization Tier",    list(CostAgent.CUSTOMIZATION_SURCHARGES.keys()))

    if st.button("📊 Estimate Stitching Cost", use_container_width=False):
        try:
            estimate = cost_agent.calculate_cost(
                dress_type, fabric_type, embroidery_level, customization_level
            )

            # Highlight total cost
            st.markdown(
                f"""
                <div class="info-card" style="text-align:center;padding:1.5rem;margin:1rem 0;">
                    <div style="font-size:0.82rem;font-weight:600;color:#94A3B8;
                                text-transform:uppercase;letter-spacing:0.08em;margin-bottom:0.4rem;">
                        Estimated Total
                    </div>
                    <div style="font-size:2.5rem;font-weight:800;color:#0EA5E9;
                                letter-spacing:-0.03em;">
                        ${estimate['total_cost']:.2f}
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

            # Breakdown table
            breakdown = {
                "Item": [
                    "Base Stitching Fee",
                    "Fabric Surcharge",
                    "Embroidery Surcharge",
                    "Customization Surcharge",
                    "Estimated Total Cost",
                ],
                "Amount": [
                    f"${CostAgent.BASE_COSTS[dress_type]:.2f}",
                    f"${CostAgent.FABRIC_SURCHARGES[fabric_type]:.2f}",
                    f"${CostAgent.EMBROIDERY_SURCHARGES[embroidery_level]:.2f}",
                    f"${CostAgent.CUSTOMIZATION_SURCHARGES[customization_level]:.2f}",
                    f"${estimate['total_cost']:.2f}",
                ],
            }
            st.table(pd.DataFrame(breakdown))

        except CostValidationError as e:
            st.error(str(e))

# ── Tab 2: Generate Invoice ───────────────────────────────────────────────────
with tabs[1]:
    st.subheader("Record Invoice & Receipt")

    with st.form("invoice_form", clear_on_submit=True):
        customer_name = st.text_input("Customer Name", placeholder="e.g. Zara Ahmed")

        col_i1, col_i2 = st.columns(2)
        with col_i1:
            dress_type_inv          = st.selectbox("Dress Type",            list(CostAgent.BASE_COSTS.keys()),             key="inv_dress")
            fabric_type_inv         = st.selectbox("Fabric Type",           list(CostAgent.FABRIC_SURCHARGES.keys()),      key="inv_fabric")
        with col_i2:
            embroidery_level_inv    = st.selectbox("Embroidery",            list(CostAgent.EMBROIDERY_SURCHARGES.keys()),  key="inv_emb")
            customization_level_inv = st.selectbox("Customization",         list(CostAgent.CUSTOMIZATION_SURCHARGES.keys()), key="inv_cust")

        submitted = st.form_submit_button("🧾 Generate Invoice", use_container_width=True)

        if submitted:
            try:
                invoice = cost_agent.generate_invoice(
                    customer_name=customer_name,
                    dress_type=dress_type_inv,
                    fabric_type=fabric_type_inv,
                    embroidery_level=embroidery_level_inv,
                    customization_level=customization_level_inv,
                )
                st.success(
                    f"✅ Invoice **{invoice.invoice_id}** generated for {customer_name}!"
                )
                st.json(invoice.to_dict())
            except CostValidationError as e:
                st.error(str(e))
            except Exception as e:
                st.error(f"Failed to save invoice: {e}")

# ── Tab 3: View Invoices ──────────────────────────────────────────────────────
with tabs[2]:
    st.subheader("Past Invoices")

    invoices = cost_agent.list_invoices()
    if invoices:
        data = [i.to_dict() for i in invoices]
        st.dataframe(pd.DataFrame(data), use_container_width=True, hide_index=True)
        st.caption(f"Total: {len(invoices)} invoice(s)")
    else:
        st.markdown(
            """
            <div style="text-align:center;padding:2rem;color:#64748B;
                        background:rgba(30,41,59,0.5);border-radius:12px;
                        border:1px solid rgba(255,255,255,0.06);margin-top:1rem;">
                <div style="font-size:2rem;margin-bottom:0.5rem;">🗒️</div>
                <div style="font-size:0.95rem;font-weight:600;">No invoices yet</div>
                <div style="font-size:0.82rem;margin-top:0.25rem;">
                    Use the Generate Invoice tab to create your first invoice.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
