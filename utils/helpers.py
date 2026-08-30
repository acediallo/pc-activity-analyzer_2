from datetime import timedelta

import streamlit as st


def format_duration(hours_float):
    total_minutes = int(hours_float * 60)
    h = total_minutes // 60
    m = total_minutes % 60
    return f"{h}h {m}min"


def format_seconds(seconds):
    """Human-readable duration from a seconds count."""
    seconds = int(seconds or 0)
    h, rem = divmod(seconds, 3600)
    m, s = divmod(rem, 60)
    if h:
        return f"{h}h {m}m"
    if m:
        return f"{m}m {s}s"
    return f"{s}s"


def apply_filters(df):
    st.sidebar.title("Filter Options")
    min_date = df["date"].min()
    max_date = df["date"].max()
    default_start = max_date - timedelta(days=7)
    if default_start < min_date:
        default_start = min_date
    date_range = st.sidebar.date_input(
        "Select date range",
        value=(default_start, max_date),
        min_value=min_date,
        max_value=max_date,
    )
    if len(date_range) == 2:
        start_date, end_date = date_range
        filtered_df = df[(df["date"] >= start_date) & (df["date"] <= end_date)]
    else:
        start_date, end_date = min_date, max_date
        filtered_df = df

    app_names = ["All Apps"] + sorted(filtered_df["app_name"].unique().tolist())
    selected_app = st.sidebar.selectbox("Select application", app_names)
    if selected_app != "All Apps":
        filtered_df = filtered_df[filtered_df["app_name"] == selected_app]

    st.session_state["filter_date_range"] = (start_date, end_date)
    return filtered_df, selected_app


def apply_filters_to_states(states_df, date_range=None):
    """Filter a state DataFrame by the sidebar's active date range."""
    if states_df is None or states_df.empty:
        return states_df
    if date_range is None:
        date_range = st.session_state.get("filter_date_range")
    if not date_range:
        return states_df
    start_date, end_date = date_range
    mask = (states_df["date"] >= start_date) & (states_df["date"] <= end_date)
    return states_df.loc[mask].copy()
