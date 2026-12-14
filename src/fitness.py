from constraints import (
    check_room_occupancy,
    check_lecturer_conflict,
    check_curriculum_conflict,
    check_course_availability,
    check_weekly_hours,
    check_minimum_working_days,
    check_room_capacity,
    check_session_integrity,
    check_student_schedule_gaps,
    check_consecutive_course_room
)

def calculate_fitness(chromosome, problem, sessions_map, course_curricula_map):

    hard_violations = (
        check_room_occupancy(chromosome)
        + check_lecturer_conflict(chromosome, sessions_map)
        + check_curriculum_conflict(chromosome, sessions_map, course_curricula_map)
        + check_course_availability(chromosome,sessions_map,problem["course_avail"],problem["periods_per_day"])
        + check_weekly_hours(chromosome, sessions_map, problem["courses"])
        + check_session_integrity(chromosome, sessions_map)
        +check_consecutive_course_room(chromosome, sessions_map)
    )

    soft_penalties = (
        check_minimum_working_days(chromosome, sessions_map, problem["courses"]) 
        + check_room_capacity(chromosome, sessions_map, problem["rooms"])
        + check_student_schedule_gaps(chromosome, sessions_map, course_curricula_map)
    )

    # Calculate Fitness
    total_penalty = (hard_violations * 1000) + soft_penalties

    fitness = 1 / (1 + total_penalty)

    return fitness, hard_violations, soft_penalties