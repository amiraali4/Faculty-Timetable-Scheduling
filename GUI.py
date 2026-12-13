import sys
import os
import json
import time
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

sys.path.append("src")

import pandas as pd
import matplotlib
matplotlib.use("TkAgg")
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

from main import load_problem
from genetic_algorithm import run_genetic_algorithm
from memetic_algorithm import run_memetic_algorithm

NAMES_FILE = "names.json"
CUSTOM_FILE = "data/custom.ctt"
DAY_NAMES = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]
KINDS = {"Courses": "courses", "Lecturers": "lecturers", "Groups": "groups", "Rooms": "rooms"}

# =====================================================================
# COLOR PALETTE (one blue family + a teal accent, so everything matches)
# =====================================================================
C_BG = "#F3F7FB"        # window background
C_PANEL = "#FFFFFF"     # tables / entries
C_DARK = "#1F3A56"      # top bar, headings
C_PRIMARY = "#2F5D8A"   # buttons, GA color
C_PRIMARY_HOVER = "#3E74A8"
C_LIGHT = "#DCE8F4"     # tab background, table header
C_SOFT = "#8FB8DE"      # soft violations / secondary
C_ACCENT = "#3FA796"    # MA color (teal)
C_TEXT = "#22303F"
C_GRAY = "#9AA9B8"
C_ROW_ALT = "#EEF4FA"


# =====================================================================
# PART 1: names (code -> readable name)
# =====================================================================
COURSE_POOL = [
    "Programming 1", "Data Structures", "Databases", "Operating Systems", "Computer Networks",
    "Artificial Intelligence", "Software Engineering", "Calculus 1", "Calculus 2", "Linear Algebra",
    "Discrete Mathematics", "Statistics", "Physics 1", "Digital Logic", "Computer Architecture",
    "Algorithms", "Machine Learning", "Web Development", "Mobile Development", "Cyber Security",
    "Compilers", "Computer Graphics", "Human-Computer Interaction", "Information Systems",
    "Cloud Computing", "Embedded Systems", "Data Mining", "Numerical Methods", "Technical Writing",
    "Project Management", "Ethics in Computing", "Image Processing",
]
LECTURER_POOL = [
    "Dr. Ahmed Hassan", "Dr. Sara Ali", "Dr. Mona Ibrahim", "Dr. Mahmoud Saleh", "Dr. Omar Khaled",
    "Dr. Laila Mostafa", "Dr. Youssef Adel", "Dr. Nour Fathy", "Dr. Hana Samir", "Dr. Karim Nabil",
    "Dr. Dina Farouk", "Dr. Tarek Magdy", "Dr. Salma Reda", "Dr. Hossam Emad", "Dr. Rania Gamal",
    "Dr. Walid Sherif", "Dr. Mariam Essam", "Dr. Amr Tawfik", "Dr. Heba Lotfy", "Dr. Sherif Younis",
]
GROUP_POOL = [f"Year {y} - Section {s}" for y in range(1, 5) for s in "ABCD"]
ROOM_POOL = ["Hall A", "Hall B", "Hall C", "Lab 1", "Lab 2", "Room 101", "Room 102", "Room 201",
             "Room 202", "Room 301", "Room 302", "Seminar Room"]


def has_arabic(text):
    return any("\u0600" <= ch <= "\u06FF" for ch in str(text))


def load_names():
    empty = {"courses": {}, "lecturers": {}, "groups": {}, "rooms": {}}
    if os.path.exists(NAMES_FILE):
        with open(NAMES_FILE, encoding="utf-8") as f:
            data = json.load(f)
        for kind in empty:
            empty[kind].update(data.get(kind, {}))
    return empty


def save_names(names):
    with open(NAMES_FILE, "w", encoding="utf-8") as f:
        json.dump(names, f, ensure_ascii=False, indent=2)


def readable(names, kind, code):
    """Return the readable name of a code, or the code itself if it has no name yet."""
    return names.get(kind, {}).get(code) or code


def fill_default_names(names, problem):
    """
    Give every course / lecturer / group / room code an English name.
    - Codes that already have an English name keep it.
    - Old Arabic names are replaced by English ones.
    Returns True if something changed (so the caller can save).
    """
    changed = False
    wanted = {
        "courses": (list(problem["courses"]["course_id"]), COURSE_POOL, "Course"),
        "lecturers": (sorted(problem["courses"]["lecturer_id"].unique()), LECTURER_POOL, "Dr. Lecturer"),
        "groups": (list(problem["curricula"]["group_id"]), GROUP_POOL, "Group"),
        "rooms": (list(problem["rooms"]["room_id"]), ROOM_POOL, "Room"),
    }
    for kind, (codes, pool, fallback) in wanted.items():
        for code in list(names[kind]):
            if has_arabic(names[kind][code]):
                del names[kind][code]
                changed = True
        used = set(names[kind].values())
        i = 0
        for code in codes:
            if code in names[kind]:
                continue
            while True:
                name = pool[i] if i < len(pool) else f"{fallback} {i + 1}"
                i += 1
                if name not in used:
                    break
            names[kind][code] = name
            used.add(name)
            changed = True
    return changed


