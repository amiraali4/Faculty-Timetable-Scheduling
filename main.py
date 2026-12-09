# main.py
# Runs everything: load data -> validate -> requirements matrix -> availability -> sessions

import sys
sys.path.append("src")
from chromosome import create_initial_population
from fitness import calculate_fitness
from constraints import build_session_map, build_course_curricula_map

from data_loader import read_ctt_file, check_data, save_as_csv
from requirements_matrix import (build_requirements_matrix,
                                 build_course_availability,
                                 build_lecturer_availability)
from sessions import make_sessions, sessions_to_dataframe


def load_problem(file_path):
    # Member 2 will call this function to get all the problem data
    info, courses_df, rooms_df, curricula_df, unavail_df = read_ctt_file(file_path)
    ok = check_data(info, courses_df, rooms_df, curricula_df, unavail_df)
    if not ok:
        raise ValueError("The dataset has a problem")

    num_days = int(info["Days"])
    periods_per_day = int(info["Periods_per_day"])

    req_matrix = build_requirements_matrix(courses_df)
    course_avail = build_course_availability(courses_df, unavail_df, num_days, periods_per_day)
    lecturer_avail = build_lecturer_availability(courses_df, course_avail)
    all_sessions = make_sessions(courses_df)

    problem = {
        "info": info,
        "courses": courses_df,
        "rooms": rooms_df,
        "curricula": curricula_df,
        "unavailability": unavail_df,
        "req_matrix": req_matrix,
        "course_avail": course_avail,
        "lecturer_avail": lecturer_avail,
        "sessions": all_sessions,
        "num_days": num_days,
        "periods_per_day": periods_per_day,
    }
    return problem


if __name__ == "__main__":
    problem = load_problem("data/comp01.ctt")
    
    population = create_initial_population(problem)
    sessions_map = build_session_map(problem)
    course_curricula_map = build_course_curricula_map(problem)
    
    fitness, hard_violations, soft_penalties = calculate_fitness(
    population[0],
    problem,
    sessions_map,
    course_curricula_map
    )

    print(f"Fitness:{fitness:.8f}")
    print("Hard Violations:",hard_violations)
    print("Soft Penalties:",soft_penalties)
    
    save_as_csv(problem["courses"], problem["rooms"], problem["curricula"],
                problem["unavailability"])
    problem["req_matrix"].to_csv("outputs/requirements_matrix.csv")
    problem["course_avail"].to_csv("outputs/course_availability.csv")
    problem["lecturer_avail"].to_csv("outputs/lecturer_availability.csv")
    sessions_to_dataframe(problem["sessions"]).to_csv("outputs/sessions.csv", index=False)

    total_slots = problem["num_days"] * problem["periods_per_day"]
    print("Number of courses:", len(problem["courses"]))
    print("Number of lecturers:", len(problem["req_matrix"]))
    print("Number of sessions:", len(problem["sessions"]))
    print("Time slots per week:", total_slots)
    print("Time slots x rooms:", total_slots * len(problem["rooms"]))
    print("Requirements matrix shape:", problem["req_matrix"].shape)