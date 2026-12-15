"""Shared look-and-feel helpers."""
import streamlit as st

CSS = """
<style>
.block-container {padding-top: 2rem; max-width: 1200px;}
[data-testid="stMetric"] {background: #fff; border: 1px solid #E2E6EF; border-radius: 10px; padding: 14px 16px;}
[data-testid="stMetricLabel"] p {color: #5B6475;}
.exam-clock {font-variant-numeric: tabular-nums; font-size: 2.1rem; font-weight: 700; letter-spacing: .02em;}
.exam-clock.low {color: #B42318;}
.pill {display:inline-block; padding:2px 10px; border-radius:999px; font-size:.8rem; font-weight:600;}
.pill.pass {background:#DCFCE7; color:#166534;} .pill.fail {background:#FEE4E2; color:#B42318;}
.muted {color:#5B6475; font-size:.9rem;}
</style>
"""


def setup_page():
    st.markdown(CSS, unsafe_allow_html=True)


def header(title: str, subtitle: str = ""):
    st.title(title)
    if subtitle:
        st.markdown(f"<p class='muted'>{subtitle}</p>", unsafe_allow_html=True)


def pill(passed: bool) -> str:
    return "<span class='pill pass'>Passed</span>" if passed else "<span class='pill fail'>Not passed</span>"


def fmt_duration(seconds) -> str:
    if seconds is None:
        return "—"
    m, s = divmod(int(seconds), 60)
    return f"{m}m {s:02d}s"


def current_user() -> dict:
    return st.session_state["user"]
