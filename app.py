import streamlit as st

from components.ai_chat import render_ai_chat
from components.analytics import render_analytics
from components.calendar_view import render_calendar
from components.dashboard import render_dashboard
from components.settings import render_settings
from components.statistics import render_statistics
from components.timeline import render_timeline
from utils.data_loader import load_state_data, load_usage_data
from utils.helpers import apply_filters, apply_filters_to_states


st.set_page_config(
    page_title="PC Activity Analyzer",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded",
)

with open("styles.css") as f:
    st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)

st.markdown('''
    <div class="main-header">
    📈 Personal Computer Activity Analyzer
    </div>
    <div class="description">
        Understand your digital habits and take control of your screen time
    </div>
''', unsafe_allow_html=True)


df = load_usage_data()
states_df = load_state_data()

if df.empty:
    st.error("⚠️ No usage data found. Make sure 'data/usage_log.csv' exists.")
    st.stop()

filtered_df, selected_app = apply_filters(df)
filtered_states = apply_filters_to_states(states_df)

if "current_page" not in st.session_state:
    st.session_state.current_page = "dashboard"

PAGES = [
    ("dashboard", "📊 Dashboard"),
    ("analytics", "📈 Analytics"),
    ("timeline", "🕒 Timeline"),
    ("statistics", "📆 Statistics"),
    ("calendar", "🗓️ Calendar"),
    ("ai_chat", "🤖 AI Chat"),
    ("settings", "⚙️ Settings"),
]

st.markdown("---")
cols = st.columns(len(PAGES))
for col, (key, label) in zip(cols, PAGES):
    with col:
        if st.button(
            label, key=f"nav_{key}", use_container_width=True,
            type="primary" if st.session_state.current_page == key else "secondary",
        ):
            st.session_state.current_page = key
            st.rerun()

st.markdown("---")

page = st.session_state.current_page
if page == "dashboard":
    render_dashboard(filtered_df)
elif page == "analytics":
    render_analytics(filtered_df)
elif page == "timeline":
    render_timeline(filtered_df, filtered_states)
elif page == "statistics":
    render_statistics(filtered_df, filtered_states)
elif page == "calendar":
    render_calendar(filtered_df)
elif page == "ai_chat":
    render_ai_chat()
elif page == "settings":
    render_settings(df)
