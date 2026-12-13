import random

from collections import Counter
from itertools import combinations
from itertools import combinations

class Gene:
    def __init__(self, session_id, day, period, room_id):

        self.session_id = session_id
        self.day = day
        self.period = period
        self.room_id = room_id

    def __repr__(self):
        return (
            f"Gene(session={self.session_id}, "
            f"day={self.day}, period={self.period}, "
            f"room={self.room_id})"
        )

class Chromosome:
    def __init__(self, genes):
        self.genes = genes

    def __repr__(self):
        return f"Chromosome({len(self.genes)} genes)"

def validate_chromosome_structure(chromosome, problem):

    errors = []

    expected_ids = {
        session.session_id
        for session in problem["sessions"]
    }

    actual_ids = [
        gene.session_id
        for gene in chromosome.genes
    ]

    actual_id_set = set(actual_ids)

    # Check number of genes
    if len(chromosome.genes) != len(expected_ids):
        errors.append("Incorrect number of genes.")

    # Check duplicate sessions
    counts = Counter(actual_ids)

    duplicates = [
        session_id
        for session_id, count in counts.items()
        if count > 1
    ]

    if duplicates:
        errors.append(f"Duplicate sessions: {duplicates}")

    # Check missing sessions
    missing = expected_ids - actual_id_set

    if missing:
        errors.append(f"Missing sessions: {missing}")

    # Check unexpected sessions
    unexpected = actual_id_set - expected_ids

    if unexpected:
        errors.append(f"Unexpected sessions: {unexpected}")

    # Check valid Day, Period and Room values
    valid_rooms = set(
        problem["rooms"]["room_id"].tolist()
    )

    num_days = problem["num_days"]
    periods_per_day = problem["periods_per_day"]

    for gene in chromosome.genes:

        if not isinstance(gene.day, int) or not (
            0 <= gene.day < num_days
        ):
            errors.append(
                f"Invalid day for session {gene.session_id}"
            )

        if not isinstance(gene.period, int) or not (
            0 <= gene.period < periods_per_day
        ):
            errors.append(
                f"Invalid period for session {gene.session_id}"
            )

        if gene.room_id not in valid_rooms:
            errors.append(
                f"Invalid room for session {gene.session_id}"
            )

    return errors


# Create initial Chromosome

def create_random_chromosome(problem, max_attempts=100):

    sessions = problem["sessions"]
    rooms = problem["rooms"]["room_id"].tolist()
    course_avail = problem["course_avail"]

    num_days = problem["num_days"]
    periods_per_day = problem["periods_per_day"]

    for attempt in range(max_attempts):

        genes = []
        used_room_slots = set()

        shuffled_sessions = sessions.copy()
        random.shuffle(shuffled_sessions)

        success = True

        for session in shuffled_sessions:

            course_id = session.course_id

            available_slots = [
                slot
                for slot in course_avail.columns
                if course_avail.loc[course_id, slot] == 1
            ]

            candidates = [
                (slot, room_id)
                for slot in available_slots
                for room_id in rooms
                if (slot, room_id) not in used_room_slots
            ]

            if not candidates:
                success = False
                break

            slot, room_id = random.choice(candidates)

            day = slot // periods_per_day
            period = slot % periods_per_day

            gene = Gene(
                session.session_id,
                day,
                period,
                room_id
            )

            genes.append(gene)
            used_room_slots.add((slot, room_id))

        if success:
            return Chromosome(genes)

    raise RuntimeError(
        f"Could not create a complete chromosome after {max_attempts} attempts."
    )



# Create initial population

def create_initial_population(problem, population_size=50):

    population = []

    for i in range(population_size):
        chromosome = create_random_chromosome(problem)
        population.append(chromosome)

    return population



def chromosome_signature(chromosome):

    return {
        gene.session_id: (
            gene.day,
            gene.period,
            gene.room_id
        )
        for gene in chromosome.genes
    }


def calculate_population_diversity(population):

    if len(population) < 2:
        return 0.0

    signatures = [
        chromosome_signature(chromosome)
        for chromosome in population
    ]

    session_ids = set(signatures[0])

    if not session_ids:
        return 0.0

    total_distance = 0
    comparisons = 0

    for first, second in combinations(signatures, 2):

        different_genes = sum(
            first[sid] != second[sid]
            for sid in session_ids
        )

        distance = different_genes / len(session_ids)

        total_distance += distance
        comparisons += 1

    return total_distance / comparisons
