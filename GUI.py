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

import theme as T
from main import load_problem
from genetic_algorithm import run_genetic_algorithm
from memetic_algorithm import run_memetic_algorithm

NAMES_FILE = "names.json"
CUSTOM_FILE = "data/custom.ctt"
DAY_NAMES = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]
KINDS = {"Courses": "courses", "Lecturers": "lecturers", "Groups": "groups", "Rooms": "rooms"}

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
# PART 3b: display helpers (formatting only - they never change the schedule)
# =====================================================================
def grid_to_days_table(grid, num_days, periods_per_day):
    """
    Same cell texts as grid_to_table, but turned around for display:
    DAYS are rows and TIME SLOTS are columns.
    """
    labels = T.time_labels(periods_per_day)
    columns = ["Day / Time"] + [f"{a} - {b}" for a, b in labels]
    table = []
    for d in range(num_days):
        table.append([day_name(d)] + [" / ".join(grid.get((p, d), [])) for p in range(periods_per_day)])
    return columns, table


def fmt_number(value):
    if isinstance(value, float) and not value.is_integer():
        if value != 0 and abs(value) < 0.01:
            return f"{value:.3e}"
        return f"{value:,.2f}"
    return f"{int(value):,}"


def best_generation(history):
    """First generation in which the final best fitness was reached (read from the history)."""
    top = max(column(history, "best_fitness"))
    for i, row in enumerate(history):
        if row["best_fitness"] == top:
            return row.get("generation", i)
    return 0


# =====================================================================
# PART 4: the graphs (each function returns one Figure)
# =====================================================================
def column(history, name):
    return [row[name] for row in history]


def new_figure():
    fig = Figure(figsize=(7, 4), dpi=100, facecolor=T.SURFACE, layout="constrained")
    ax = fig.add_subplot(111)
    ax.set_facecolor(T.SURFACE)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(T.BORDER)
    ax.tick_params(colors=T.TEXT_SECONDARY, length=0, labelsize=9)
    ax.grid(axis="y", color=T.DIVIDER, linewidth=0.8)
    ax.set_axisbelow(True)
    return fig, ax


def finish_axes(ax, title, xlabel=None, ylabel=None, legend=True):
    ax.set_title(title, loc="left", color=T.INK, fontsize=13, fontweight="bold", pad=12)
    if xlabel:
        ax.set_xlabel(xlabel, color=T.TEXT_SECONDARY, fontsize=10, labelpad=8)
    if ylabel:
        ax.set_ylabel(ylabel, color=T.TEXT_SECONDARY, fontsize=10, labelpad=8)
    if legend:
        ax.legend(frameon=True, facecolor=T.SURFACE, edgecolor=T.BORDER, labelcolor=T.TEXT,
                  fontsize=9, loc="best")


def graph_ga_fitness(r):
    fig, ax = new_figure()
    ax.plot(column(r["ga_history"], "best_fitness"), label="Best fitness", color=T.GA_COLOR, linewidth=2.2)
    ax.plot(column(r["ga_history"], "average_fitness"), label="Average fitness", color=T.AVG_COLOR,
            linewidth=1.6, linestyle="--")
    finish_axes(ax, "GA fitness convergence", "Generation", "Fitness")
    return fig


def graph_ma_fitness(r):
    fig, ax = new_figure()
    ax.plot(column(r["ma_history"], "best_fitness"), label="Best fitness", color=T.MA_COLOR, linewidth=2.2)
    ax.plot(column(r["ma_history"], "average_fitness"), label="Average fitness", color=T.AVG_COLOR,
            linewidth=1.6, linestyle="--")
    finish_axes(ax, "MA fitness convergence", "Generation", "Fitness")
    return fig


def graph_comparison(r):
    fig, ax = new_figure()
    ax.plot(column(r["ga_history"], "best_fitness"), label="GA", color=T.GA_COLOR, linewidth=2.2)
    ax.plot(column(r["ma_history"], "best_fitness"), label="MA", color=T.MA_COLOR, linewidth=2.2)
    finish_axes(ax, "GA vs MA: best fitness", "Generation", "Best fitness")
    return fig


def graph_violations(r):
    fig, ax = new_figure()
    hard = [r["ga_best"]["hard"], r["ma_best"]["hard"]]
    soft = [r["ga_best"]["soft"], r["ma_best"]["soft"]]
    x = [0, 1]
    ax.bar([i - 0.2 for i in x], hard, width=0.38, label="Hard violations", color=T.HARD_COLOR)
    ax.bar([i + 0.2 for i in x], soft, width=0.38, label="Soft penalties", color=T.SOFT_COLOR)
    ax.set_xticks(x)
    ax.set_xticklabels(["GA", "MA"], fontsize=11, color=T.TEXT)
    ax.set_ylim(0, max(hard + soft + [1]) * 1.25)
    for i in x:
        ax.text(i - 0.2, hard[i], str(hard[i]), ha="center", va="bottom", color=T.TEXT, fontsize=10)
        ax.text(i + 0.2, soft[i], str(soft[i]), ha="center", va="bottom", color=T.TEXT, fontsize=10)
    finish_axes(ax, "Constraint violations", None, "Count")
    return fig


def graph_time(r):
    fig, ax = new_figure()
    times = [r["ga_time"], r["ma_time"]]
    ax.bar(["GA", "MA"], times, color=[T.GA_COLOR, T.MA_COLOR], width=0.45)
    ax.tick_params(axis="x", labelsize=11, labelcolor=T.TEXT)
    ax.set_ylim(0, max(times + [0.1]) * 1.2)
    for i, t in enumerate(times):
        ax.text(i, t, f"{t:.1f}s", ha="center", va="bottom", color=T.TEXT, fontsize=10)
    finish_axes(ax, "Execution time", None, "Time (seconds)", legend=False)
    return fig


def graph_diversity(r):
    fig, ax = new_figure()
    ax.plot(column(r["ga_history"], "population_diversity"), label="GA", color=T.GA_COLOR, linewidth=2.2)
    ax.plot(column(r["ma_history"], "population_diversity"), label="MA", color=T.MA_COLOR, linewidth=2.2)
    finish_axes(ax, "Population diversity", "Generation", "Diversity")
    return fig


