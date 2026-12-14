
import sys
sys.path.append("src")

import os
import pandas as pd

from memetic_algorithm import run_memetic_algorithm

from chromosome import create_initial_population
from fitness import calculate_fitness
from fast_fitness import make_fast_fitness
from constraints import (
    build_session_map,
    build_course_curricula_map
)

from data_loader import (
    read_ctt_file,
    check_data,
    save_as_csv
)

from requirements_matrix import (
    build_requirements_matrix,
    build_course_availability,
    build_lecturer_availability
)

from sessions import make_sessions, sessions_to_dataframe


def load_problem(file_path):

    info, courses_df, rooms_df, curricula_df, unavail_df = read_ctt_file(file_path)

    ok = check_data(
        info,
        courses_df,
        rooms_df,
        curricula_df,
        unavail_df
    )

    if not ok:
        raise ValueError("The dataset has a problem")

    num_days = int(info["Days"])
    periods_per_day = int(info["Periods_per_day"])

    req_matrix = build_requirements_matrix(courses_df)

    course_avail = build_course_availability(
        courses_df,
        unavail_df,
        num_days,
        periods_per_day
    )

    lecturer_avail = build_lecturer_availability(
        courses_df,
        course_avail
    )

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

    os.makedirs("outputs", exist_ok=True)

    print("\n========== LOADING DATA ==========")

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

    print(f"Initial Fitness: {fitness:.8f}")
    print("Initial Hard Violations:", hard_violations)
    print("Initial Soft Penalties:", soft_penalties)

    # Compare Normal Fitness with Fast Fitness
    print("\n========== FITNESS COMPARISON ==========")

    fast_fitness = make_fast_fitness(
        problem,
        sessions_map,
        course_curricula_map
    )

    normal_result = (fitness, hard_violations, soft_penalties)
    fast_result = fast_fitness(population[0])

    print("Normal Fitness:", normal_result)
    print("Fast Fitness:", fast_result)
    print("Match:", normal_result == fast_result)

    # Save input data
    save_as_csv(
        problem["courses"],
        problem["rooms"],
        problem["curricula"],
        problem["unavailability"]
    )

    problem["req_matrix"].to_csv(
        "outputs/requirements_matrix.csv"
    )

    problem["course_avail"].to_csv(
        "outputs/course_availability.csv"
    )

    problem["lecturer_avail"].to_csv(
        "outputs/lecturer_availability.csv"
    )

    sessions_to_dataframe(
        problem["sessions"]
    ).to_csv(
        "outputs/sessions.csv",
        index=False
    )

    total_slots = (
        problem["num_days"] *
        problem["periods_per_day"]
    )

    print("\n========== PROBLEM INFORMATION ==========")

    print("Number of courses:", len(problem["courses"]))
    print("Number of lecturers:", len(problem["req_matrix"]))
    print("Number of sessions:", len(problem["sessions"]))
    print("Time slots per week:", total_slots)
    print("Time slots x rooms:", total_slots * len(problem["rooms"]))
    print("Requirements matrix shape:", problem["req_matrix"].shape)

    # Run Memetic Algorithm
    print("\n========== MEMETIC ALGORITHM ==========")

    best, history, stop_reason = run_memetic_algorithm(
        problem,
        population_size=30,
        max_generations=100,
        crossover_rate=0.8,
        mutation_rate=0.005,
        elitism_count=2,
        tournament_size=5,
        patience=30,
        local_search_probability=0.2,
        local_search_iterations=5,
        neighborhood_size=5,
        seed=42,
        verbose=True
    )

    # Display best solution
    print("\n========== BEST TIMETABLE ==========")

    print("Best Fitness:", best["fitness"])
    print("Hard Violations:", best["hard"])
    print("Soft Penalties:", best["soft"])
    print("Best Generation:", best["generation"])
    print("Stop Reason:", stop_reason)

    # Save best timetable
    best_genes = best["chromosome"].genes

    timetable_df = pd.DataFrame([
        {
            "session_id": gene.session_id,
            "day": gene.day,
            "period": gene.period,
            "room_id": gene.room_id
        }
        for gene in best_genes
    ])

    timetable_df.to_csv(
        "outputs/best_timetable.csv",
        index=False
    )

    print("\n========== RESULTS SAVED ==========")

    print("Best timetable saved successfully.")
    print("MA fitness history saved successfully.")
    print("Memetic Algorithm finished!")
