from datetime import datetime, time, timedelta

import pandas as pd
import plotly.express as px
import streamlit as st

from utils.helpers import format_seconds


STATE_COLORS = {"online": "#2ca02c", "idle": "#f0ad4e", "offline": "#7f7f7f"}


def _day_bounds(day):
    start = datetime.combine(day, time.min)
    end = start + timedelta(days=1)
    return start, end


def _clip_intervals(df, start_col, end_col, day_start, day_end):
    """Clip intervals to the [day_start, day_end) window."""
    if df.empty:
        return df
    mask = (df[end_col] > day_start) & (df[start_col] < day_end)
    clipped = df.loc[mask].copy()
    clipped[start_col] = clipped[start_col].clip(lower=day_start)
    clipped[end_col] = clipped[end_col].clip(upper=day_end)
    return clipped


def render_timeline(filtered_df, states_df):
    st.subheader("🕒 Interactive Timeline")

    if filtered_df.empty and (states_df is None or states_df.empty):
        st.warning("No data available for the selected filters.")
        return

    available_dates = sorted(set(filtered_df["date"]) |
                             (set(states_df["date"]) if states_df is not None and not states_df.empty else set()))
    if not available_dates:
        st.warning("No data available for the selected filters.")
        return

    selected_day = st.date_input(
        "Day to visualize",
        value=available_dates[-1],
        min_value=available_dates[0],
        max_value=available_dates[-1],
        key="timeline_day",
    )
    day_start, day_end = _day_bounds(selected_day)

    top_n = st.slider("Top applications to show", 3, 20, 10, key="timeline_top_n")

    rows = []

    # Computer-state track (one row above all apps)
    if states_df is not None and not states_df.empty:
        s = _clip_intervals(states_df, "start_timestamp", "end_timestamp", day_start, day_end)
        for _, r in s.iterrows():
            rows.append({
                "Track": "💻 Computer state",
                "Label": r["state"].capitalize(),
                "Start": r["start_timestamp"],
                "End": r["end_timestamp"],
                "Color": r["state"],
                "Duration": format_seconds((r["end_timestamp"] - r["start_timestamp"]).total_seconds()),
            })

    # Per-app tracks
    day_usage = filtered_df[filtered_df["date"] == selected_day]
    if not day_usage.empty:
        top_apps = (day_usage.groupby("app_name")["duration"].sum()
                    .sort_values(ascending=False).head(top_n).index.tolist())
        u = day_usage[day_usage["app_name"].isin(top_apps)].copy()
        u = _clip_intervals(u, "timestamp", "end_timestamp", day_start, day_end)
        for _, r in u.iterrows():
            rows.append({
                "Track": r["app_name"],
                "Label": r["app_name"],
                "Start": r["timestamp"],
                "End": r["end_timestamp"],
                "Color": "app",
                "Duration": format_seconds((r["end_timestamp"] - r["timestamp"]).total_seconds()),
            })

    if not rows:
        st.info("Nothing to show for this day yet.")
        return

    tl = pd.DataFrame(rows)
    color_map = {**STATE_COLORS, "app": "#4C72B0"}
    fig = px.timeline(
        tl, x_start="Start", x_end="End", y="Track", color="Color",
        color_discrete_map=color_map,
        hover_data={"Label": True, "Duration": True, "Color": False, "Start": True, "End": True},
        title=f"Timeline — {selected_day.isoformat()}",
    )
    fig.update_yaxes(autorange="reversed")
    fig.update_xaxes(range=[day_start, day_end])
    fig.update_layout(height=max(320, 40 * tl["Track"].nunique() + 120), showlegend=True)
    st.plotly_chart(fig, use_container_width=True)

    if states_df is not None and not states_df.empty:
        summary = (
            _clip_intervals(states_df, "start_timestamp", "end_timestamp", day_start, day_end)
            .assign(dur=lambda d: (d["end_timestamp"] - d["start_timestamp"]).dt.total_seconds())
            .groupby("state")["dur"].sum()
            .reindex(["online", "idle", "offline"]).fillna(0)
        )
        cols = st.columns(3)
        for col, name in zip(cols, ["online", "idle", "offline"]):
            col.metric(name.capitalize(), format_seconds(summary[name]))