# =====================================================================
# PART 2: building a problem from the user's own input
# =====================================================================
def split_list(text):
    """'a, b, c' -> ['a', 'b', 'c']"""
    return [x.strip() for x in text.replace("\u060c", ",").split(",") if x.strip()]


def parse_rooms(text):
    """'Room 1:50, Lab:30' -> [('Room 1', 50), ('Lab', 30)]"""
    rooms = []
    for item in split_list(text):
        if ":" not in item:
            raise ValueError("Each room must look like  name:capacity   e.g.  Room 1:50")
        name, cap = item.rsplit(":", 1)
        rooms.append((name.strip(), int(cap)))
    if not rooms:
        raise ValueError("Enter at least one room")
    return rooms


def build_custom_problem(courses, rooms_text, num_days, periods_per_day, path=CUSTOM_FILE):
    """
    courses: list of dicts with keys: name, lecturer, groups (list), hours, min_days, students
    Writes a .ctt file (same format as comp01.ctt) and loads it with the teammates' loader.
    Returns (problem, names)
    """
    if not courses:
        raise ValueError("Add at least one course")
    rooms = parse_rooms(rooms_text)
    slots = num_days * periods_per_day

    names = {"courses": {}, "lecturers": {}, "groups": {}, "rooms": {}}
    lec_code, grp_code = {}, {}
    group_courses = {}
    lines = []

    for i, c in enumerate(courses, start=1):
        cid = f"c{i:03d}"
        names["courses"][cid] = c["name"]
        if c["lecturer"] not in lec_code:
            lec_code[c["lecturer"]] = f"t{len(lec_code) + 1:03d}"
            names["lecturers"][lec_code[c["lecturer"]]] = c["lecturer"]
        if c["min_days"] > c["hours"] or c["min_days"] > num_days:
            raise ValueError(f"Course {c['name']}: minimum days is bigger than the number of lectures or days")
        for g in c["groups"]:
            if g not in grp_code:
                grp_code[g] = f"q{len(grp_code) + 1:03d}"
                names["groups"][grp_code[g]] = g
            group_courses.setdefault(grp_code[g], []).append(cid)
        lines.append(f"{cid} {lec_code[c['lecturer']]} {c['hours']} {c['min_days']} {c['students']}")

    # simple feasibility checks (so the user gets a clear message instead of a crash)
    if sum(c["hours"] for c in courses) > slots * len(rooms):
        raise ValueError("Number of lectures is bigger than (periods x rooms). Add rooms or periods.")
    for lec, code in lec_code.items():
        if sum(c["hours"] for c in courses if c["lecturer"] == lec) > slots:
            raise ValueError(f"Lecturer {lec} has more hours than the periods in a week ({slots})")
    for g in grp_code:
        if sum(c["hours"] for c in courses if g in c["groups"]) > slots:
            raise ValueError(f"Group {g} has more hours than the periods in a week ({slots})")

    room_lines = []
    for i, (rname, cap) in enumerate(rooms, start=1):
        rid = f"R{i}"
        names["rooms"][rid] = rname
        room_lines.append(f"{rid}\t{cap}")

    curricula_lines = [f"{g} {len(ids)} {' '.join(ids)}" for g, ids in group_courses.items()]

    text = "\n".join(
        ["Name: custom", f"Courses: {len(courses)}", f"Rooms: {len(rooms)}", f"Days: {num_days}",
         f"Periods_per_day: {periods_per_day}", f"Curricula: {len(curricula_lines)}", "Constraints: 0",
         "", "COURSES:"] + lines + ["", "ROOMS:"] + room_lines + ["", "CURRICULA:"] + curricula_lines +
        ["", "UNAVAILABILITY_CONSTRAINTS:", "", "END.", ""])
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)

    return load_problem(path), names


