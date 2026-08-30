import os

import pandas as pd
import streamlit as st


USAGE_LOG_PATH = "data/usage_log.csv"
STATE_LOG_PATH = "data/state_log.csv"


@st.cache_data
def load_usage_data():
    try:
        df = pd.read_csv(USAGE_LOG_PATH)
    except (FileNotFoundError, pd.errors.EmptyDataError):
        return pd.DataFrame()

    if df.empty:
        return df

    df["duration"] = pd.to_numeric(df["duration"], errors="coerce").fillna(0).astype(int)
    df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")
    df = df.dropna(subset=["timestamp"]).copy()

    if "end_timestamp" in df.columns:
        df["end_timestamp"] = pd.to_datetime(df["end_timestamp"], errors="coerce")
        missing = df["end_timestamp"].isna()
        df.loc[missing, "end_timestamp"] = (
            df.loc[missing, "timestamp"] + pd.to_timedelta(df.loc[missing, "duration"], unit="s")
        )
    else:
        df["end_timestamp"] = df["timestamp"] + pd.to_timedelta(df["duration"], unit="s")

    df["date"] = df["timestamp"].dt.date
    df["hour"] = df["timestamp"].dt.hour
    return df


@st.cache_data
def load_state_data():
    if not os.path.isfile(STATE_LOG_PATH):
        return pd.DataFrame(
            columns=["state", "start_timestamp", "end_timestamp", "duration_sec", "date"]
        )
    try:
        df = pd.read_csv(STATE_LOG_PATH)
    except pd.errors.EmptyDataError:
        return pd.DataFrame(
            columns=["state", "start_timestamp", "end_timestamp", "duration_sec", "date"]
        )

    if df.empty:
        return df

    df["start_timestamp"] = pd.to_datetime(df["start_timestamp"], errors="coerce")
    df["end_timestamp"] = pd.to_datetime(df["end_timestamp"], errors="coerce")
    df["duration_sec"] = pd.to_numeric(df["duration_sec"], errors="coerce").fillna(0).astype(int)
    df = df.dropna(subset=["start_timestamp", "end_timestamp"]).copy()
    df["date"] = df["start_timestamp"].dt.date
    return df
