# requirements_matrix.py
# Requirements Matrix (Lecturer x Course) and Lecturer Availability

import pandas as pd


def build_requirements_matrix(courses_df):
    # rows = lecturers, columns = courses, value = weekly hours
    matrix = courses_df.pivot_table(index="lecturer_id",
                                    columns="course_id",
                                    values="weekly_hours",
                                    fill_value=0)
    return matrix


def build_course_availability(courses_df, unavail_df, num_days, periods_per_day):
    # 1 = course can be scheduled in this slot, 0 = it cannot
    course_ids = list(courses_df["course_id"])
    avail = pd.DataFrame(1, index=course_ids,
                         columns=range(num_days * periods_per_day))

    for i in range(len(unavail_df)):
        c = unavail_df.loc[i, "course_id"]
        d = unavail_df.loc[i, "day"]
        p = unavail_df.loc[i, "period"]
        slot = d * periods_per_day + p
        avail.loc[c, slot] = 0

    return avail


def build_lecturer_availability(courses_df, course_avail):
    # a lecturer is unavailable in a slot only if all of his courses are unavailable in it
    lecturer_ids = sorted(courses_df["lecturer_id"].unique())
    lec_avail = pd.DataFrame(1, index=lecturer_ids, columns=course_avail.columns)

    for lec in lecturer_ids:
        his_courses = courses_df[courses_df["lecturer_id"] == lec]["course_id"]
        total = course_avail.loc[his_courses].sum(axis=0)
        lec_avail.loc[lec] = (total > 0).astype(int)

    return lec_avail