# =====================================================================
# PART 3: running the algorithms and building the timetable rows
# =====================================================================
def run_both(problem, population_size, generations):
    # same parameters and same seed for both -> fair comparison
    # patience is large so both run the same number of generations
    start = time.time()
    ga_best, ga_history, _ = run_genetic_algorithm(
        problem, population_size=population_size, max_generations=generations,
        patience=10 ** 9, seed=42, verbose=False)
    ga_time = time.time() - start

    start = time.time()
    ma_best, ma_history, _ = run_memetic_algorithm(
        problem, population_size=population_size, max_generations=generations,
        patience=10 ** 9, seed=42, verbose=False)
    ma_time = time.time() - start

    return {"ga_history": ga_history, "ma_history": ma_history,
            "ga_best": ga_best, "ma_best": ma_best,
            "ga_time": ga_time, "ma_time": ma_time}


def timetable_rows(best, problem):
    """One dict per lecture: day, period, course, lecturer, groups, room."""
    sessions = {s.session_id: s for s in problem["sessions"]}
    groups_of = {}
    for _, row in problem["curricula"].iterrows():
        for course in row["course_list"]:
            groups_of.setdefault(course, []).append(row["group_id"])

    rows = []
    for gene in best["chromosome"].genes:
        s = sessions[gene.session_id]
        rows.append({"day": int(gene.day), "period": int(gene.period),
                     "course": s.course_id, "lecturer": s.lecturer_id,
                     "groups": groups_of.get(s.course_id, []), "room": gene.room_id})
    rows.sort(key=lambda r: (r["day"], r["period"], r["room"]))
    return rows


def day_name(d):
    return DAY_NAMES[d] if d < len(DAY_NAMES) else f"Day {d + 1}"


def make_grid(rows, keep, label):
    """grid[(period, day)] = list of texts, for the rows where keep(row) is True."""
    grid = {}
    for r in rows:
        if keep(r):
            grid.setdefault((r["period"], r["day"]), []).append(label(r))
    return grid


def grid_to_table(grid, num_days, periods_per_day):
    """Returns (column titles, list of row values) for a weekly table."""
    columns = ["Period"] + [day_name(d) for d in range(num_days)]
    table = []
    for p in range(periods_per_day):
        table.append([f"Period {p + 1}"] + [" / ".join(grid.get((p, d), [])) for d in range(num_days)])
    return columns, table


# =====================================================================
# PART 4: the 5 graphs (each function returns one Figure)
# =====================================================================
def column(history, name):
    return [row[name] for row in history]


def new_figure():
    fig = Figure(figsize=(7, 4), facecolor=C_BG)
    ax = fig.add_subplot(111)
    ax.set_facecolor(C_PANEL)
    for spine in ax.spines.values():
        spine.set_color(C_GRAY)
    ax.tick_params(colors=C_TEXT)
    ax.xaxis.label.set_color(C_TEXT)
    ax.yaxis.label.set_color(C_TEXT)
    return fig, ax


def graph_ga_fitness(r):
    fig, ax = new_figure()
    ax.plot(column(r["ga_history"], "best_fitness"), label="Best fitness", color=C_PRIMARY, linewidth=2)
    ax.plot(column(r["ga_history"], "average_fitness"), label="Average fitness", color=C_GRAY)
    ax.set_title("GA Fitness vs Generations", color=C_DARK)
    ax.set_xlabel("Generation")
    ax.set_ylabel("Fitness")
    ax.legend()
    ax.grid(alpha=0.3)
    fig.tight_layout()
    return fig


def graph_ma_fitness(r):
    fig, ax = new_figure()
    ax.plot(column(r["ma_history"], "best_fitness"), label="Best fitness", color=C_ACCENT, linewidth=2)
    ax.plot(column(r["ma_history"], "average_fitness"), label="Average fitness", color=C_GRAY)
    ax.set_title("MA Fitness vs Generations", color=C_DARK)
    ax.set_xlabel("Generation")
    ax.set_ylabel("Fitness")
    ax.legend()
    ax.grid(alpha=0.3)
    fig.tight_layout()
    return fig


def graph_comparison(r):
    fig, ax = new_figure()
    ax.plot(column(r["ga_history"], "best_fitness"), label="GA", color=C_PRIMARY, linewidth=2)
    ax.plot(column(r["ma_history"], "best_fitness"), label="MA", color=C_ACCENT, linewidth=2)
    ax.set_title("GA vs MA Comparison (best fitness)", color=C_DARK)
    ax.set_xlabel("Generation")
    ax.set_ylabel("Best fitness")
    ax.legend()
    ax.grid(alpha=0.3)
    fig.tight_layout()
    return fig


