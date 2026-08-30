import csv
import os
import time
from datetime import datetime, timedelta

import win32gui

from utils.state_tracker import classify_state, get_idle_seconds


USAGE_LOG_PATH = "data/usage_log.csv"
STATE_LOG_PATH = "data/state_log.csv"

USAGE_HEADER = ["app_name", "duration", "timestamp", "end_timestamp"]
STATE_HEADER = ["state", "start_timestamp", "end_timestamp", "duration_sec"]

CHECK_INTERVAL = 1          # seconds between polls
IDLE_THRESHOLD = 180        # seconds without input = idle
OFFLINE_GAP_THRESHOLD = 60  # gap on startup (s) that counts as an offline period
IGNORED_TITLES = ["", "Başlat", "Görev Yöneticisi"]


def _fmt(ts: datetime) -> str:
    return ts.strftime("%Y-%m-%d %H:%M:%S")


def format_duration(seconds):
    minutes, sec = divmod(int(seconds), 60)
    hours, minutes = divmod(minutes, 60)
    if hours:
        return f"{hours}h {minutes}m {sec}s"
    if minutes:
        return f"{minutes}m {sec}s"
    return f"{sec}s"


def get_active_window_title() -> str:
    return win32gui.GetWindowText(win32gui.GetForegroundWindow())


def _ensure_dir():
    os.makedirs("data", exist_ok=True)


def _append_row(path: str, header: list[str], row: list) -> None:
    _ensure_dir()
    file_exists = os.path.isfile(path) and os.stat(path).st_size > 0
    with open(path, mode="a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if not file_exists:
            writer.writerow(header)
        writer.writerow(row)


def log_usage(window_title: str, duration: int, end_ts: datetime) -> None:
    start_ts = end_ts - timedelta(seconds=duration)
    _append_row(USAGE_LOG_PATH, USAGE_HEADER,
                [window_title, duration, _fmt(start_ts), _fmt(end_ts)])


def log_state(state: str, start_ts: datetime, end_ts: datetime) -> None:
    duration = int((end_ts - start_ts).total_seconds())
    if duration <= 0:
        return
    _append_row(STATE_LOG_PATH, STATE_HEADER,
                [state, _fmt(start_ts), _fmt(end_ts), duration])


def _read_last_state_end() -> datetime | None:
    if not os.path.isfile(STATE_LOG_PATH):
        return None
    try:
        with open(STATE_LOG_PATH, "r", encoding="utf-8") as f:
            rows = list(csv.reader(f))
    except OSError:
        return None
    if len(rows) < 2:
        return None
    try:
        return datetime.strptime(rows[-1][2], "%Y-%m-%d %H:%M:%S")
    except (ValueError, IndexError):
        return None


def _maybe_log_offline_gap() -> None:
    """Write an offline row for the gap between the last shutdown and now."""
    last_end = _read_last_state_end()
    if last_end is None:
        return
    now = datetime.now()
    if (now - last_end).total_seconds() >= OFFLINE_GAP_THRESHOLD:
        log_state("offline", last_end, now)


def main() -> None:
    _maybe_log_offline_gap()

    last_title: str | None = None
    active_time = 0

    current_state: str | None = None
    state_started: datetime = datetime.now()

    try:
        while True:
            now = datetime.now()

            # ---- computer state ---------------------------------------------
            new_state = classify_state(get_idle_seconds(), IDLE_THRESHOLD)
            if current_state is None:
                current_state = new_state
                state_started = now
            elif new_state != current_state:
                log_state(current_state, state_started, now)
                current_state = new_state
                state_started = now

            # ---- active-window tracking -------------------------------------
            # Only count foreground time while the user is actually online.
            if current_state == "online":
                current_title = get_active_window_title()
                if current_title in IGNORED_TITLES:
                    pass
                elif current_title == last_title:
                    active_time += CHECK_INTERVAL
                else:
                    if last_title:
                        print(f"'{last_title}' active for {active_time}s.")
                        log_usage(last_title, active_time, now)
                    last_title = current_title
                    active_time = CHECK_INTERVAL
            else:
                # went idle: flush the in-flight window session
                if last_title and active_time > 0:
                    log_usage(last_title, active_time, now)
                    last_title = None
                    active_time = 0

            time.sleep(CHECK_INTERVAL)

    except KeyboardInterrupt:
        now = datetime.now()
        if last_title and active_time > 0:
            print(
                f"\nExiting. Last active window: {last_title} "
                f"({format_duration(active_time)})"
            )
            log_usage(last_title, active_time, now)
        if current_state is not None:
            log_state(current_state, state_started, now)
        print("Exited.")


if __name__ == "__main__":
    main()
