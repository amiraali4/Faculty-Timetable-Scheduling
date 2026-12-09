    import copy

    test_chromosome = copy.deepcopy(population[0])

    gene = test_chromosome.genes[0]
    session = sessions_map[gene.session_id]

    print("Before:", check_room_capacity(
        test_chromosome, sessions_map, problem["rooms"]
    ))

    # Find a room with a capacity lower than the number of students
    small_room = problem["rooms"].loc[
        problem["rooms"]["capacity"] * 1.10 < session.num_students,
        "room_id"
    ].iloc[0]

    gene.room_id = small_room

    print("After:", check_room_capacity(
        test_chromosome, sessions_map, problem["rooms"]
    ))