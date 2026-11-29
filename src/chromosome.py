import random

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
