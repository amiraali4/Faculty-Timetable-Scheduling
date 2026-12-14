# run_ga.py
# Runs the Genetic Algorithm and saves the results in outputs/

import os
import sys

# work from the project folder, wherever the script is started from
os.chdir(os.path.dirname(os.path.abspath(__file__)))
sys.path.append("src")

import pandas as pd
from main import load_problem
from constraints import build_session_map
from genetic_algorithm import run_genetic_algorithm

CROSSOVER_TYPE = "single_point"  # options: "single_point", "two_point", "multi_point"
NUM_POINTS = 3


def save_plot(history_df, file_path):
    # optional: the graph is skipped if matplotlib is not installed
    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        return
    fig, axes = plt.subplots(2, 1, figsize=(9, 7), sharex=True)
    axes[0].plot(history_df["generation"], history_df["hard_violations"])
    axes[0].set_ylabel("Hard violations (best)")
    axes[1].plot(history_df["generation"], history_df["soft_penalties"])
    axes[1].set_ylabel("Soft penalties (best)")
    axes[1].set_xlabel("Generation")
    fig.tight_layout()
    fig.savefig(file_path, dpi=150)


def save_timetable(chromosome, problem, file_path):
    sessions_map = build_session_map(problem)
    rows = []
    for g in sorted(chromosome.genes, key=lambda g: (g.day, g.period, g.room_id)):
        s = sessions_map[g.session_id]
        rows.append(
            [
                g.day,
                g.period,
                g.room_id,
                g.session_id,
                s.course_id,
                s.lecturer_id,
                s.num_students,
            ]
        )
    columns = [
        "day",
        "period",
        "room_id",
        "session_id",
        "course_id",
        "lecturer_id",
        "num_students",
    ]
    pd.DataFrame(rows, columns=columns).to_csv(file_path, index=False)


if __name__ == "__main__":
    problem = load_problem("data/comp01.ctt")
    best, history, stop_reason = run_genetic_algorithm(
        problem,
        crossover_type=CROSSOVER_TYPE,
        num_points=NUM_POINTS,
        seed=42,
    )

    os.makedirs("outputs", exist_ok=True)
    save_timetable(best["chromosome"], problem, "outputs/best_timetable.csv")
    history_df = pd.DataFrame(history)
    history_df.to_csv("outputs/fitness_history.csv", index=False)
    save_plot(history_df, "outputs/fitness_history.png")

    print("Crossover type:", CROSSOVER_TYPE)
    print("Stopped because it", stop_reason)
    print("Best found in generation:", best["generation"])
    print("Hard violations:", best["hard"])
    print("Soft penalties:", best["soft"])
    print(f"Fitness: {best['fitness']:.8f}")