def graph_violations(r):
    fig, ax = new_figure()
    hard = [r["ga_best"]["hard"], r["ma_best"]["hard"]]
    soft = [r["ga_best"]["soft"], r["ma_best"]["soft"]]
    x = [0, 1]
    ax.bar([i - 0.2 for i in x], hard, width=0.4, label="Hard violations", color=C_DARK)
    ax.bar([i + 0.2 for i in x], soft, width=0.4, label="Soft violations", color=C_SOFT)
    ax.set_xticks(x)
    ax.set_xticklabels(["GA", "MA"])
    ax.set_ylim(0, max(hard + soft + [1]) * 1.25)
    ax.set_title("Number of Constraint Violations", color=C_DARK)
    ax.set_ylabel("Violations")
    ax.legend()
    for i in x:
        ax.text(i - 0.2, hard[i], str(hard[i]), ha="center", va="bottom", color=C_TEXT)
        ax.text(i + 0.2, soft[i], str(soft[i]), ha="center", va="bottom", color=C_TEXT)
    fig.tight_layout()
    return fig


def graph_time(r):
    fig, ax = new_figure()
    times = [r["ga_time"], r["ma_time"]]
    ax.bar(["GA", "MA"], times, color=[C_PRIMARY, C_ACCENT], width=0.5)
    ax.set_title("Execution Time Comparison", color=C_DARK)
    ax.set_ylabel("Time (seconds)")
    for i, t in enumerate(times):
        ax.text(i, t, f"{t:.1f}s", ha="center", va="bottom", color=C_TEXT)
    fig.tight_layout()
    return fig


GRAPHS = [("GA Fitness", graph_ga_fitness), ("MA Fitness", graph_ma_fitness),
          ("GA vs MA", graph_comparison), ("Violations", graph_violations),
          ("Execution Time", graph_time)]


# =====================================================================
# PART 5: the window
# =====================================================================
def setup_style(root):
    root.configure(bg=C_BG)
    style = ttk.Style(root)
    style.theme_use("clam")

    style.configure(".", background=C_BG, foreground=C_TEXT, font=("Segoe UI", 10))
    style.configure("TFrame", background=C_BG)
    style.configure("TLabel", background=C_BG, foreground=C_TEXT)
    style.configure("TLabelframe", background=C_BG, bordercolor=C_SOFT)
    style.configure("TLabelframe.Label", background=C_BG, foreground=C_DARK, font=("Segoe UI", 10, "bold"))
    style.configure("TEntry", fieldbackground=C_PANEL, bordercolor=C_SOFT, padding=3)
    style.configure("TCombobox", fieldbackground=C_PANEL, bordercolor=C_SOFT, padding=3)

    # top bar
    style.configure("Top.TFrame", background=C_DARK)
    style.configure("Top.TLabel", background=C_DARK, foreground="white")
    style.configure("Top.TRadiobutton", background=C_DARK, foreground="white")
    style.map("Top.TRadiobutton", background=[("active", C_DARK)], foreground=[("active", C_SOFT)])

    # buttons
    style.configure("TButton", background=C_PRIMARY, foreground="white", borderwidth=0,
                    padding=(12, 5), font=("Segoe UI", 10, "bold"))
    style.map("TButton", background=[("active", C_PRIMARY_HOVER), ("pressed", C_DARK)])

    # tabs
    style.configure("TNotebook", background=C_BG, borderwidth=0)
    style.configure("TNotebook.Tab", background=C_LIGHT, foreground=C_DARK, padding=(14, 6))
    style.map("TNotebook.Tab", background=[("selected", C_PRIMARY)], foreground=[("selected", "white")])

    # tables
    style.configure("Treeview", background=C_PANEL, fieldbackground=C_PANEL, foreground=C_TEXT,
                    rowheight=26, bordercolor=C_SOFT)
    style.configure("Treeview.Heading", background=C_LIGHT, foreground=C_DARK,
                    font=("Segoe UI", 10, "bold"), padding=5)
    style.map("Treeview", background=[("selected", C_PRIMARY)], foreground=[("selected", "white")])


def style_table(table):
    table.tag_configure("odd", background=C_ROW_ALT)
    table.tag_configure("even", background=C_PANEL)


def add_row(table, values, index, **kwargs):
    table.insert("", "end", values=values, tags=("odd" if index % 2 else "even",), **kwargs)


