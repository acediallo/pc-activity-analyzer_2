from datetime import datetime, timedelta

import pandas as pd
import plotly.express as px
import streamlit as st

from utils.helpers import format_seconds


DAY_ORDER = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


def _rollup(df, freq):
    """Sum duration by the given pandas frequency alias."""
    if df.empty:
        return pd.DataFrame(columns=["period", "duration_sec"])
    grouped = (
        df.groupby(pd.Grouper(key="timestamp", freq=freq))["duration"]
        .sum().reset_index().rename(columns={"timestamp": "period", "duration": "duration_sec"})
    )
    grouped["duration_hours"] = grouped["duration_sec"] / 3600
    return grouped


def _daily_section(df):
    st.markdown("### 📆 Daily")
    daily = _rollup(df, "D")
    if daily.empty:
        st.info("No daily data.")
        return

    daily["label"] = daily["period"].dt.strftime("%d %b")
    today = pd.Timestamp(datetime.now().date())
    yesterday = today - timedelta(days=1)

    today_sec = int(daily.loc[daily["period"] == today, "duration_sec"].sum())
    yesterday_sec = int(daily.loc[daily["period"] == yesterday, "duration_sec"].sum())
    last7 = daily[daily["period"] >= today - timedelta(days=7)]
    avg7_sec = int(last7["duration_sec"].mean()) if not last7.empty else 0

    c1, c2, c3 = st.columns(3)
    delta = today_sec - yesterday_sec
    c1.metric("Today", format_seconds(today_sec),
              delta=format_seconds(abs(delta)) + (" ↑" if delta >= 0 else " ↓"))
    c2.metric("Yesterday", format_seconds(yesterday_sec))
    c3.metric("7-day avg", format_seconds(avg7_sec))

    fig = px.bar(daily, x="label", y="duration_hours",
                 title="Daily usage (hours)",
                 labels={"label": "Date", "duration_hours": "Hours"},
                 color_discrete_sequence=["#4C72B0"])
    st.plotly_chart(fig, use_container_width=True)


def _weekly_section(df):
    st.markdown("### 🗓️ Weekly")
    weekly = _rollup(df, "W-MON")
    if weekly.empty:
        st.info("No weekly data.")
        return
    weekly["label"] = weekly["period"].dt.strftime("Wk of %d %b %Y")

    c1, c2 = st.columns([2, 1])
    with c1:
        fig = px.bar(weekly, x="label", y="duration_hours",
                     title="Weekly totals (hours)",
                     labels={"label": "Week", "duration_hours": "Hours"},
                     color_discrete_sequence=["#4C72B0"])
        st.plotly_chart(fig, use_container_width=True)

    dow = df.assign(dow=df["timestamp"].dt.day_name().str.slice(0, 3)) \
            .groupby("dow")["duration"].sum().reindex(DAY_ORDER).fillna(0)
    dow_hours = (dow / 3600).round(2)
    with c2:
        fig = px.bar(x=dow_hours.index, y=dow_hours.values,
                     title="By day of week (hours)",
                     labels={"x": "Day", "y": "Hours"},
                     color_discrete_sequence=["#8892b0"])
        st.plotly_chart(fig, use_container_width=True)

    last_week_start = (weekly["period"].max() - pd.Timedelta(days=6))
    top_apps = (df[df["timestamp"] >= last_week_start]
                .groupby("app_name")["duration"].sum()
                .sort_values(ascending=False).head(5))
    if not top_apps.empty:
        st.markdown("**Top 5 apps this week**")
        table = top_apps.reset_index().rename(columns={"duration": "seconds"})
        table["duration"] = table["seconds"].apply(format_seconds)
        st.dataframe(table[["app_name", "duration"]], use_container_width=True)


def _monthly_section(df):
    st.markdown("### 📅 Monthly")
    monthly = _rollup(df, "MS")
    if monthly.empty:
        st.info("No monthly data.")
        return
    monthly["label"] = monthly["period"].dt.strftime("%b %Y")

    fig = px.bar(monthly, x="label", y="duration_hours",
                 title="Monthly totals (hours)",
                 labels={"label": "Month", "duration_hours": "Hours"},
                 color_discrete_sequence=["#4C72B0"])
    st.plotly_chart(fig, use_container_width=True)

    top_apps = (df.groupby("app_name")["duration"].sum()
                .sort_values(ascending=False).head(10))
    table = top_apps.reset_index().rename(columns={"duration": "seconds"})
    table["duration"] = table["seconds"].apply(format_seconds)
    st.markdown("**Top 10 apps (whole range)**")
    st.dataframe(table[["app_name", "duration"]], use_container_width=True)


def _state_summary(states_df):
    if states_df is None or states_df.empty:
        return
    st.markdown("### 💻 Computer state")
    totals = states_df.groupby("state")["duration_sec"].sum() \
                      .reindex(["online", "idle", "offline"]).fillna(0)
    cols = st.columns(3)
    for col, name in zip(cols, ["online", "idle", "offline"]):
        col.metric(name.capitalize(), format_seconds(int(totals[name])))


def render_statistics(filtered_df, states_df):
    st.subheader("📈 Usage statistics")
    if filtered_df.empty:
        st.warning("No data available for the selected filters.")
        return

    _state_summary(states_df)
    _daily_section(filtered_df)
    _weekly_section(filtered_df)
    _monthly_section(filtered_df)
