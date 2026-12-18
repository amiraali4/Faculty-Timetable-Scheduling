import random

from chromosome import (
    Gene,
    Chromosome,
    create_initial_population,
    validate_chromosome_structure,
    calculate_population_diversity,
)

from constraints import build_session_map, build_course_curricula_map
from fitness import calculate_fitness
from fast_fitness import make_fast_fitness


def get_available_slots(problem):
    # course_id -> list of slots in which the course can be scheduled
    course_avail = problem["course_avail"]
    available = {}

    for course_id, row in course_avail.iterrows():
        available[course_id] = [slot for slot in course_avail.columns if row[slot] == 1]

    return available


def get_num_days(problem):
    if "days" in problem and problem["days"]:
        if isinstance(problem["days"], int):
            return problem["days"]
        return len(problem["days"])
    total_slots = problem["course_avail"].shape[1]
    periods_per_day = problem["periods_per_day"]
    return max(1, total_slots // periods_per_day)


def choose_fitness_function(
    problem, sessions_map, course_curricula_map, available_slots, room_ids
):
    # use the fast version only if it matches Member 3's function exactly
    def official(chromosome):
        return calculate_fitness(
            chromosome, problem, sessions_map, course_curricula_map
        )

    fast = make_fast_fitness(problem, sessions_map, course_curricula_map)

    for chromosome in create_initial_population(problem, 5):
        mutate(
            chromosome,
            problem,
            sessions_map,
            available_slots,
            room_ids,
            0.3,
            mutation_type="random",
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

        evaluated.append(
            {
                "chromosome": chromosome,
                "fitness": fitness,
                "hard": hard,
                "soft": soft,
            }
        )

    evaluated.sort(key=lambda x: x["fitness"], reverse=True)

    return evaluated


def tournament_selection(evaluated, tournament_size):
    # pick a few random timetables and return the best one of them
    competitors = random.sample(evaluated, tournament_size)

    return max(competitors, key=lambda x: x["fitness"])["chromosome"]


def copy_gene(gene):
    return Gene(gene.session_id, gene.day, gene.period, gene.room_id)


def copy_chromosome(chromosome):
    return Chromosome([copy_gene(g) for g in chromosome.genes])


def _crossover_by_points(parent1, parent2, cut_points):
    """
    Combines parent1 and parent2 across sorted cut indices while preserving
    every session_id once in each child.
    """
    genes2_map = {g.session_id: g for g in parent2.genes}
    genes1_map = {g.session_id: g for g in parent1.genes}
    n = len(parent1.genes)

    take_p1 = [True] * n
    use_parent1 = True
    prev = 0
    for cut in sorted(cut_points) + [n]:
        for idx in range(prev, min(cut, n)):
            take_p1[idx] = use_parent1
        use_parent1 = not use_parent1
        prev = cut

    child1 = []
    child2 = []

    for idx, g1 in enumerate(parent1.genes):
        sid = g1.session_id
        g1_match = genes1_map.get(sid, g1)
        g2_match = genes2_map.get(sid, g1)

        if take_p1[idx]:
            child1.append(copy_gene(g1_match))
            child2.append(copy_gene(g2_match))
        else:
            child1.append(copy_gene(g2_match))
            child2.append(copy_gene(g1_match))

    return Chromosome(child1), Chromosome(child2)


def single_point_crossover(parent1, parent2):
    n = len(parent1.genes)
    if n <= 1:
        return copy_chromosome(parent1), copy_chromosome(parent2)
    point = random.randint(1, n - 1)
    return _crossover_by_points(parent1, parent2, [point])


def two_point_crossover(parent1, parent2):
    n = len(parent1.genes)
    if n <= 2:
        return single_point_crossover(parent1, parent2)
    points = sorted(random.sample(range(1, n), 2))
    return _crossover_by_points(parent1, parent2, points)


def multi_point_crossover(parent1, parent2, num_points=3):
    n = len(parent1.genes)
    if n <= 1:
        return copy_chromosome(parent1), copy_chromosome(parent2)
    k = max(1, min(num_points, n - 1))
    points = sorted(random.sample(range(1, n), k))
    return _crossover_by_points(parent1, parent2, points)


def crossover(parent1, parent2, crossover_type="single_point", num_points=3):
    if crossover_type == "single_point":
        return single_point_crossover(parent1, parent2)
    if crossover_type == "two_point":
        return two_point_crossover(parent1, parent2)
    if crossover_type == "multi_point":
        return multi_point_crossover(parent1, parent2, num_points=num_points)
    raise ValueError(
        f"Unsupported crossover_type '{crossover_type}'. "
        "Choose from: 'single_point', 'two_point', 'multi_point'."
    )


def mutate(
    chromosome,
    problem,
    sessions_map,
    available_slots,
    room_ids,
    mutation_rate,
    mutation_type="random",
):
    """
    Supports two mutation modes:
    - 'random' (default): purely random reassignment of day, period, and room.
    - 'smart': chooses between valid time slot, room, or swap with another session.
    """
    periods_per_day = problem["periods_per_day"]

    if mutation_type == "random":
        num_days = get_num_days(problem)
        for gene in chromosome.genes:
            if random.random() >= mutation_rate:
                continue

            gene.day = random.randrange(num_days)
            gene.period = random.randrange(periods_per_day)
            gene.room_id = random.choice(room_ids)

    elif mutation_type == "smart":
        for gene in chromosome.genes:
            if random.random() >= mutation_rate:
                continue

            kind = random.choice(["slot", "room", "swap"])

            if kind == "slot":
                course_id = sessions_map[gene.session_id].course_id
                slot = random.choice(available_slots[course_id])
                gene.day, gene.period = divmod(int(slot), periods_per_day)

            elif kind == "room":
                gene.room_id = random.choice(room_ids)

            else:
                other = random.choice(chromosome.genes)
                gene.day, other.day = other.day, gene.day
                gene.period, other.period = other.period, gene.period
                gene.room_id, other.room_id = other.room_id, gene.room_id

    else:
        raise ValueError(
            f"Unsupported mutation_type '{mutation_type}'. "
            "Choose from: 'random', 'smart'."
        )


def run_genetic_algorithm(
    problem,
    population_size=100,
    max_generations=5000,
    crossover_rate=0.8,
    crossover_type="single_point",
    num_points=3,
    mutation_rate=0.005,
    mutation_type="random",
    elitism_count=2,
    tournament_size=5,
    patience=500,
    seed=None,
    local_search=None,
    verbose=True,
):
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
        problem, sessions_map, course_curricula_map, available_slots, room_ids
    )

    population = create_initial_population(problem, population_size)

    # Structural Validation for the initial population
    for chromosome in population:
        errors = validate_chromosome_structure(chromosome, problem)
        if errors:
            raise ValueError(f"Invalid chromosome structure: {errors}")

    history = []
    best = None
    no_improvement = 0

    stop_reason = "reached the maximum number of generations"

    for generation in range(max_generations + 1):
        evaluated = evaluate_population(population, fitness_function)

        if best is None or evaluated[0]["fitness"] > best["fitness"]:
            best = dict(evaluated[0])
            best["chromosome"] = copy_chromosome(best["chromosome"])
            best["generation"] = generation
            no_improvement = 0
        else:
            no_improvement += 1

        average = sum(x["fitness"] for x in evaluated) / len(evaluated)
        diversity = calculate_population_diversity(population)

        history.append(
            {
                "generation": generation,
                "best_fitness": evaluated[0]["fitness"],
                "average_fitness": average,
                "hard_violations": evaluated[0]["hard"],
                "soft_penalties": evaluated[0]["soft"],
                "population_diversity": diversity,
            }
        )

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
            stop_reason = f"no improvement for {patience} generations"
            break

        if generation == max_generations:
            break

        # elitism: the best timetables move to the new generation unchanged
        new_population = [
            copy_chromosome(x["chromosome"]) for x in evaluated[:elitism_count]
        ]

        while len(new_population) < population_size:
            parent1 = tournament_selection(evaluated, tournament_size)
            parent2 = tournament_selection(evaluated, tournament_size)

            if random.random() < crossover_rate:
                children = crossover(
                    parent1,
                    parent2,
                    crossover_type=crossover_type,
                    num_points=num_points,
                )
            else:
                children = (copy_chromosome(parent1), copy_chromosome(parent2))

            for child in children:
                if len(new_population) >= population_size:
                    break

                mutate(
                    child,
                    problem,
                    sessions_map,
                    available_slots,
                    room_ids,
                    mutation_rate,
                    mutation_type=mutation_type,
                )

                if local_search is not None:
                    child = local_search(child)

                new_population.append(child)

        population = new_population

    return best, history, stop_reason