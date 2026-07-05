"""
Design Recommendations page — Smart Tailoring Business Assistant.

Allows users to get AI-powered fashion and fabric suggestions from the
DesignAgent (powered by Google Gemini). Requires a valid GEMINI_API_KEY.

All AI generation is handled by the DesignAgent; this module is UI-only.
"""

import streamlit as st
import sys
import os
import logging

# ── Path setup ────────────────────────────────────────────────────────────────
_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

from agents.design_agent import DesignAgent, DesignContext, DesignAgentError
from frontend.app import check_auth, render_sidebar, load_global_css

logger = logging.getLogger("smart-tailoring-assistant.design")

# ── Auth & Styling ────────────────────────────────────────────────────────────
check_auth()
render_sidebar()
load_global_css()

# ── Page header ───────────────────────────────────────────────────────────────
st.markdown(
    """
    <div class="page-title">💡 AI Design Recommendations</div>
    <div class="page-subtitle">Get AI-powered fashion, fabric, and outfit suggestions</div>
    """,
    unsafe_allow_html=True,
)

# ── Agent initialisation ──────────────────────────────────────────────────────
design_agent = None
try:
    design_agent = DesignAgent()
except Exception as e:
    logger.warning("DesignAgent could not be initialised: %s", e)

# ── Main content ──────────────────────────────────────────────────────────────
if design_agent:
    st.subheader("Get Tailored Design & Textile Suggestions")

    with st.form("design_context_form"):
        col1, col2 = st.columns(2)
        with col1:
            occasion = st.selectbox(
                "Occasion Type",
                ["Casual", "Festival", "Wedding", "Formal", "Party", "Office"],
            )
            body_type  = st.text_input(
                "Customer Body Type",
                placeholder="e.g. Hourglass, Petite, Athletic, Tall",
            )
            preference = st.text_input(
                "Style Preference",
                placeholder="e.g. Minimalist, Traditional, Embroidered, Modern",
            )
        with col2:
            budget     = st.selectbox("Budget Range", ["Low", "Mid", "High"])
            region     = st.text_input(
                "Regional Context",
                placeholder="e.g. South Indian, Western, Punjabi",
            )
            suggestion_type = st.selectbox(
                "Recommendation Target",
                [
                    "Blouse Design",
                    "Dress Style",
                    "Fabric Recommendation",
                    "Color Palette",
                    "Complete Outfit Combo",
                ],
            )

        submitted = st.form_submit_button(
            "✨ Generate Recommendations", use_container_width=True
        )

        if submitted:
            context = DesignContext(
                occasion=occasion,
                body_type=body_type,
                preference=preference,
                budget=budget,
                region=region,
            )

            with st.spinner("✨ Talking to Gemini fashion expert…"):
                try:
                    if suggestion_type == "Blouse Design":
                        suggestion = design_agent.suggest_blouse_design(context)
                    elif suggestion_type == "Dress Style":
                        suggestion = design_agent.suggest_dress_style(context)
                    elif suggestion_type == "Fabric Recommendation":
                        suggestion = design_agent.suggest_fabric(context)
                    elif suggestion_type == "Color Palette":
                        suggestion = design_agent.suggest_color_combinations(context)
                    else:
                        suggestion = design_agent.suggest_outfit_ideas(occasion, context)

                    st.markdown(
                        """
                        <div class="info-card" style="margin-top:1rem;">
                            <div style="font-size:0.82rem;font-weight:600;color:#0EA5E9;
                                        text-transform:uppercase;letter-spacing:0.07em;
                                        margin-bottom:0.75rem;">
                                ✨ AI Recommendation
                            </div>
                        """,
                        unsafe_allow_html=True,
                    )
                    st.markdown(suggestion)
                    st.markdown("</div>", unsafe_allow_html=True)

                except DesignAgentError as e:
                    st.error(f"Design Agent Error: {e}")
                except Exception as e:
                    st.error(f"An unexpected error occurred: {e}")

else:
    # Agent not available — show a friendly info state
    st.markdown(
        """
        <div style="text-align:center;padding:3rem 2rem;
                    background:rgba(30,41,59,0.5);border-radius:14px;
                    border:1px solid rgba(255,255,255,0.06);margin-top:1rem;">
            <div style="font-size:3rem;margin-bottom:0.75rem;">🤖</div>
            <div style="font-size:1rem;font-weight:700;color:#F1F5F9;margin-bottom:0.4rem;">
                AI Features Unavailable
            </div>
            <div style="font-size:0.88rem;color:#94A3B8;max-width:400px;margin:0 auto;">
                The Design Agent requires a valid <code>GEMINI_API_KEY</code>
                in your <code>.env</code> file to enable AI-powered suggestions.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