GRAPHS = [("GA Fitness", graph_ga_fitness), ("MA Fitness", graph_ma_fitness),
          ("GA vs MA", graph_comparison), ("Violations", graph_violations),
          ("Execution Time", graph_time), ("Diversity", graph_diversity)]


def attach_hover(canvas, fig):
    """Small tooltip on line charts: shows the generation and the value of each line."""
    ax = fig.axes[0]
    lines = [ln for ln in ax.get_lines() if not ln.get_label().startswith("_")]
    if not lines:
        return
    note = ax.annotate("", xy=(0, 0), xytext=(14, 14), textcoords="offset points", fontsize=9,
                       color=T.TEXT, bbox=dict(boxstyle="round,pad=0.5", fc=T.SURFACE, ec=T.BORDER),
                       zorder=10)
    note.set_visible(False)

    def on_move(event):
        if event.inaxes is not ax or event.xdata is None:
            if note.get_visible():
                note.set_visible(False)
                canvas.draw_idle()
            return
        n = min(len(ln.get_ydata()) for ln in lines)
        i = max(0, min(n - 1, int(round(event.xdata))))
        text = f"Generation {i}\n" + "\n".join(f"{ln.get_label()}: {fmt_number(float(ln.get_ydata()[i]))}"
                                              for ln in lines)
        note.set_text(text)
        note.xy = (i, float(lines[0].get_ydata()[i]))
        note.set_visible(True)
        canvas.draw_idle()

    canvas.mpl_connect("motion_notify_event", on_move)


# =====================================================================
# PART 5: the window
# =====================================================================
def setup_style(root):
    fam = T.pick_font_family(root)
    matplotlib.rcParams["font.sans-serif"] = [fam, "DejaVu Sans"]
    matplotlib.rcParams["font.family"] = "sans-serif"

    root.configure(bg=T.BG)
    root.option_add("*TCombobox*Listbox.background", T.SURFACE)
    root.option_add("*TCombobox*Listbox.foreground", T.TEXT)
    root.option_add("*TCombobox*Listbox.selectBackground", T.SELECTION)
    root.option_add("*TCombobox*Listbox.selectForeground", T.INK)
    root.option_add("*TCombobox*Listbox.font", T.font(10))

    style = ttk.Style(root)
    style.theme_use("clam")

    style.configure(".", background=T.BG, foreground=T.TEXT, font=T.font(10),
                    bordercolor=T.BORDER, lightcolor=T.BORDER, darkcolor=T.BORDER, focuscolor=T.BG)
    style.configure("TFrame", background=T.BG)
    style.configure("TLabel", background=T.BG, foreground=T.TEXT)

    # cards (white panels)
    style.configure("Card.TFrame", background=T.SURFACE)
    style.configure("Card.TLabel", background=T.SURFACE, foreground=T.TEXT)
    style.configure("CardTitle.TLabel", background=T.SURFACE, foreground=T.INK, font=T.font(12, "bold"))
    style.configure("Field.TLabel", background=T.SURFACE, foreground=T.TEXT_SECONDARY, font=T.font(9))
    style.configure("Hint.TLabel", background=T.BG, foreground=T.TEXT_SECONDARY, font=T.font(9))
    style.configure("Card.TRadiobutton", background=T.SURFACE, foreground=T.TEXT, font=T.font(10))
    style.map("Card.TRadiobutton", background=[("active", T.SURFACE)],
              indicatorcolor=[("selected", T.PERIWINKLE_DARK), ("!selected", T.SURFACE)])

    # inputs
    entry_map = dict(bordercolor=[("focus", T.PERIWINKLE)], lightcolor=[("focus", T.PERIWINKLE)],
                     darkcolor=[("focus", T.PERIWINKLE)])
    style.configure("TEntry", fieldbackground=T.SURFACE, foreground=T.TEXT, bordercolor=T.BORDER,
                    lightcolor=T.BORDER, darkcolor=T.BORDER, padding=6, insertcolor=T.INK)
    style.map("TEntry", **entry_map)
    style.configure("TCombobox", fieldbackground=T.SURFACE, background=T.HEADER_BG, foreground=T.TEXT,
                    arrowcolor=T.PERIWINKLE_DEEP, bordercolor=T.BORDER, lightcolor=T.BORDER,
                    darkcolor=T.BORDER, padding=5)
    style.map("TCombobox", fieldbackground=[("readonly", T.SURFACE), ("disabled", T.EMPTY_SLOT)],
              foreground=[("disabled", T.EMPTY_SLOT_TEXT)], background=[("active", T.LAVENDER)],
              selectbackground=[("readonly", T.SURFACE)], selectforeground=[("readonly", T.TEXT)],
              **entry_map)

    # buttons
    style.configure("TButton", background=T.BUTTON, foreground=T.BUTTON_TEXT, borderwidth=0,
                    padding=(16, 8), font=T.font(10, "bold"), focuscolor=T.BUTTON)
    style.map("TButton", background=[("disabled", T.DIVIDER), ("pressed", T.BUTTON_PRESSED),
                                     ("active", T.BUTTON_HOVER)],
              foreground=[("disabled", T.EMPTY_SLOT_TEXT)])
    style.configure("Secondary.TButton", background=T.BUTTON_SECONDARY, foreground=T.INK,
                    focuscolor=T.BUTTON_SECONDARY)
    style.map("Secondary.TButton", background=[("pressed", T.LAVENDER), ("active", T.BUTTON_SECONDARY_HOVER)],
              foreground=[("active", T.INK)])
    style.configure("Run.TButton", padding=(26, 9), font=T.font(11, "bold"))

    # tabs
    style.configure("TNotebook", background=T.BG, borderwidth=0, tabmargins=(0, 0, 0, 0))
    style.configure("TNotebook.Tab", background=T.HEADER_BG, foreground=T.TEXT_SECONDARY,
                    padding=(16, 7), borderwidth=0, font=T.font(10, "bold"))
    style.map("TNotebook.Tab", background=[("selected", T.BUTTON), ("active", T.LAVENDER)],
              foreground=[("selected", T.TEXT_ON_DARK), ("active", T.INK)],
              expand=[("selected", [0, 0, 0, 0])])

    # tables
    style.configure("Treeview", background=T.SURFACE, fieldbackground=T.SURFACE, foreground=T.TEXT,
                    rowheight=30, borderwidth=0, font=T.font(10))
    style.configure("Treeview.Heading", background=T.HEADER_BG, foreground=T.INK, font=T.font(10, "bold"),
                    padding=(6, 8), borderwidth=0, relief="flat")
    style.map("Treeview.Heading", background=[("active", T.LAVENDER)])
    style.map("Treeview", background=[("selected", T.SELECTION)], foreground=[("selected", T.INK)])

    style.configure("TScrollbar", background=T.LAVENDER, troughcolor=T.BG, bordercolor=T.BG,
                    arrowcolor=T.PERIWINKLE_DEEP, lightcolor=T.LAVENDER, darkcolor=T.LAVENDER, gripcount=0)
    style.map("TScrollbar", background=[("active", T.PERIWINKLE)])
    style.configure("Horizontal.TProgressbar", troughcolor=T.TEXT_ON_DARK_SOFT, background=T.PERIWINKLE_DARK,
                    bordercolor=T.TEXT_ON_DARK_SOFT, lightcolor=T.PERIWINKLE_DARK, darkcolor=T.PERIWINKLE_DARK,
                    thickness=8)


