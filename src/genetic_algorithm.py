import random

from chromosome import (
    Gene,
    Chromosome,
    create_initial_population,
    validate_chromosome_structure,
    calculate_population_diversity
)

from constraints import build_session_map, build_course_curricula_map
from fitness import calculate_fitness
from fast_fitness import make_fast_fitness


def get_available_slots(problem):
    # course_id -> list of slots in which the course can be scheduled
    course_avail = problem["course_avail"]
    available = {}

    for course_id, row in course_avail.iterrows():
        available[course_id] = [
            slot for slot in course_avail.columns if row[slot] == 1
        ]

    return available


def choose_fitness_function(problem, sessions_map, course_curricula_map,
                            available_slots, room_ids):
    # use the fast version only if it matches Member 3's function exactly
    def official(chromosome):
        return calculate_fitness(
            chromosome,
            problem,
            sessions_map,
            course_curricula_map
        )

    fast = make_fast_fitness(
        problem,
        sessions_map,
        course_curricula_map
    )

    for chromosome in create_initial_population(problem, 5):
        mutate(
            chromosome,
            problem,
            sessions_map,
            available_slots,
            room_ids,
            0.3
        )

        if fast(chromosome) != official(chromosome):
            print(
                "Warning: fast_fitness.py differs from fitness.py, "
                "using fitness.py"
            )
            return official

    return fast


def evaluate_population(population, fitness_function):
    # returns a list of dictionaries sorted from best to worst
    evaluated = []

    for chromosome in population:
        fitness, hard, soft = fitness_function(chromosome)

        evaluated.append({
            "chromosome": chromosome,
            "fitness": fitness,
            "hard": hard,
            "soft": soft
        })

    evaluated.sort(
        key=lambda x: x["fitness"],
        reverse=True
    )

    return evaluated


def tournament_selection(evaluated, tournament_size):
    # pick a few random timetables and return the best one of them
    competitors = random.sample(evaluated, tournament_size)

    return max(
        competitors,
        key=lambda x: x["fitness"]
    )["chromosome"]


def copy_gene(gene):
    return Gene(
        gene.session_id,
        gene.day,
        gene.period,
        gene.room_id
    )


def copy_chromosome(chromosome):
    return Chromosome([
        copy_gene(g) for g in chromosome.genes
    ])


def uniform_crossover(parent1, parent2):
    # The genes are shuffled differently in every chromosome,
    # so we match them by session_id and not by their position

    genes2 = {
        g.session_id: g
        for g in parent2.genes
    }

    child1 = []
    child2 = []

    for gene1 in parent1.genes:
        gene2 = genes2[gene1.session_id]

        if random.random() < 0.5:
            gene1, gene2 = gene2, gene1

        child1.append(copy_gene(gene1))
        child2.append(copy_gene(gene2))

    return Chromosome(child1), Chromosome(child2)


def mutate(chromosome, problem, sessions_map,
           available_slots, room_ids, mutation_rate):

    # three kinds of change: new time slot, new room, or swap with another session
    periods_per_day = problem["periods_per_day"]

    for gene in chromosome.genes:

        if random.random() >= mutation_rate:
            continue

        kind = random.choice(["slot", "room", "swap"])

        if kind == "slot":
            course_id = sessions_map[gene.session_id].course_id
            slot = random.choice(available_slots[course_id])

            gene.day, gene.period = divmod(
                int(slot),
                periods_per_day
            )

        elif kind == "room":
            gene.room_id = random.choice(room_ids)

        else:
            other = random.choice(chromosome.genes)

            gene.day, other.day = other.day, gene.day
            gene.period, other.period = other.period, gene.period
            gene.room_id, other.room_id = other.room_id, gene.room_id


def run_genetic_algorithm(problem,
                          population_size=100,
                          max_generations=5000,
                          crossover_rate=0.8,
                          mutation_rate=0.005,
                          elitism_count=2,
                          tournament_size=5,
                          patience=500,
                          seed=None,
                          local_search=None,
                          verbose=True):

    # local_search: optional function(chromosome) -> chromosome,
    # for the Memetic Algorithm

    # Returns: best solution (dictionary), history (list), reason for stopping

    if seed is not None:
        random.seed(seed)

    sessions_map = build_session_map(problem)
    course_curricula_map = build_course_curricula_map(problem)
    available_slots = get_available_slots(problem)
    room_ids = problem["rooms"]["room_id"].tolist()

    fitness_function = choose_fitness_function(
        problem,
        sessions_map,
        course_curricula_map,
        available_slots,
        room_ids
    )

    population = create_initial_population(
        problem,
        population_size
    )

    # NEW: Structural Validation for the initial population
    for chromosome in population:

        errors = validate_chromosome_structure(
            chromosome,
            problem
        )

        if errors:
            raise ValueError(
                f"Invalid chromosome structure: {errors}"
            )

    history = []
    best = None
    no_improvement = 0

    stop_reason = "reached the maximum number of generations"

    for generation in range(max_generations + 1):

        evaluated = evaluate_population(
            population,
            fitness_function
        )

        if best is None or evaluated[0]["fitness"] > best["fitness"]:

            best = dict(evaluated[0])
            best["chromosome"] = copy_chromosome(
                best["chromosome"]
            )

            best["generation"] = generation
            no_improvement = 0

        else:
            no_improvement += 1

        average = sum(
            x["fitness"] for x in evaluated
        ) / len(evaluated)

        # NEW: Calculate population diversity
        diversity = calculate_population_diversity(
            population
        )

        history.append({
            "generation": generation,
            "best_fitness": evaluated[0]["fitness"],
            "average_fitness": average,
            "hard_violations": evaluated[0]["hard"],
            "soft_penalties": evaluated[0]["soft"],

            # NEW: Store diversity for analysis and visualization
            "population_diversity": diversity
        })

        if verbose and generation % 100 == 0:
            print(
                f"Generation {generation}: "
                f"hard={evaluated[0]['hard']}, "
                f"soft={evaluated[0]['soft']}, "
                f"fitness={evaluated[0]['fitness']:.6f}, "
                f"diversity={diversity:.4f}"
            )

        # termination conditions
        if best["hard"] == 0 and best["soft"] == 0:
            stop_reason = "found a perfect timetable"
            break

        if no_improvement >= patience:
            stop_reason = (
                f"no improvement for {patience} generations"
            )
            break

        if generation == max_generations:
            break

        # elitism: the best timetables move to the new generation unchanged
        new_population = [
            copy_chromosome(x["chromosome"])
            for x in evaluated[:elitism_count]
        ]

        while len(new_population) < population_size:

            parent1 = tournament_selection(
                evaluated,
                tournament_size
            )

            parent2 = tournament_selection(
                evaluated,
                tournament_size
            )

            if random.random() < crossover_rate:
                children = uniform_crossover(
                    parent1,
                    parent2
                )
            else:
                children = (
                    copy_chromosome(parent1),
                    copy_chromosome(parent2)
                )

            for child in children:

                if len(new_population) >= population_size:
                    break

                mutate(
                    child,
                    problem,
                    sessions_map,
                    available_slots,
                    room_ids,
                    mutation_rate
                )

                if local_search is not None:
                    child = local_search(child)

                new_population.append(child)

        population = new_population

    return best, history, stop_reason
