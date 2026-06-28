import streamlit as st
import sys
import os

# Ensure project root is on path
_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)


from agents.design_agent import DesignAgent, DesignContext, DesignAgentError
from frontend.app import check_auth, render_sidebar

check_auth()
#render_sidebar()

st.title("💡 AI Design Recommendations")

# Verify design agent setup
design_agent = None
try:
    design_agent = DesignAgent()
except Exception as e:
    st.warning("Design agent could not be instantiated. Please ensure a valid GEMINI_API_KEY is configured in your .env file.")

if design_agent:
    st.subheader("Get Tailored Design & Textile Suggestions")
    
    with st.form("design_context_form"):
        col1, col2 = st.columns(2)
        with col1:
            occasion = st.selectbox("Occasion Type", ["Casual", "Festival", "Wedding", "Formal", "Party", "Office"])
            body_type = st.text_input("Customer Body Type (e.g. Hourglass, Petite, Athletic, Tall)")
            preference = st.text_input("Style Preference (e.g. Minimalist, Traditional, Embroidered, Modern)")
        with col2:
            budget = st.selectbox("Budget Range", ["Low", "Mid", "High"])
            region = st.text_input("Regional Context (e.g. South Indian, Western, Punjabi)")
            suggestion_type = st.selectbox("Recommendation Target", ["Blouse Design", "Dress Style", "Fabric Recommendation", "Color Palette", "Complete Outfit Combo"])
            
        submitted = st.form_submit_button("Generate Recommendations")
        
        if submitted:
            context = DesignContext(
                occasion=occasion,
                body_type=body_type,
                preference=preference,
                budget=budget,
                region=region
            )
            
            with st.spinner("Talking to Gemini fashion expert..."):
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
                        
                    st.success("AI Recommendation:")
                    st.markdown(suggestion)
                except DesignAgentError as e:
                    st.error(f"Design Agent Error: {e}")
                except Exception as e:
                    st.error(f"An unexpected error occurred: {e}")
else:
    st.info("AI features are disabled due to missing configuration.")