def style_table(table):
    table.tag_configure("odd", background=T.SURFACE_ALT)
    table.tag_configure("even", background=T.SURFACE)


def add_row(table, values, index, **kwargs):
    table.insert("", "end", values=values, tags=("odd" if index % 2 else "even",), **kwargs)


def card(parent, **pack_args):
    """A white panel with a thin border."""
    frame = tk.Frame(parent, bg=T.SURFACE, highlightthickness=1, highlightbackground=T.BORDER,
                     highlightcolor=T.BORDER)
    return frame


def table_with_scroll(parent, columns, widths, height=10, show="headings"):
    holder = tk.Frame(parent, bg=T.SURFACE, highlightthickness=1, highlightbackground=T.BORDER)
    table = ttk.Treeview(holder, columns=columns, show=show, height=height)
    for c, w in zip(columns, widths):
        table.heading(c, text=c)
        table.column(c, width=w, minwidth=60, anchor="center", stretch=True)
    scroll = ttk.Scrollbar(holder, orient="vertical", command=table.yview)
    table.configure(yscrollcommand=scroll.set)
    table.pack(side="left", fill="both", expand=True)
    scroll.pack(side="right", fill="y")
    style_table(table)
    return holder, table


class ScrollFrame(tk.Frame):
    """A frame whose content can scroll (vertical and/or horizontal) and still stretches to fit."""

    def __init__(self, parent, bg, horizontal=False, vertical=True, height=None):
        super().__init__(parent, bg=bg)
        self.horizontal, self.vertical = horizontal, vertical
        self.canvas = tk.Canvas(self, bg=bg, highlightthickness=0, **({"height": height} if height else {}))
        self.inner = tk.Frame(self.canvas, bg=bg)
        self.window = self.canvas.create_window(0, 0, window=self.inner, anchor="nw")
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)
        self.canvas.grid(row=0, column=0, sticky="nsew")
        if vertical:
            vsb = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
            vsb.grid(row=0, column=1, sticky="ns")
            self.canvas.configure(yscrollcommand=vsb.set)
        if horizontal:
            hsb = ttk.Scrollbar(self, orient="horizontal", command=self.canvas.xview)
            hsb.grid(row=1, column=0, sticky="ew")
            self.canvas.configure(xscrollcommand=hsb.set)
        self.inner.bind("<Configure>", lambda e: self.fit())
        self.canvas.bind("<Configure>", lambda e: self.fit())
        for widget in (self.canvas, self.inner):
            widget.bind("<Enter>", self._bind_wheel)
            widget.bind("<Leave>", self._unbind_wheel)

    def fit(self):
        cw, ch = self.canvas.winfo_width(), self.canvas.winfo_height()
        iw, ih = self.inner.winfo_reqwidth(), self.inner.winfo_reqheight()
        width = max(iw, cw) if self.horizontal else cw
        height = max(ih, ch) if self.vertical else ch
        self.canvas.itemconfigure(self.window, width=width, height=height)
        self.canvas.configure(scrollregion=(0, 0, width, height))

    def clear(self):
        for child in self.inner.winfo_children():
            child.destroy()
        self.canvas.xview_moveto(0)
        self.canvas.yview_moveto(0)

    def _bind_wheel(self, _event=None):
        self.canvas.bind_all("<MouseWheel>", self._wheel)
        self.canvas.bind_all("<Button-4>", self._wheel)
        self.canvas.bind_all("<Button-5>", self._wheel)

    def _unbind_wheel(self, _event=None):
        self.canvas.unbind_all("<MouseWheel>")
        self.canvas.unbind_all("<Button-4>")
        self.canvas.unbind_all("<Button-5>")

    def _wheel(self, event):
        if event.num == 4:
            step = -1
        elif event.num == 5:
            step = 1
        else:
            step = -1 if event.delta > 0 else 1
        if self.horizontal and (event.state & 0x1 or not self.vertical):
            self.canvas.xview_scroll(step * 2, "units")
        elif self.vertical:
            self.canvas.yview_scroll(step * 2, "units")