class App:
    def __init__(self, root):
        self.root = root
        root.title("Timetable Scheduling - GA vs MA")
        root.geometry("1150x720")
        setup_style(root)

        self.orig_problem = load_problem("data/comp01.ctt")
        self.names = load_names()                       # names of the original dataset
        if fill_default_names(self.names, self.orig_problem):
            save_names(self.names)
        self.active_names = self.names                  # names used for the current result
        self.problem = None
        self.results = None
        self.custom_courses = []
        self.graph_frames = []

        self.build_top_bar()
        self.tabs = ttk.Notebook(root)
        self.tabs.pack(fill="both", expand=True, padx=8, pady=8)
        self.build_input_tab()
        self.build_names_tab()
        self.build_timetable_tab()

    # ---------------- top bar ----------------
    def build_top_bar(self):
        top = ttk.Frame(self.root, padding=10, style="Top.TFrame")
        top.pack(fill="x")

        self.dataset = tk.StringVar(value="original")
        ttk.Radiobutton(top, text="Original dataset", variable=self.dataset, value="original",
                        style="Top.TRadiobutton").pack(side="left")
        ttk.Radiobutton(top, text="My own data", variable=self.dataset, value="custom",
                        style="Top.TRadiobutton").pack(side="left", padx=(0, 15))

        ttk.Label(top, text="Population:", style="Top.TLabel").pack(side="left")
        self.pop = tk.IntVar(value=40)
        ttk.Entry(top, textvariable=self.pop, width=6).pack(side="left", padx=5)
        ttk.Label(top, text="Generations:", style="Top.TLabel").pack(side="left")
        self.gens = tk.IntVar(value=100)
        ttk.Entry(top, textvariable=self.gens, width=6).pack(side="left", padx=5)

        ttk.Button(top, text="Run GA and MA", command=self.run).pack(side="left", padx=12)
        self.status = ttk.Label(top, text="Choose the dataset and press Run", style="Top.TLabel")
        self.status.pack(side="left")

    # ---------------- tab: input ----------------
    def build_input_tab(self):
        tab = ttk.Frame(self.tabs, padding=10)
        self.tabs.add(tab, text="Data Input")

        settings = ttk.Frame(tab)
        settings.pack(fill="x")
        self.days_var = tk.IntVar(value=5)
        self.periods_var = tk.IntVar(value=6)
        self.rooms_var = tk.StringVar(value="Room 1:60, Room 2:40, Lab:30")
        ttk.Label(settings, text="Days:").pack(side="left")
        ttk.Entry(settings, textvariable=self.days_var, width=4).pack(side="left", padx=4)
        ttk.Label(settings, text="Periods per day:").pack(side="left")
        ttk.Entry(settings, textvariable=self.periods_var, width=4).pack(side="left", padx=4)
        ttk.Label(settings, text="Rooms (name:capacity, separated by commas):").pack(side="left", padx=(10, 0))
        ttk.Entry(settings, textvariable=self.rooms_var, width=45).pack(side="left", padx=4)

        form = ttk.LabelFrame(tab, text="Add a course", padding=8)
        form.pack(fill="x", pady=8)
        self.f_name, self.f_lect, self.f_group = tk.StringVar(), tk.StringVar(), tk.StringVar()
        self.f_hours, self.f_min, self.f_stud = tk.StringVar(value="3"), tk.StringVar(value="2"), tk.StringVar(value="30")
        fields = [("Course name", self.f_name, 18), ("Lecturer", self.f_lect, 16),
                  ("Groups (separate with commas)", self.f_group, 24),
                  ("Lectures per week", self.f_hours, 8), ("Min. days", self.f_min, 6),
                  ("Students", self.f_stud, 6)]
        for i, (label, var, width) in enumerate(fields):
            ttk.Label(form, text=label).grid(row=0, column=i, padx=4, sticky="w")
            ttk.Entry(form, textvariable=var, width=width).grid(row=1, column=i, padx=4)

        buttons = ttk.Frame(tab)
        buttons.pack(fill="x")
        ttk.Button(buttons, text="Add course", command=self.add_course).pack(side="left", padx=4)
        ttk.Button(buttons, text="Delete selected", command=self.delete_course).pack(side="left", padx=4)
        ttk.Button(buttons, text="Load example", command=self.load_example).pack(side="left", padx=4)
        ttk.Button(buttons, text="Clear all", command=self.clear_courses).pack(side="left", padx=4)

        cols = ("Course", "Lecturer", "Groups", "Lectures", "Min days", "Students")
        self.course_table = ttk.Treeview(tab, columns=cols, show="headings", height=12)
        for c in cols:
            self.course_table.heading(c, text=c)
            self.course_table.column(c, width=150, anchor="center")
        style_table(self.course_table)
        self.course_table.pack(fill="both", expand=True, pady=8)
        ttk.Label(tab, text="After adding the courses: choose \"My own data\" at the top and press Run.").pack(anchor="w")

    def add_course(self):
        try:
            course = {"name": self.f_name.get().strip(), "lecturer": self.f_lect.get().strip(),
                      "groups": split_list(self.f_group.get()), "hours": int(self.f_hours.get()),
                      "min_days": int(self.f_min.get()), "students": int(self.f_stud.get())}
        except ValueError:
            messagebox.showerror("Error", "Lectures, min days and students must be numbers")
            return
        if not course["name"] or not course["lecturer"] or not course["groups"]:
            messagebox.showerror("Error", "Enter the course name, the lecturer and the group")
            return
        if course["hours"] <= 0 or course["min_days"] <= 0:
            messagebox.showerror("Error", "Lectures and min days must be greater than zero")
            return
        self.custom_courses.append(course)
        self.refresh_course_table()
        self.f_name.set("")

    def delete_course(self):
        for item in self.course_table.selection():
            index = self.course_table.index(item)
            del self.custom_courses[index]
        self.refresh_course_table()

    def clear_courses(self):
        self.custom_courses = []
        self.refresh_course_table()

    def load_example(self):
        # demo data only - replace with your own
        data = [("Programming 1", "Dr. Ahmed", ["Year 1"], 3, 2, 40),
                ("Databases", "Dr. Sara", ["Year 1"], 3, 2, 40),
                ("Mathematics", "Dr. Mona", ["Year 1", "Year 2"], 3, 2, 60),
                ("Artificial Intelligence", "Dr. Mahmoud", ["Year 2"], 3, 2, 35),
                ("Networks", "Dr. Ahmed", ["Year 2"], 2, 2, 35)]
        self.custom_courses = [dict(zip(("name", "lecturer", "groups", "hours", "min_days", "students"), d))
                               for d in data]
        self.refresh_course_table()

    def refresh_course_table(self):
        self.course_table.delete(*self.course_table.get_children())
        for i, c in enumerate(self.custom_courses):
            add_row(self.course_table, (c["name"], c["lecturer"], ", ".join(c["groups"]),
                                        c["hours"], c["min_days"], c["students"]), i)

    # ---------------- tab: names ----------------
    def build_names_tab(self):
        tab = ttk.Frame(self.tabs, padding=10)
        self.tabs.add(tab, text="Names")
        ttk.Label(tab, text="Names of the original dataset: select a row, type the name, then press Save").pack(anchor="w")

        row = ttk.Frame(tab)
        row.pack(fill="x", pady=6)
        ttk.Label(row, text="Type:").pack(side="left")
        self.kind_box = ttk.Combobox(row, values=list(KINDS), state="readonly", width=12)
        self.kind_box.current(0)
        self.kind_box.pack(side="left", padx=5)
        self.kind_box.bind("<<ComboboxSelected>>", lambda e: self.fill_names_list())

        self.name_var = tk.StringVar()
        ttk.Entry(row, textvariable=self.name_var, width=30).pack(side="left", padx=10)
        ttk.Button(row, text="Save name", command=self.save_one_name).pack(side="left")

        cols = ("Code", "Name", "Info")
        self.names_table = ttk.Treeview(tab, columns=cols, show="headings", height=18)
        for c, w in zip(cols, (100, 250, 400)):
            self.names_table.heading(c, text=c)
            self.names_table.column(c, width=w, anchor="center")
        style_table(self.names_table)
        self.names_table.pack(fill="both", expand=True)
        self.names_table.bind("<<TreeviewSelect>>", self.on_name_selected)
        self.fill_names_list()

    def fill_names_list(self):
        kind = KINDS[self.kind_box.get()]
        p = self.orig_problem
        n = self.names
        self.names_table.delete(*self.names_table.get_children())
        rows = []
        if kind == "courses":
            for _, r in p["courses"].iterrows():
                rows.append((r["course_id"], "Lecturer: " + readable(n, "lecturers", r["lecturer_id"])))
        elif kind == "lecturers":
            for lec in sorted(p["courses"]["lecturer_id"].unique()):
                mine = p["courses"][p["courses"]["lecturer_id"] == lec]["course_id"]
                rows.append((lec, "Courses: " + ", ".join(readable(n, "courses", c) for c in mine)))
        elif kind == "groups":
            for _, r in p["curricula"].iterrows():
                rows.append((r["group_id"], f"Number of courses: {len(r['course_list'])}"))
        else:
            for _, r in p["rooms"].iterrows():
                rows.append((r["room_id"], f"Capacity: {r['capacity']}"))
        for i, (code, info) in enumerate(rows):
            add_row(self.names_table, (code, n[kind].get(code, ""), info), i, iid=code)

    def on_name_selected(self, event=None):
        selected = self.names_table.selection()
        if selected:
            self.name_var.set(self.names_table.item(selected[0], "values")[1])

    def save_one_name(self):
        selected = self.names_table.selection()
        if not selected:
            messagebox.showinfo("Note", "Select a row first")
            return
        code = selected[0]
        kind = KINDS[self.kind_box.get()]
        text = self.name_var.get().strip()
        if text:
            self.names[kind][code] = text
        else:
            self.names[kind].pop(code, None)
        save_names(self.names)
        self.fill_names_list()
        self.names_table.selection_set(code)
        if self.results and self.active_names is self.names:
            self.show_timetable()

    # ---------------- tab: timetable ----------------
    def build_timetable_tab(self):
        self.tt_tab = ttk.Frame(self.tabs, padding=10)
        self.tabs.add(self.tt_tab, text="Timetable")

        bar = ttk.Frame(self.tt_tab)
        bar.pack(fill="x")
        ttk.Label(bar, text="Algorithm:").pack(side="left")
        self.algo_box = ttk.Combobox(bar, values=["GA", "MA"], state="readonly", width=5)
        self.algo_box.current(1)
        self.algo_box.pack(side="left", padx=5)
        ttk.Label(bar, text="View:").pack(side="left")
        self.view_box = ttk.Combobox(bar, values=["All lectures", "By group", "By lecturer", "By room"],
                                     state="readonly", width=14)
        self.view_box.current(0)
        self.view_box.pack(side="left", padx=5)
        self.item_box = ttk.Combobox(bar, values=[], state="readonly", width=25)
        self.item_box.pack(side="left", padx=5)
        ttk.Button(bar, text="Save timetable (Excel)", command=self.save_excel).pack(side="left", padx=10)

        self.algo_box.bind("<<ComboboxSelected>>", lambda e: self.show_timetable())
        self.view_box.bind("<<ComboboxSelected>>", lambda e: self.on_view_changed())
        self.item_box.bind("<<ComboboxSelected>>", lambda e: self.show_timetable())

        self.tt_info = ttk.Label(self.tt_tab, text="Run the algorithms first to see the timetable",
                                 font=("Segoe UI", 10, "bold"), foreground=C_DARK)
        self.tt_info.pack(anchor="w", pady=4)
        self.tt_table = ttk.Treeview(self.tt_tab, show="headings")
        style_table(self.tt_table)
        self.tt_table.pack(fill="both", expand=True)

    def item_choices(self):
        """display text -> code, for the second combobox (groups / lecturers / rooms)."""
        view, p, n = self.view_box.get(), self.problem, self.active_names
        if view == "By group":
            kind, codes = "groups", list(p["curricula"]["group_id"])
        elif view == "By lecturer":
            kind, codes = "lecturers", sorted(p["courses"]["lecturer_id"].unique())
        elif view == "By room":
            kind, codes = "rooms", list(p["rooms"]["room_id"])
        else:
            return {}
        choices = {}
        for code in codes:
            text = readable(n, kind, code)
            if text in choices:
                text += f" ({code})"
            choices[text] = code
        return choices

    def on_view_changed(self):
        if self.results is None:
            return
        self.choices = self.item_choices()
        self.item_box["values"] = list(self.choices)
        if self.choices:
            self.item_box.current(0)
        else:
            self.item_box.set("")
        self.show_timetable()

    def current_rows(self):
        best = self.results["ga_best"] if self.algo_box.get() == "GA" else self.results["ma_best"]
        return best, timetable_rows(best, self.problem)

    def show_timetable(self):
        if self.results is None:
            return
        n, p = self.active_names, self.problem
        best, rows = self.current_rows()
        view = self.view_box.get()
        self.tt_table.delete(*self.tt_table.get_children())

        self.tt_info.config(text=f"Hard violations = {best['hard']}   |   Soft violations = {best['soft']}"
                                 + ("   (valid timetable)" if best["hard"] == 0 else "   (has conflicts)"))

        if view == "All lectures":
            cols = ["Day", "Period", "Course", "Lecturer", "Groups", "Room"]
            self.tt_table["columns"] = cols
            for c in cols:
                self.tt_table.heading(c, text=c)
                self.tt_table.column(c, width=160, anchor="center")
            for i, r in enumerate(rows):
                add_row(self.tt_table, (
                    day_name(r["day"]), r["period"] + 1, readable(n, "courses", r["course"]),
                    readable(n, "lecturers", r["lecturer"]),
                    ", ".join(readable(n, "groups", g) for g in r["groups"]),
                    readable(n, "rooms", r["room"])), i)
            return

        code = getattr(self, "choices", {}).get(self.item_box.get())
        if code is None:
            return
        course = lambda r: readable(n, "courses", r["course"])
        if view == "By group":
            grid = make_grid(rows, lambda r: code in r["groups"],
                             lambda r: f"{course(r)} ({readable(n, 'lecturers', r['lecturer'])}) - {readable(n, 'rooms', r['room'])}")
        elif view == "By lecturer":
            grid = make_grid(rows, lambda r: r["lecturer"] == code,
                             lambda r: f"{course(r)} - {readable(n, 'rooms', r['room'])}")
        else:
            grid = make_grid(rows, lambda r: r["room"] == code,
                             lambda r: f"{course(r)} ({readable(n, 'lecturers', r['lecturer'])})")
        cols, table = grid_to_table(grid, p["num_days"], p["periods_per_day"])
        self.tt_table["columns"] = cols
        for c in cols:
            self.tt_table.heading(c, text=c)
            self.tt_table.column(c, width=220, anchor="center")
        for i, values in enumerate(table):
            add_row(self.tt_table, values, i)

    def save_excel(self):
        if self.results is None:
            messagebox.showinfo("Note", "Run the algorithms first")
            return
        path = filedialog.asksaveasfilename(defaultextension=".xlsx", filetypes=[("Excel", "*.xlsx")])
        if not path:
            return
        n, p = self.active_names, self.problem
        best, rows = self.current_rows()

        def sheet_name(text):
            for ch in "[]:*?/\\":
                text = text.replace(ch, " ")
            return text[:31]

        flat = pd.DataFrame([{
            "Day": day_name(r["day"]), "Period": r["period"] + 1,
            "Course": readable(n, "courses", r["course"]), "Lecturer": readable(n, "lecturers", r["lecturer"]),
            "Groups": ", ".join(readable(n, "groups", g) for g in r["groups"]),
            "Room": readable(n, "rooms", r["room"])} for r in rows])
        try:
            with pd.ExcelWriter(path) as writer:
                flat.to_excel(writer, sheet_name="All lectures", index=False)
                for g in p["curricula"]["group_id"]:
                    grid = make_grid(rows, lambda r: g in r["groups"],
                                     lambda r: f"{readable(n, 'courses', r['course'])} ({readable(n, 'lecturers', r['lecturer'])}) - {readable(n, 'rooms', r['room'])}")
                    cols, table = grid_to_table(grid, p["num_days"], p["periods_per_day"])
                    pd.DataFrame(table, columns=cols).to_excel(
                        writer, sheet_name=sheet_name("Group " + readable(n, "groups", g)), index=False)
                for lec in sorted(p["courses"]["lecturer_id"].unique()):
                    grid = make_grid(rows, lambda r: r["lecturer"] == lec,
                                     lambda r: f"{readable(n, 'courses', r['course'])} - {readable(n, 'rooms', r['room'])}")
                    cols, table = grid_to_table(grid, p["num_days"], p["periods_per_day"])
                    pd.DataFrame(table, columns=cols).to_excel(
                        writer, sheet_name=sheet_name("Lecturer " + readable(n, "lecturers", lec)), index=False)
            messagebox.showinfo("Done", "File saved")
        except Exception as e:
            messagebox.showerror("Error", f"{e}\n(If the error mentions openpyxl, run: pip install openpyxl)")

    # ---------------- run ----------------
    def run(self):
        try:
            population, generations = self.pop.get(), self.gens.get()
            if population < 10 or generations < 1:
                raise ValueError("Population must be at least 10 and Generations at least 1")
            if self.dataset.get() == "original":
                problem, names = self.orig_problem, self.names
            else:
                problem, names = build_custom_problem(
                    self.custom_courses, self.rooms_var.get(), self.days_var.get(), self.periods_var.get())
        except (ValueError, tk.TclError) as e:
            messagebox.showerror("Data error", str(e))
            return

        self.status.config(text="Running... please wait")
        self.root.update()
        try:
            results = run_both(problem, population, generations)
        except RuntimeError as e:
            messagebox.showerror("Error", f"Could not build an initial timetable for this data.\nTry adding more rooms or periods.\n{e}")
            self.status.config(text="Failed")
            return

        self.problem, self.results, self.active_names = problem, results, names
        self.draw_graphs()
        self.on_view_changed()
        self.tabs.select(self.tt_tab)
        self.status.config(text=f"Done. GA hard={results['ga_best']['hard']} | MA hard={results['ma_best']['hard']}")

    def draw_graphs(self):
        for frame in self.graph_frames:
            self.tabs.forget(frame)
            frame.destroy()
        self.graph_frames = []
        for title, make_graph in GRAPHS:
            frame = ttk.Frame(self.tabs)
            self.tabs.add(frame, text=title)
            canvas = FigureCanvasTkAgg(make_graph(self.results), master=frame)
            canvas.draw()
            canvas.get_tk_widget().pack(fill="both", expand=True)
            self.graph_frames.append(frame)


if __name__ == "__main__":
    root = tk.Tk()
    App(root)
    root.mainloop()