# sessions.py
# Splits the weekly hours of each course into sessions (coordinated with Member 2)

import pandas as pd
from entities import Session


def make_sessions(courses_df):
    all_sessions = []
    for i in range(len(courses_df)):
        row = courses_df.iloc[i]
        for h in range(row["weekly_hours"]):
            # example ids: c0001_0, c0001_1, ...
            sid = row["course_id"] + "_" + str(h)
            s = Session(sid, row["course_id"], row["lecturer_id"], row["num_students"])
            all_sessions.append(s)
    return all_sessions


def sessions_to_dataframe(all_sessions):
    rows = []
    for s in all_sessions:
        rows.append([s.session_id, s.course_id, s.lecturer_id, s.num_students])
    return pd.DataFrame(rows, columns=["session_id", "course_id", "lecturer_id", "num_students"])