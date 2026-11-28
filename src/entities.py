# entities.py
# Basic classes (entities) of the timetabling problem


class Course:
    def __init__(self, course_id, lecturer_id, weekly_hours, min_days, num_students):
        self.course_id = course_id
        self.lecturer_id = lecturer_id
        self.weekly_hours = weekly_hours      # number of lectures per week
        self.min_days = min_days              # minimum number of days the course should be spread over
        self.num_students = num_students

    def __repr__(self):
        return f"Course({self.course_id}, lecturer={self.lecturer_id}, hours={self.weekly_hours})"


class Room:
    def __init__(self, room_id, capacity):
        self.room_id = room_id
        self.capacity = capacity

    def __repr__(self):
        return f"Room({self.room_id}, cap={self.capacity})"


class StudentGroup:
    # each curriculum is treated as one student group
    def __init__(self, group_id, course_list):
        self.group_id = group_id
        self.course_list = course_list

    def __repr__(self):
        return f"StudentGroup({self.group_id}, courses={len(self.course_list)})"


class Lecturer:
    def __init__(self, lecturer_id):
        self.lecturer_id = lecturer_id
        self.course_list = []

    def __repr__(self):
        return f"Lecturer({self.lecturer_id}, courses={len(self.course_list)})"


class Session:
    # a session = one weekly hour of a course
    def __init__(self, session_id, course_id, lecturer_id, num_students):
        self.session_id = session_id
        self.course_id = course_id
        self.lecturer_id = lecturer_id
        self.num_students = num_students

    def __repr__(self):
        return f"Session({self.session_id})"