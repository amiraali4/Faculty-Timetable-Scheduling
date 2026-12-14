def build_session_map(problem):
    sessions = problem["sessions"]

    sessions_map = {
        session.session_id: session
        for session in sessions
    }

    return sessions_map

def build_course_curricula_map(problem):
    curricula = problem["curricula"]
    course_curricula_map = {}
    
    for _, row in curricula.iterrows():
        group_id = row["group_id"]
        course_list = row["course_list"]

        for course_id in course_list:
            if course_id not in course_curricula_map:
                course_curricula_map[course_id] = []

            course_curricula_map[course_id].append(group_id)

    return course_curricula_map

def check_room_occupancy(chromosome):
    used_room_slots = set()
    violations = 0

    for gene in chromosome.genes:
        key = (gene.day, gene.period, gene.room_id)

        if key in used_room_slots:
            violations += 1
        else:
            used_room_slots.add(key)

    return violations


def check_consecutive_course_room(chromosome, sessions_map):
    course_rooms = {}

    for gene in chromosome.genes:
        session = sessions_map[gene.session_id]
        course_id = session.course_id

        key = (gene.day, course_id, gene.period)

        if key not in course_rooms:
            course_rooms[key] = set()

        course_rooms[key].add(gene.room_id)

    violations = 0

    for (day, course_id, period), rooms in course_rooms.items():

        next_key = (day, course_id, period + 1)

        if next_key in course_rooms:
            next_rooms = course_rooms[next_key]

            if len(rooms) != 1 or len(next_rooms) != 1 or rooms != next_rooms:
                violations += 1

    return violations


def check_lecturer_conflict(chromosome,sessions_map):
    used_lecturer_slots = set()
    violations = 0
    
    for gene in chromosome.genes:
        session = sessions_map[gene.session_id]
        lecturer_id = session.lecturer_id 
        
        key = (gene.day, gene.period, lecturer_id)
        
        if key in used_lecturer_slots:
            violations += 1
        else:
            used_lecturer_slots.add(key)
    return violations    
    
def check_curriculum_conflict(chromosome, sessions_map, course_curricula_map):
    used_curriculum_slots = set()
    violations = 0

    for gene in chromosome.genes:
        session = sessions_map[gene.session_id]
        course_id = session.course_id
        curricula_ids = course_curricula_map.get(course_id, [])
        
        for group_id in curricula_ids:
            key = (gene.day, gene.period, group_id)

            if key in used_curriculum_slots:
                violations += 1
            else:
                used_curriculum_slots.add(key)

    return violations

def check_course_availability(chromosome, sessions_map, course_avail, periods_per_day):
    violations = 0

    for gene in chromosome.genes:
        session = sessions_map[gene.session_id]
        course_id = session.course_id

        slot = gene.day * periods_per_day + gene.period

        if course_avail.loc[course_id, slot] == 0:
            violations += 1

    return violations

def check_minimum_working_days(chromosome, sessions_map, courses_df):
    violations = 0

    course_days = {}

    for gene in chromosome.genes:
        session = sessions_map[gene.session_id]
        course_id = session.course_id

        if course_id not in course_days:
            course_days[course_id] = set()

        course_days[course_id].add(gene.day)

    for _, row in courses_df.iterrows():
        course_id = row["course_id"]
        min_days = row["min_days"]

        days = course_days.get(course_id, set())

        if len(days) < min_days:
            violations += min_days - len(days)

    return violations

def check_room_capacity(chromosome,sessions_map,rooms_df):
    violations=0
    
    for gene in chromosome.genes:
        session=sessions_map[gene.session_id]
        num_students=session.num_students
        
        room_capacity=rooms_df.loc[
            rooms_df["room_id"]==gene.room_id , "capacity"
        ].iloc[0]
        
        if num_students > room_capacity * 1.10:
            violations+=1
    
    return violations

def check_session_integrity(chromosome, sessions_map):
    session_counts = {}

    for gene in chromosome.genes:
        session_id = gene.session_id

        session_counts[session_id] = session_counts.get(session_id, 0) + 1

    violations = 0

    for session_id in sessions_map:
        actual_count = session_counts.get(session_id, 0)

        violations += abs(1 - actual_count)

    return violations

def check_weekly_hours(chromosome, sessions_map, courses_df):
    violations = 0
    course_sessions = {}

    for gene in chromosome.genes:
        session = sessions_map[gene.session_id]
        course_id = session.course_id

        if course_id not in course_sessions:
            course_sessions[course_id] = 0

        course_sessions[course_id] += 1

    for _, row in courses_df.iterrows():
        course_id = row["course_id"]
        required_hours = row["weekly_hours"]

        actual_hours = course_sessions.get(course_id, 0)

        violations += abs(required_hours - actual_hours)

    return violations

def check_student_schedule_gaps(chromosome, sessions_map, course_curricula_map):

    group_schedule = {}

    for gene in chromosome.genes:
        session = sessions_map[gene.session_id]
        course_id = session.course_id

        curricula_ids = course_curricula_map.get(course_id, [])

        for group_id in curricula_ids:
            key = (gene.day, group_id)

            if key not in group_schedule:
                group_schedule[key] = set()

            group_schedule[key].add(gene.period)

    penalty = 0

    for periods in group_schedule.values():
        sorted_periods = sorted(periods)

        for i in range(1, len(sorted_periods)):
            gap = sorted_periods[i] - sorted_periods[i - 1] - 1

            if gap >= 2:
                penalty += gap

    return penalty