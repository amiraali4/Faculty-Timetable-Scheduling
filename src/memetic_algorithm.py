
import random
import os
import pandas as pd

from genetic_algorithm import (
    run_genetic_algorithm,
    get_available_slots,
    choose_fitness_function
)

from constraints import (
    build_session_map,
    build_course_curricula_map
)

from local_search import local_search


def run_memetic_algorithm(
    problem,
    population_size=100,
    max_generations=5000,
    crossover_rate=0.8,
    mutation_rate=0.005,
    elitism_count=2,
    tournament_size=5,
    patience=500,
    local_search_probability=0.2,
    local_search_iterations=20,
    neighborhood_size=10,
    seed=None,
    verbose=True
):

    if seed is not None:
        random.seed(seed)

    # Build maps
    sessions_map = build_session_map(problem)
    course_curricula_map = build_course_curricula_map(problem)

    # Prepare data for the fitness function
    available_slots = get_available_slots(problem)
    room_ids = problem["rooms"]["room_id"].tolist()

    # Use the same fitness selection method as the GA
    fitness_function = choose_fitness_function(
        problem,
        sessions_map,
        course_curricula_map,
        available_slots,
        room_ids
    )

    # Wrapper: GA passes only one argument (chromosome)
    def local_search_callback(chromosome):

        if random.random() > local_search_probability:
            return chromosome

        return local_search(
            chromosome,
            problem,
            fitness_function,
            max_iterations=local_search_iterations,
            neighborhood_size=neighborhood_size
        )

    # Run the existing Genetic Algorithm
    best, history, stop_reason = run_genetic_algorithm(
        problem,
        population_size=population_size,
        max_generations=max_generations,
        crossover_rate=crossover_rate,
        mutation_rate=mutation_rate,
        elitism_count=elitism_count,
        tournament_size=tournament_size,
        patience=patience,
        seed=seed,
        local_search=local_search_callback,
        verbose=verbose
    )

    # Save MA fitness history
    history_df = pd.DataFrame(history)

    history_df["algorithm_name"] = "MA"

    columns = [
        "generation",
        "best_fitness",
        "average_fitness",
        "hard_violations",
        "soft_penalties",
        "algorithm_name"
    ]

    history_df = history_df[columns]

    os.makedirs("outputs", exist_ok=True)

    history_df.to_csv(
        "outputs/ma_fitness_history.csv",
        index=False
    )

    return best, history, stop_reason
