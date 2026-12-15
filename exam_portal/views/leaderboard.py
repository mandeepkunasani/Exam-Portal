import pandas as pd
import streamlit as st

from .. import analytics, db
from ..ui import current_user, fmt_duration, header


def render():
    header("Leaderboard", "Each student's best attempt per subject. Ties go to the faster finish.")
    subjects = db.fetch_all("SELECT id, name FROM subjects ORDER BY name")
    if not subjects:
        st.info("No subjects yet.")
        return
    names = {s["id"]: s["name"] for s in subjects}
    sid = st.selectbox("Subject", list(names), format_func=names.get)
    rows = analytics.leaderboard(sid)
    if not rows:
        st.info("Nobody has taken this exam yet.")
        return

    me = current_user()["id"]
    mine = next((r for r in rows if r["user_id"] == me), None)
    if mine:
        st.success(f"You're ranked **#{mine['rank']}** of {len(rows)} with {mine['percentage']:.0f}%.")

    podium = st.columns(3)
    for col, r, medal in zip(podium, rows[:3], ("🥇", "🥈", "🥉")):
        with col, st.container(border=True):
            st.markdown(f"### {medal} {r['name']}")
            st.markdown(f"{r['percentage']:.0f}% · {fmt_duration(r['time_taken_sec'])}")

    df = pd.DataFrame(rows)
    df["Time"] = df["time_taken_sec"].map(fmt_duration)
    df["name"] = df.apply(lambda r: f"{r['name']} (you)" if r["user_id"] == me else r["name"], axis=1)
    st.dataframe(df[["rank", "name", "college", "percentage", "Time"]], hide_index=True, width="stretch",
                 column_config={"rank": "Rank", "name": "Student", "college": "College",
                                "percentage": st.column_config.ProgressColumn("Best score", format="%.0f%%", min_value=0, max_value=100)})
