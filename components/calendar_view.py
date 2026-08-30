from datetime import date

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from utils.helpers import format_seconds


WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


def _year_heatmap(year_df, year):
    """GitHub-style calendar heatmap for a single year."""
    start = date(year, 1, 1)
    end = date(year, 12, 31)
    all_days = pd.date_range(start, end, freq="D")

    hours_by_day = (year_df.groupby("date")["duration"].sum() / 3600).reindex(
        all_days.date, fill_value=0
    )
    day_frame = pd.DataFrame({
        "date": pd.to_datetime(all_days),
        "hours": hours_by_day.values,
    })
    # ISO week-of-year & weekday (Mon=0)
    day_frame["week"] = day_frame["date"].dt.isocalendar().week.astype(int)
    day_frame["weekday"] = day_frame["date"].dt.weekday
    # ISO weeks around year boundaries can jump to 52/53 for early-Jan or
    # late-Dec dates; give those a stable ordinal so the grid stays monotonic.
    year_start_iso = pd.Timestamp(start).isocalendar().week
    def _ordinal(row):
        w = row["week"]
        if row["date"].month == 1 and w >= 50:
            return 0
        if row["date"].month == 12 and w == 1:
            return 53
        return w - year_start_iso + 1
    day_frame["col"] = day_frame.apply(_ordinal, axis=1)

    grid_cols = sorted(day_frame["col"].unique())
    z = np.zeros((7, len(grid_cols)))
    text = np.empty((7, len(grid_cols)), dtype=object)
    text[:] = ""
    col_index = {c: i for i, c in enumerate(grid_cols)}
    for _, r in day_frame.iterrows():
        i, j = int(r["weekday"]), col_index[int(r["col"])]
        z[i][j] = r["hours"]
        text[i][j] = f"{r['date'].date().isoformat()}<br>{format_seconds(r['hours'] * 3600)}"

    fig = go.Figure(go.Heatmap(
        z=z, x=grid_cols, y=WEEKDAYS, text=text, hoverinfo="text",
        colorscale=[[0, "#161b22"], [0.15, "#0e4429"], [0.4, "#006d32"],
                    [0.7, "#26a641"], [1, "#39d353"]],
        showscale=True, colorbar=dict(title="Hours"), xgap=2, ygap=2,
    ))
    fig.update_layout(
        title=f"{year} activity",
        xaxis=dict(title="Week of year", showgrid=False, zeroline=False),
        yaxis=dict(autorange="reversed", showgrid=False, zeroline=False),
        height=260, margin=dict(l=40, r=20, t=50, b=30),
    )
    return fig


def render_calendar(filtered_df):
    st.subheader("🗓️ Calendar")
    if filtered_df.empty:
        st.warning("No data available for the selected filters.")
        return

    df = filtered_df.copy()
    df["year"] = df["timestamp"].dt.year
    years = sorted(df["year"].unique())

    for year in years:
        year_df = df[df["year"] == year]
        st.plotly_chart(_year_heatmap(year_df, int(year)), use_container_width=True)

        monthly = year_df.assign(month=year_df["timestamp"].dt.month) \
                         .groupby("month")["duration"].sum().reindex(range(1, 13), fill_value=0)
        monthly_hours = (monthly / 3600).round(2)
        month_names = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
                       "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
        fig = px.bar(x=month_names, y=monthly_hours.values,
                     title=f"{year} — hours per month",
                     labels={"x": "Month", "y": "Hours"},
                     color_discrete_sequence=["#4C72B0"])
        st.plotly_chart(fig, use_container_width=True)
