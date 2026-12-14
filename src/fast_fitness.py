def make_fast_fitness(problem, sessions_map, course_curricula_map):
    periods_per_day = problem["periods_per_day"]
    course_avail = problem["course_avail"]
    courses = problem["courses"]

    unavailable = {(course_id, int(slot))
                   for course_id, row in course_avail.iterrows()
                   for slot in course_avail.columns if row[slot] == 0}
    capacity = dict(zip(problem["rooms"]["room_id"], problem["rooms"]["capacity"].tolist()))
    min_days = dict(zip(courses["course_id"], courses["min_days"].tolist()))
    weekly_hours = dict(zip(courses["course_id"], courses["weekly_hours"].tolist()))

    # session_id -> (course, lecturer, students, groups)
    session_data = {
        sid: (s.course_id, s.lecturer_id, int(s.num_students),
              course_curricula_map.get(s.course_id, []))
        for sid, s in sessions_map.items()
    }

    def fast_fitness(chromosome):
        room_slots = set()
        lecturer_slots = set()
        group_slots = set()
        course_days = {}
        course_count = {}
        session_count = {}
        group_periods = {}
        course_rooms = {}
        hard = 0
        soft = 0

        for g in chromosome.genes:
            course_id, lecturer_id, students, groups = session_data[g.session_id]
            key = (g.day, course_id, g.period)

            if key not in course_rooms:
                course_rooms[key] = set()

            course_rooms[key].add(g.room_id)
            slot = g.day * periods_per_day + g.period

            key = (slot, g.room_id)
            if key in room_slots:
                hard += 1
            room_slots.add(key)

            key = (slot, lecturer_id)
            if key in lecturer_slots:
                hard += 1
            lecturer_slots.add(key)

            for group_id in groups:
                key = (slot, group_id)
                if key in group_slots:
                    hard += 1
                group_slots.add(key)
                
                group_periods.setdefault((g.day, group_id), set()).add(g.period)

            if (course_id, slot) in unavailable:
                hard += 1

            if students > capacity[g.room_id] * 1.10:
                soft += 1

            course_days.setdefault(course_id, set()).add(g.day)
            course_count[course_id] = course_count.get(course_id, 0) + 1
            session_count[g.session_id] = session_count.get(g.session_id, 0) + 1
            
        for (day, course_id, period), rooms in course_rooms.items():

            next_key = (day, course_id, period + 1)

            if next_key in course_rooms:
                next_rooms = course_rooms[next_key]

                if len(rooms) != 1 or len(next_rooms) != 1 or rooms != next_rooms:
                    hard += 1
                
        for course_id, required in weekly_hours.items():
            hard += abs(required - course_count.get(course_id, 0))
            soft += max(0, min_days[course_id] - len(course_days.get(course_id, ())))

        for sid in session_data:
            hard += abs(1 - session_count.get(sid, 0))
            
        for periods in group_periods.values():
            sorted_periods = sorted(periods)

            for i in range(1, len(sorted_periods)):
                gap = sorted_periods[i] - sorted_periods[i - 1] - 1

                if gap >= 2:
                    soft += gap

        fitness = 1 / (1 + hard * 1000 + soft)
        return fitness, hard, soft

    return fast_fitness
