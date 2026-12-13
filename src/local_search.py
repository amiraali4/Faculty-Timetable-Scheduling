
import random

from chromosome import Gene, Chromosome
from constraints import build_session_map


def copy_chromosome(chromosome):
    """Create an independent copy of a chromosome."""
    new_genes = []

    for gene in chromosome.genes:
        new_gene = Gene(
            gene.session_id,
            gene.day,
            gene.period,
            gene.room_id
        )
        new_genes.append(new_gene)

    return Chromosome(new_genes)


def get_available_slots(problem, course_id):
    """Return all available time slots for a course."""
    course_avail = problem["course_avail"]

    return [
        int(slot)
        for slot in course_avail.columns
        if course_avail.loc[course_id, slot] == 1
    ]


def move_session(chromosome, problem):
    """Move one session to another available time slot."""
    neighbor = copy_chromosome(chromosome)

    if not neighbor.genes:
        return neighbor

    gene = random.choice(neighbor.genes)
    sessions_map = build_session_map(problem)

    session = sessions_map[gene.session_id]
    available_slots = get_available_slots(problem, session.course_id)

    periods_per_day = problem["periods_per_day"]

    current_slot = gene.day * periods_per_day + gene.period

    possible_slots = [
        slot for slot in available_slots
        if slot != current_slot
    ]

    if not possible_slots:
        return neighbor

    new_slot = random.choice(possible_slots)

    gene.day, gene.period = divmod(new_slot, periods_per_day)

    return neighbor


def swap_timeslots(chromosome):
    """Swap the time slots of two randomly selected sessions."""
    neighbor = copy_chromosome(chromosome)

    if len(neighbor.genes) < 2:
        return neighbor

    gene1, gene2 = random.sample(neighbor.genes, 2)

    gene1.day, gene1.period, gene2.day, gene2.period = (
        gene2.day, gene2.period,
        gene1.day, gene1.period
    )

    return neighbor


def change_room(chromosome, problem):
    """Assign a different available room to one session."""
    neighbor = copy_chromosome(chromosome)

    if not neighbor.genes:
        return neighbor

    gene = random.choice(neighbor.genes)

    room_ids = list(problem["rooms"]["room_id"])
    possible_rooms = [
        room_id for room_id in room_ids
        if room_id != gene.room_id
    ]

    if not possible_rooms:
        return neighbor

    gene.room_id = random.choice(possible_rooms)

    return neighbor




def local_search(
    chromosome,
    problem,
    fitness_function,
    max_iterations=20,
    neighborhood_size=10
):
    """
    Hill Climbing using Best Improvement.
    Generates neighbors and accepts the best improving solution.
    """

    current = copy_chromosome(chromosome)
    current_fitness = fitness_function(current)[0]

    operations = [
        lambda c: move_session(c, problem),
        lambda c: swap_timeslots(c),
        lambda c: change_room(c, problem)
    ]

    for _ in range(max_iterations):

        best_neighbor = None
        best_fitness = current_fitness

        for _ in range(neighborhood_size):

            operation = random.choice(operations)
            neighbor = operation(current)

            neighbor_fitness = fitness_function(neighbor)[0]

            if neighbor_fitness > best_fitness:
                best_neighbor = neighbor
                best_fitness = neighbor_fitness

        if best_neighbor is None:
            break

        current = best_neighbor
        current_fitness = best_fitness

    return current
