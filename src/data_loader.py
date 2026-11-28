# data_loader.py
# Reads the .ctt file and converts it into Pandas DataFrames

import pandas as pd


def read_ctt_file(file_path):
    info = {}
    courses_rows = []
    rooms_rows = []
    curricula_rows = []
    unavail_rows = []

    current_section = None

    with open(file_path, "r") as f:
        for line in f:
            line = line.strip()
            if line == "":
                continue

            # check if the line is a section title like COURSES: or ROOMS:
            if line in ("COURSES:", "ROOMS:", "CURRICULA:",
                        "UNAVAILABILITY_CONSTRAINTS:", "ROOM_CONSTRAINTS:", "END."):
                current_section = line.replace(":", "").replace(".", "")
                continue

            # before the first section, the lines are the file header
            if current_section is None:
                key, value = line.split(":")
                info[key.strip()] = value.strip()

            elif current_section == "COURSES":
                parts = line.split()
                courses_rows.append([parts[0], parts[1], int(parts[2]),
                                     int(parts[3]), int(parts[4])])

            elif current_section == "ROOMS":
                parts = line.split()
                rooms_rows.append([parts[0], int(parts[1])])

            elif current_section == "CURRICULA":
                parts = line.split()
                # parts[1] is the number of courses, the rest are the course ids
                curricula_rows.append([parts[0], parts[2:]])

            elif current_section == "UNAVAILABILITY_CONSTRAINTS":
                parts = line.split()
                unavail_rows.append([parts[0], int(parts[1]), int(parts[2])])

    courses_df = pd.DataFrame(courses_rows,
                              columns=["course_id", "lecturer_id", "weekly_hours",
                                       "min_days", "num_students"])
    rooms_df = pd.DataFrame(rooms_rows, columns=["room_id", "capacity"])
    curricula_df = pd.DataFrame(curricula_rows, columns=["group_id", "course_list"])
    unavail_df = pd.DataFrame(unavail_rows, columns=["course_id", "day", "period"])

    return info, courses_df, rooms_df, curricula_df, unavail_df


def check_data(info, courses_df, rooms_df, curricula_df, unavail_df):
    # make sure the data is valid before continuing
    if len(courses_df) != int(info["Courses"]):
        print("Warning: number of courses does not match the header")
    if len(rooms_df) != int(info["Rooms"]):
        print("Warning: number of rooms does not match the header")
    if len(curricula_df) != int(info["Curricula"]):
        print("Warning: number of curricula does not match the header")

    all_courses = set(courses_df["course_id"])

    for i in range(len(curricula_df)):
        for c in curricula_df.loc[i, "course_list"]:
            if c not in all_courses:
                print("Error: course", c, "is not in the courses list")
                return False

    for c in unavail_df["course_id"]:
        if c not in all_courses:
            print("Error: unknown course in unavailability constraints:", c)
            return False

    if (courses_df["weekly_hours"] <= 0).any():
        print("Error: there is a course with zero or negative weekly hours")
        return False

    print("Data is valid.")
    return True


def save_as_csv(courses_df, rooms_df, curricula_df, unavail_df, folder="outputs"):
    courses_df.to_csv(folder + "/courses.csv", index=False)
    rooms_df.to_csv(folder + "/rooms.csv", index=False)
    unavail_df.to_csv(folder + "/unavailability.csv", index=False)

    # the list column must be converted to text so it can be saved in a csv
    temp = curricula_df.copy()
    temp["course_list"] = temp["course_list"].apply(lambda x: " ".join(x))
    temp.to_csv(folder + "/curricula.csv", index=False)