class App:
    COL_W = 176          # minimum width of one time-slot column in the timetable

    def __init__(self, root):
        self.root = root
        root.title("Timetable Scheduling - GA vs MA")
        root.geometry("1280x800")
        root.minsize(1040, 680)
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
        self.dash_canvases = []
        self.graph_canvases = []
        self.choices = {}
        self.legend_items = []
        self.legend_cols = 0

        self.build_top_bar()
        self.tabs = ttk.Notebook(root)
        self.tabs.pack(fill="both", expand=True, padx=18, pady=(4, 16))
        self.build_input_tab()
        self.build_names_tab()
        self.build_timetable_tab()
        self.build_dashboard_tab()

    # ---------------- small widget helpers ----------------
    def field(self, parent, label, var, width, row, col, colspan=1):
        ttk.Label(parent, text=label, style="Field.TLabel").grid(row=row, column=col, columnspan=colspan,
                                                                 padx=6, pady=(0, 3), sticky="w")
        entry = ttk.Entry(parent, textvariable=var, width=width)
        entry.grid(row=row + 1, column=col, columnspan=colspan, padx=6, sticky="ew")
        return entry

    def set_status(self, text, kind="neutral"):
        colors = {"neutral": (T.mix(T.SIDEBAR, T.CREAM, 0.16), T.TEXT_ON_DARK),
                  "busy": (T.LAVENDER, T.INK),
                  "ok": (T.AQUA, T.OK_TEXT),
                  "warn": (T.PINK, T.WARN_TEXT)}
        bg, fg = colors[kind]
        self.status.config(text=text, bg=bg, fg=fg)

    # ---------------- header + controls ----------------
    def build_top_bar(self):
        band = tk.Frame(self.root, bg=T.SIDEBAR)
        band.pack(fill="x")
        title_box = tk.Frame(band, bg=T.SIDEBAR)
        title_box.pack(side="left", padx=22, pady=10)
        tk.Label(title_box, text="Faculty Timetable Scheduling", bg=T.SIDEBAR, fg=T.TEXT_ON_DARK,
                 font=T.font(17, "bold")).pack(anchor="w")
        tk.Label(title_box, text="Genetic Algorithm vs Memetic Algorithm", bg=T.SIDEBAR,
                 fg=T.TEXT_ON_DARK_SOFT, font=T.font(10)).pack(anchor="w")
        self.status = tk.Label(band, text="Choose the dataset and press Run", font=T.font(10, "bold"),
                               padx=14, pady=6)
        self.status.pack(side="right", padx=22)

        controls = card(self.root)
        controls.pack(fill="x", padx=18, pady=(12, 8))
        inner = tk.Frame(controls, bg=T.SURFACE)
        inner.pack(fill="x", padx=16, pady=8)

        self.dataset = tk.StringVar(value="original")
        ttk.Label(inner, text="Dataset", style="Field.TLabel").grid(row=0, column=0, sticky="w", padx=(0, 6))
        radios = tk.Frame(inner, bg=T.SURFACE)
        radios.grid(row=1, column=0, sticky="w")
        ttk.Radiobutton(radios, text="Original dataset", variable=self.dataset, value="original",
                        style="Card.TRadiobutton").pack(side="left", padx=(0, 14))
        ttk.Radiobutton(radios, text="My own data", variable=self.dataset, value="custom",
                        style="Card.TRadiobutton").pack(side="left")

        self.pop = tk.IntVar(value=40)
        self.gens = tk.IntVar(value=100)
        ttk.Label(inner, text="Population", style="Field.TLabel").grid(row=0, column=1, sticky="w", padx=(34, 6))
        ttk.Entry(inner, textvariable=self.pop, width=8).grid(row=1, column=1, padx=(34, 6))
        ttk.Label(inner, text="Generations", style="Field.TLabel").grid(row=0, column=2, sticky="w", padx=6)
        ttk.Entry(inner, textvariable=self.gens, width=8).grid(row=1, column=2, padx=6)

        self.run_button = ttk.Button(inner, text="Run GA and MA", style="Run.TButton", command=self.run)
        self.run_button.grid(row=0, column=3, rowspan=2, padx=(28, 16))
        self.progress = ttk.Progressbar(inner, mode="determinate", length=180)
        self.progress.grid(row=1, column=4, sticky="ew")
        inner.grid_columnconfigure(4, weight=1)
        self.set_status("Choose the dataset and press Run")

    # ---------------- tab: input ----------------
    def build_input_tab(self):
        tab = ttk.Frame(self.tabs, padding=(0, 14, 0, 0))
        self.tabs.add(tab, text="Data Input")

        settings = card(tab)
        settings.pack(fill="x")
        s_in = tk.Frame(settings, bg=T.SURFACE)
        s_in.pack(fill="x", padx=12, pady=12)
        self.days_var = tk.IntVar(value=5)
        self.periods_var = tk.IntVar(value=6)
        self.rooms_var = tk.StringVar(value="Room 1:60, Room 2:40, Lab:30")
        ttk.Label(s_in, text="Timetable settings", style="CardTitle.TLabel").grid(row=0, column=0, columnspan=3,
                                                                                    padx=6, pady=(0, 8), sticky="w")
        self.field(s_in, "Days", self.days_var, 6, 1, 0)
        self.field(s_in, "Periods per day", self.periods_var, 8, 1, 1)
        self.field(s_in, "Rooms (name:capacity, separated by commas)", self.rooms_var, 50, 1, 2)
        s_in.grid_columnconfigure(2, weight=1)

        form = card(tab)
        form.pack(fill="x", pady=12)
        f_in = tk.Frame(form, bg=T.SURFACE)
        f_in.pack(fill="x", padx=12, pady=12)
        ttk.Label(f_in, text="Add a course", style="CardTitle.TLabel").grid(row=0, column=0, columnspan=6,
                                                                              padx=6, pady=(0, 8), sticky="w")
        self.f_name, self.f_lect, self.f_group = tk.StringVar(), tk.StringVar(), tk.StringVar()
        self.f_hours, self.f_min, self.f_stud = tk.StringVar(value="3"), tk.StringVar(value="2"), tk.StringVar(value="30")
        fields = [("Course name", self.f_name, 18), ("Lecturer", self.f_lect, 16),
                  ("Groups (separate with commas)", self.f_group, 24),
                  ("Lectures per week", self.f_hours, 8), ("Min. days", self.f_min, 6),
                  ("Students", self.f_stud, 6)]
        for i, (label, var, width) in enumerate(fields):
            self.field(f_in, label, var, width, 1, i)
            f_in.grid_columnconfigure(i, weight=3 if i < 3 else 1)

        buttons = tk.Frame(f_in, bg=T.SURFACE)
        buttons.grid(row=3, column=0, columnspan=6, sticky="w", pady=(14, 0), padx=4)
        ttk.Button(buttons, text="Add course", command=self.add_course).pack(side="left", padx=(0, 8))
        ttk.Button(buttons, text="Load example", style="Secondary.TButton",
                   command=self.load_example).pack(side="left", padx=4)
        ttk.Button(buttons, text="Delete selected", style="Secondary.TButton",
                   command=self.delete_course).pack(side="left", padx=4)
        ttk.Button(buttons, text="Clear all", style="Secondary.TButton",
                   command=self.clear_courses).pack(side="left", padx=4)

        cols = ("Course", "Lecturer", "Groups", "Lectures", "Min days", "Students")
        holder, self.course_table = table_with_scroll(tab, cols, (200, 160, 200, 90, 90, 90), height=8)
        holder.pack(fill="both", expand=True)
        ttk.Label(tab, text="After adding the courses: choose \"My own data\" at the top and press Run.",
                  style="Hint.TLabel").pack(anchor="w", pady=(8, 0))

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
        tab = ttk.Frame(self.tabs, padding=(0, 14, 0, 0))
        self.tabs.add(tab, text="Names")

        top = card(tab)
        top.pack(fill="x", pady=(0, 12))
        t_in = tk.Frame(top, bg=T.SURFACE)
        t_in.pack(fill="x", padx=12, pady=12)
        ttk.Label(t_in, text="Names of the original dataset", style="CardTitle.TLabel").grid(
            row=0, column=0, columnspan=4, padx=6, sticky="w")
        ttk.Label(t_in, text="Select a row, type the name, then press Save.", style="Field.TLabel").grid(
            row=1, column=0, columnspan=4, padx=6, pady=(0, 10), sticky="w")

        ttk.Label(t_in, text="Type", style="Field.TLabel").grid(row=2, column=0, padx=6, sticky="w")
        ttk.Label(t_in, text="Name", style="Field.TLabel").grid(row=2, column=1, padx=6, sticky="w")
        self.kind_box = ttk.Combobox(t_in, values=list(KINDS), state="readonly", width=14)
        self.kind_box.current(0)
        self.kind_box.grid(row=3, column=0, padx=6)
        self.kind_box.bind("<<ComboboxSelected>>", lambda e: self.fill_names_list())

        self.name_var = tk.StringVar()
        ttk.Entry(t_in, textvariable=self.name_var, width=34).grid(row=3, column=1, padx=6, sticky="ew")
        ttk.Button(t_in, text="Save name", command=self.save_one_name).grid(row=3, column=2, padx=10)
        t_in.grid_columnconfigure(3, weight=1)

        cols = ("Code", "Name", "Info")
        holder, self.names_table = table_with_scroll(tab, cols, (110, 260, 460), height=14)
        holder.pack(fill="both", expand=True)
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
        self.tt_tab = ttk.Frame(self.tabs, padding=(0, 14, 0, 0))
        self.tabs.add(self.tt_tab, text="Timetable")

        bar = card(self.tt_tab)
        bar.pack(fill="x")
        b_in = tk.Frame(bar, bg=T.SURFACE)
        b_in.pack(fill="x", padx=12, pady=6)
        ttk.Label(b_in, text="Algorithm", style="Field.TLabel").grid(row=0, column=0, sticky="w", padx=6)
        ttk.Label(b_in, text="View", style="Field.TLabel").grid(row=0, column=1, sticky="w", padx=6)
        self.algo_box = ttk.Combobox(b_in, values=["GA", "MA"], state="readonly", width=6)
        self.algo_box.current(1)
        self.algo_box.grid(row=1, column=0, padx=6)
        self.view_box = ttk.Combobox(b_in, values=["All lectures", "By group", "By lecturer", "By room"],
                                     state="readonly", width=14)
        self.view_box.current(0)
        self.view_box.grid(row=1, column=1, padx=6)
        self.item_label = ttk.Label(b_in, text="Show", style="Field.TLabel")
        self.item_label.grid(row=0, column=2, sticky="w", padx=6)
        self.item_box = ttk.Combobox(b_in, values=[], state="readonly", width=28)
        self.item_box.grid(row=1, column=2, padx=6)
        ttk.Button(b_in, text="Save timetable (Excel)", style="Secondary.TButton",
                   command=self.save_excel).grid(row=1, column=3, padx=(16, 6))
        self.validity = tk.Label(b_in, text="", font=T.font(9, "bold"), padx=12, pady=5, bg=T.SURFACE)
        self.validity.grid(row=1, column=5, padx=6, sticky="e")
        b_in.grid_columnconfigure(4, weight=1)

        self.algo_box.bind("<<ComboboxSelected>>", lambda e: self.show_timetable())
        self.view_box.bind("<<ComboboxSelected>>", lambda e: self.on_view_changed())
        self.item_box.bind("<<ComboboxSelected>>", lambda e: self.show_timetable())

        head = tk.Frame(self.tt_tab, bg=T.BG)
        head.pack(fill="x", pady=(8, 4))
        self.tt_title = tk.Label(head, text="Weekly timetable", bg=T.BG, fg=T.INK, font=T.font(13, "bold"))
        self.tt_title.pack(side="left")
        self.tt_info = tk.Label(head, text="Run the algorithms first to see the timetable", bg=T.BG,
                                fg=T.TEXT_SECONDARY, font=T.font(10))
        self.tt_info.pack(side="right")

        # legend (bottom) is packed before the grid so the grid gets the rest of the space
        legend_card = card(self.tt_tab)
        legend_card.pack(side="bottom", fill="x", pady=(8, 0))
        tk.Label(legend_card, text="Legend", bg=T.SURFACE, fg=T.INK, font=T.font(10, "bold")).pack(
            anchor="w", padx=12, pady=(6, 0))
        self.legend = ScrollFrame(legend_card, T.SURFACE, vertical=True, height=50)
        self.legend.pack(fill="x", padx=8, pady=(0, 8))
        self.legend.canvas.bind("<Configure>", lambda e: (self.legend.fit(), self.layout_legend()), add="+")

        grid_card = card(self.tt_tab)
        grid_card.pack(fill="both", expand=True)
        self.tt_scroll = ScrollFrame(grid_card, T.SURFACE, horizontal=True, vertical=True)
        self.tt_scroll.pack(fill="both", expand=True, padx=1, pady=1)
        self.show_empty_state(self.tt_scroll, "Run the algorithms to see the weekly timetable here.")

    def show_empty_state(self, scroll, text):
        scroll.clear()
        tk.Label(scroll.inner, text=text, bg=T.SURFACE, fg=T.TEXT_SECONDARY, font=T.font(11)).place(
            relx=0.5, rely=0.45, anchor="center")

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
            self.item_box.configure(state="readonly")
            self.item_box.current(0)
            self.item_label.config(text={"By group": "Group", "By lecturer": "Lecturer",
                                         "By room": "Room"}.get(self.view_box.get(), "Show"))
        else:
            self.item_box.set("")
            self.item_box.configure(state="disabled")
            self.item_label.config(text="Show")
        self.show_timetable()

    def current_rows(self):
        best = self.results["ga_best"] if self.algo_box.get() == "GA" else self.results["ma_best"]
        return best, timetable_rows(best, self.problem)

    def card_lines(self, r, mode):
        """The text lines of one session card (display only)."""
        n = self.active_names
        lecturer = readable(n, "lecturers", r["lecturer"])
        room = "Room: " + readable(n, "rooms", r["room"])
        groups = "Group: " + ", ".join(readable(n, "groups", g) for g in r["groups"])
        if mode == "group":
            return [lecturer, room]
        if mode == "lecturer":
            return [room, groups]
        if mode == "room":
            return [lecturer, groups]
        return [lecturer, room, groups]

    def show_timetable(self):
        if self.results is None:
            return
        n, p = self.active_names, self.problem
        best, rows = self.current_rows()
        view = self.view_box.get()
        valid = best["hard"] == 0
        self.tt_info.config(text=f"Hard violations: {best['hard']}    Soft penalties: {best['soft']}")
        self.validity.config(text="Valid timetable" if valid else "Has conflicts",
                             bg=T.AQUA if valid else T.PINK, fg=T.OK_TEXT if valid else T.WARN_TEXT)

        if view == "All lectures":
            keep, mode, title = (lambda r: True), "all", "All lectures"
        else:
            code = self.choices.get(self.item_box.get())
            if code is None:
                return
            if view == "By group":
                keep, mode = (lambda r: code in r["groups"]), "group"
            elif view == "By lecturer":
                keep, mode = (lambda r: r["lecturer"] == code), "lecturer"
            else:
                keep, mode = (lambda r: r["room"] == code), "room"
            title = f"{view[3:].capitalize()}: {self.item_box.get()}"
        self.tt_title.config(text=title)

        course_index = {cid: i for i, cid in enumerate(p["courses"]["course_id"])}
        cells, used = {}, {}
        for r in rows:
            if not keep(r):
                continue
            fill, stripe = T.course_color(course_index.get(r["course"], 0))
            name = readable(n, "courses", r["course"])
            cells.setdefault((r["day"], r["period"]), []).append(
                {"title": name, "lines": self.card_lines(r, mode), "fill": fill, "stripe": stripe})
            used[name] = (fill, stripe)
        self.render_grid(cells, p["num_days"], p["periods_per_day"])
        self.legend_items = sorted((name, fs[0], fs[1]) for name, fs in used.items())
        self.legend_cols = 0
        self.layout_legend()

    def render_grid(self, cells, num_days, periods):
        """Days are ROWS, time slots are COLUMNS."""
        sf = self.tt_scroll
        sf.clear()
        g = sf.inner
        wrap = self.COL_W - 34
        g.grid_columnconfigure(0, minsize=100)
        tk.Label(g, text="Day / Time", bg=T.PERIWINKLE_DEEP, fg=T.TEXT_ON_DARK, font=T.font(10, "bold"),
                 pady=12).grid(row=0, column=0, sticky="nsew", padx=2, pady=2)
        for p, (start, end) in enumerate(T.time_labels(periods)):
            g.grid_columnconfigure(p + 1, weight=1, minsize=self.COL_W)
            tk.Label(g, text=f"{start}\n- {end}", bg=T.BUTTON, fg=T.TEXT_ON_DARK, font=T.font(10, "bold"),
                     pady=6).grid(row=0, column=p + 1, sticky="nsew", padx=2, pady=2)
        for d in range(num_days):
            g.grid_rowconfigure(d + 1, weight=1, minsize=80)
            tk.Label(g, text=day_name(d), bg=T.HEADER_BG, fg=T.INK, font=T.font(10, "bold"),
                     anchor="n", pady=14).grid(row=d + 1, column=0, sticky="nsew", padx=2, pady=2)
            for p in range(periods):
                items = cells.get((d, p))
                if not items:
                    empty = tk.Frame(g, bg=T.EMPTY_SLOT, highlightthickness=1, highlightbackground=T.DIVIDER)
                    empty.grid(row=d + 1, column=p + 1, sticky="nsew", padx=2, pady=2)
                    tk.Label(empty, text="Free", bg=T.EMPTY_SLOT, fg=T.EMPTY_SLOT_TEXT,
                             font=T.font(9)).place(relx=0.5, rely=0.5, anchor="center")
                    continue
                slot = tk.Frame(g, bg=T.SURFACE, highlightthickness=1, highlightbackground=T.BORDER)
                slot.grid(row=d + 1, column=p + 1, sticky="nsew", padx=2, pady=2)
                for item in items:
                    box = tk.Frame(slot, bg=item["fill"])
                    box.pack(fill="x", padx=4, pady=3)
                    tk.Frame(box, bg=item["stripe"], width=5).pack(side="left", fill="y")
                    body = tk.Frame(box, bg=item["fill"])
                    body.pack(side="left", fill="both", expand=True, padx=8, pady=6)
                    tk.Label(body, text=item["title"], bg=item["fill"], fg=T.INK, font=T.font(9, "bold"),
                             wraplength=wrap, justify="left", anchor="w").pack(fill="x")
                    tk.Label(body, text="\n".join(item["lines"]), bg=item["fill"], fg=T.INK_SOFT,
                             font=T.font(8), wraplength=wrap, justify="left", anchor="w").pack(fill="x")

    def layout_legend(self):
        """Place the legend swatches in as many columns as fit the width."""
        inner = self.legend.inner
        width = max(self.legend.canvas.winfo_width(), 300)
        cols = max(1, width // 235)
        if cols == self.legend_cols and inner.winfo_children():
            return
        self.legend_cols = cols
        for child in inner.winfo_children():
            child.destroy()
        for i, (name, fill, stripe) in enumerate(self.legend_items):
            item = tk.Frame(inner, bg=T.SURFACE)
            item.grid(row=i // cols, column=i % cols, sticky="w", padx=(6, 14), pady=2)
            tk.Frame(item, bg=fill, width=16, height=16, highlightthickness=2,
                     highlightbackground=stripe).pack(side="left")
            tk.Label(item, text=name, bg=T.SURFACE, fg=T.TEXT, font=T.font(9)).pack(side="left", padx=6)
        if not self.legend_items:
            tk.Label(inner, text="Course colours appear here after you run the algorithms.", bg=T.SURFACE,
                     fg=T.TEXT_SECONDARY, font=T.font(9)).grid(row=0, column=0, sticky="w", padx=6)

    # ---------------- Excel export ----------------
    def style_excel(self, writer, flat_name, grid_names):
        from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
        hexc = lambda c: c.lstrip("#")
        side = Side(style="thin", color=hexc(T.BORDER))
        border = Border(left=side, right=side, top=side, bottom=side)
        head_fill = PatternFill("solid", fgColor=hexc(T.BUTTON))
        head_font = Font(bold=True, color=hexc(T.CREAM), name="Calibri", size=11)
        day_fill = PatternFill("solid", fgColor=hexc(T.HEADER_BG))
        busy_fill = PatternFill("solid", fgColor=hexc(T.mix(T.SKY, T.CREAM, 0.55)))
        free_fill = PatternFill("solid", fgColor=hexc(T.EMPTY_SLOT))
        center = Alignment(horizontal="center", vertical="center", wrap_text=True)
        top_left = Alignment(horizontal="left", vertical="top", wrap_text=True)

        ws = writer.sheets[flat_name]
        for cell in ws[1]:
            cell.fill, cell.font, cell.alignment, cell.border = head_fill, head_font, center, border
        for col in ws.columns:
            longest = max(len(str(c.value)) if c.value is not None else 0 for c in col)
            ws.column_dimensions[col[0].column_letter].width = min(max(longest + 4, 12), 48)
        for r_idx, row in enumerate(ws.iter_rows(min_row=2), start=2):
            for cell in row:
                cell.border, cell.alignment = border, top_left
                if r_idx % 2 == 1:
                    cell.fill = free_fill
        ws.row_dimensions[1].height = 24
        ws.freeze_panes = "A2"
        ws.auto_filter.ref = ws.dimensions

        for name in grid_names:
            ws = writer.sheets[name]
            ws.column_dimensions["A"].width = 16
            for cell in ws[1]:
                cell.fill, cell.font, cell.alignment, cell.border = head_fill, head_font, center, border
            ws.row_dimensions[1].height = 26
            for r_idx, row in enumerate(ws.iter_rows(min_row=2), start=2):
                most = 1
                for c_idx, cell in enumerate(row):
                    cell.border = border
                    if c_idx == 0:
                        cell.fill, cell.font, cell.alignment = day_fill, Font(bold=True, color=hexc(T.INK)), center
                        continue
                    ws.column_dimensions[cell.column_letter].width = 30
                    if cell.value:
                        cell.fill, cell.alignment = busy_fill, top_left
                        most = max(most, sum(len(part) // 30 + 1 for part in str(cell.value).split(" / ")))
                    else:
                        cell.fill, cell.alignment = free_fill, center
                ws.row_dimensions[r_idx].height = max(48, 16 * most)
            ws.freeze_panes = "B2"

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

        labels = T.time_labels(p["periods_per_day"])
        flat = pd.DataFrame([{
            "Day": day_name(r["day"]), "Period": r["period"] + 1,
            "Time": f"{labels[r['period']][0]} - {labels[r['period']][1]}" if r["period"] < len(labels) else "",
            "Course": readable(n, "courses", r["course"]), "Lecturer": readable(n, "lecturers", r["lecturer"]),
            "Groups": ", ".join(readable(n, "groups", g) for g in r["groups"]),
            "Room": readable(n, "rooms", r["room"])} for r in rows])
        try:
            grid_names = []
            with pd.ExcelWriter(path, engine="openpyxl") as writer:
                flat.to_excel(writer, sheet_name="All lectures", index=False)
                for g in p["curricula"]["group_id"]:
                    grid = make_grid(rows, lambda r: g in r["groups"],
                                     lambda r: f"{readable(n, 'courses', r['course'])} ({readable(n, 'lecturers', r['lecturer'])}) - {readable(n, 'rooms', r['room'])}")
                    cols, table = grid_to_days_table(grid, p["num_days"], p["periods_per_day"])
                    name = sheet_name("Group " + readable(n, "groups", g))
                    pd.DataFrame(table, columns=cols).to_excel(writer, sheet_name=name, index=False)
                    grid_names.append(name)
                for lec in sorted(p["courses"]["lecturer_id"].unique()):
                    grid = make_grid(rows, lambda r: r["lecturer"] == lec,
                                     lambda r: f"{readable(n, 'courses', r['course'])} - {readable(n, 'rooms', r['room'])}")
                    cols, table = grid_to_days_table(grid, p["num_days"], p["periods_per_day"])
                    name = sheet_name("Lecturer " + readable(n, "lecturers", lec))
                    pd.DataFrame(table, columns=cols).to_excel(writer, sheet_name=name, index=False)
                    grid_names.append(name)
                self.style_excel(writer, "All lectures", grid_names)
            messagebox.showinfo("Done", "File saved")
        except Exception as e:
            messagebox.showerror("Error", f"{e}\n(If the error mentions openpyxl, run: pip install openpyxl)")

    # ---------------- tab: dashboard ----------------
    def build_dashboard_tab(self):
        self.dash_tab = ttk.Frame(self.tabs, padding=(0, 14, 0, 0))
        self.tabs.add(self.dash_tab, text="Dashboard")
        self.dash_body = tk.Frame(self.dash_tab, bg=T.BG)
        self.dash_body.pack(fill="both", expand=True)
        self.update_dashboard()

    def update_dashboard(self):
        for child in self.dash_body.winfo_children():
            child.destroy()
        self.dash_canvases = []
        r = self.results
        if r is None:
            empty = card(self.dash_body)
            empty.pack(fill="both", expand=True)
            tk.Label(empty, text="Run the algorithms to see the results dashboard.", bg=T.SURFACE,
                     fg=T.TEXT_SECONDARY, font=T.font(11)).place(relx=0.5, rely=0.45, anchor="center")
            return

        ga, ma = r["ga_best"], r["ma_best"]
        metrics = [  # title, GA value, MA value, text, which is better ("high", "low" or None)
            ("Best fitness", ga["fitness"], ma["fitness"], fmt_number, "high"),
            ("Hard violations", ga["hard"], ma["hard"], fmt_number, "low"),
            ("Soft penalties", ga["soft"], ma["soft"], fmt_number, "low"),
            ("Execution time", r["ga_time"], r["ma_time"], lambda v: f"{v:.1f} s", "low"),
            ("Best generation", best_generation(r["ga_history"]), best_generation(r["ma_history"]),
             fmt_number, None),
        ]
        row = tk.Frame(self.dash_body, bg=T.BG)
        row.pack(fill="x")
        for i, (title, a, b, fmt, better) in enumerate(metrics):
            row.grid_columnconfigure(i, weight=1, uniform="kpi")
            box = card(row)
            box.grid(row=0, column=i, sticky="nsew", padx=(0 if i == 0 else 6, 0 if i == len(metrics) - 1 else 6))
            tk.Label(box, text=title, bg=T.SURFACE, fg=T.TEXT_SECONDARY, font=T.font(10)).pack(
                anchor="w", padx=14, pady=(12, 4))
            for label, value, color in (("GA", a, T.GA_COLOR), ("MA", b, T.MA_COLOR)):
                other = b if label == "GA" else a
                wins = (better == "high" and value > other) or (better == "low" and value < other)
                line = tk.Frame(box, bg=T.SURFACE)
                line.pack(fill="x", padx=14, pady=2)
                tk.Frame(line, bg=color, width=10, height=10).pack(side="left", padx=(0, 8))
                tk.Label(line, text=label, bg=T.SURFACE, fg=T.TEXT_SECONDARY, font=T.font(9, "bold"),
                         width=3, anchor="w").pack(side="left")
                tk.Label(line, text=fmt(value), bg=T.SURFACE, fg=T.INK,
                         font=T.font(15 if wins else 13, "bold" if wins else "normal")).pack(side="left", padx=4)
                if wins:
                    tk.Label(line, text="better", bg=T.AQUA, fg=T.OK_TEXT, font=T.font(8, "bold"),
                             padx=6).pack(side="left", padx=4)
            tk.Frame(box, bg=T.SURFACE, height=10).pack()

        chart_card = card(self.dash_body)
        chart_card.pack(fill="both", expand=True, pady=(12, 0))
        self.embed_figure(chart_card, graph_comparison(r), self.dash_canvases)

    def embed_figure(self, parent, fig, store):
        canvas = FigureCanvasTkAgg(fig, master=parent)
        widget = canvas.get_tk_widget()
        widget.configure(bg=T.SURFACE, highlightthickness=0)
        widget.pack(fill="both", expand=True, padx=10, pady=10)
        canvas.draw()
        attach_hover(canvas, fig)
        store.append(canvas)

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

        self.set_status("Running... please wait", "busy")
        self.run_button.state(["disabled"])
        self.progress.configure(mode="indeterminate")
        self.progress.start(12)
        self.root.update()
        try:
            results = run_both(problem, population, generations)
        except RuntimeError as e:
            messagebox.showerror("Error", f"Could not build an initial timetable for this data.\nTry adding more rooms or periods.\n{e}")
            self.set_status("Failed", "warn")
            return
        finally:
            self.progress.stop()
            self.progress.configure(mode="determinate", value=0)
            self.run_button.state(["!disabled"])

        self.problem, self.results, self.active_names = problem, results, names
        self.draw_graphs()
        self.update_dashboard()
        self.on_view_changed()
        self.tabs.select(self.tt_tab)
        both_ok = results["ga_best"]["hard"] == 0 and results["ma_best"]["hard"] == 0
        self.set_status(f"Done. GA hard={results['ga_best']['hard']} | MA hard={results['ma_best']['hard']}",
                        "ok" if both_ok else "warn")

    def draw_graphs(self):
        for frame in self.graph_frames:
            self.tabs.forget(frame)
            frame.destroy()
        self.graph_frames = []
        self.graph_canvases = []
        for title, make_graph in GRAPHS:
            frame = ttk.Frame(self.tabs, padding=(0, 14, 0, 0))
            self.tabs.add(frame, text=title)
            holder = card(frame)
            holder.pack(fill="both", expand=True)
            self.embed_figure(holder, make_graph(self.results), self.graph_canvases)
            self.graph_frames.append(frame)


if __name__ == "__main__":
    root = tk.Tk()
    App(root)
    root.mainloop()
