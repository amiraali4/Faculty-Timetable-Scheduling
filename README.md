# Faculty Timetable Scheduling Using Genetic and Memetic Algorithms
## Project Overview
This project addresses the Faculty Timetable Scheduling Problem using Genetic Algorithms (GA) and Memetic Algorithms (MA).

The system reads and validates a timetable dataset, prepares the scheduling data, creates individual teaching sessions, and represents candidate timetables as chromosomes. It evaluates each candidate using hard and soft constraints, then applies optimization techniques to improve timetable quality.

The project also includes a Tkinter graphical user interface (GUI). Through the GUI, users can load the example dataset or create a custom scheduling problem, run GA and MA, view timetable results and comparison charts, and export timetable data to Excel.

The main objective is to produce a timetable with as few scheduling conflicts and constraint penalties as possible.
## Project Structure
Faculty-Timetable-Scheduling/
│
├── data/
│   ├── comp01.ctt
│   └── custom.ctt
│
├── outputs/
│   ├── best_timetable.csv
│   ├── course_availability.csv
│   ├── courses.csv
│   ├── curricula.csv
│   ├── fitness_history.csv
│   ├── fitness_history.png
│   ├── lecturer_availability.csv
│   ├── ma_fitness_history.csv
│   ├── requirements_matrix.csv
│   ├── rooms.csv
│   ├── sessions.csv
│   └── unavailability.csv
│
├── src/
│   ├── chromosome.py
│   ├── constraints.py
│   ├── data_loader.py
│   ├── entities.py
│   ├── fast_fitness.py
│   ├── fitness.py
│   ├── genetic_algorithm.py
│   ├── local_search.py
│   ├── memetic_algorithm.py
│   ├── requirements_matrix.py
│   └── sessions.py
│
├── GUI.py
├── main.py
├── names.json
├── theme.py
└── README.md
## Main Components
1. main.py
The command-line entry point of the project. It:
- Loads and validates data/comp01.ctt.
- Builds the requirements and availability matrices.
- Generates the course sessions and initial chromosome population.
- Builds the mappings needed for constraint evaluation.
- Compares the regular and optimized fitness evaluators.
- Exports the processed input data to CSV files.
- Runs the Memetic Algorithm and saves the best timetable and MA fitness history.
2. Input Dataset — data/comp01.ctt
The example dataset in the .ctt format contains the scheduling information, including:
- Courses and their requirements.
- Rooms and their capacities.
- Curricula and their associated courses.
- Lecturer assignments.
- Course unavailability information.
The GUI can also create and use a custom dataset, which is saved as data/custom.ctt.
3. src/data_loader.py
Reads the .ctt dataset, extracts its sections into Pandas DataFrames, checks the data for consistency, and exports the extracted data to CSV files.
4. src/entities.py
Defines the data classes used by the project, including the Session representation used when generating individual teaching sessions.
5. src/requirements_matrix.py
Builds the data structures needed before timetable generation:
- Requirements Matrix: Represents the weekly teaching requirements for courses and lecturers.
- Course Availability Matrix: Represents the available time slots for each course.
- Lecturer Availability Matrix: Derives lecturer availability from the availability of their assigned courses.
6. src/sessions.py
Creates individual sessions according to the weekly requirements of each course, assigns session identifiers, and converts the generated sessions into a DataFrame for export.
7. src/chromosome.py
Defines the timetable representation:
- A Gene represents one teaching session and stores its session ID, day, period, and assigned room.
- A Chromosome represents a complete candidate timetable as a collection of genes.
- The module creates and validates chromosomes and generates the initial population.
8. src/constraints.py
Checks candidate timetables against the implemented hard and soft constraints.

Hard constraints:
- Room Occupancy: Prevents two sessions from using the same room at the same time.
- Lecturer Conflict: Prevents a lecturer from teaching more than one session at the same time.
- Curriculum Conflict: Prevents sessions belonging to the same curriculum from overlapping.
- Course Availability: Checks that sessions are assigned to available time slots.
- Weekly Hours: Checks that the required number of sessions is scheduled for each course.
- Session Integrity: Checks that every expected session appears exactly once.
Soft constraints:
- Minimum Working Days: Penalizes courses that are not distributed across their required minimum number of working days.
- Room Capacity: Penalizes assigning a course to a room when the number of students exceeds the implemented capacity threshold (110% of the room capacity).
- Student Schedule Gaps: Penalizes gaps of two or more periods between sessions in a curriculum's daily schedule.
9. src/fitness.py and src/fast_fitness.py
fitness.py calculates hard violations, soft penalties, and the fitness score for a chromosome. fast_fitness.py provides an optimized evaluator used by the algorithms when its results match the regular fitness evaluator.

The fitness calculation is:
total_penalty = (hard_violations * 1000) + soft_penalties
fitness = 1 / (1 + total_penalty)
Hard constraint violations receive a higher weight than soft penalties. A higher fitness score represents a better timetable. A timetable with zero hard violations and zero soft penalties receives a fitness score of 1.
10. src/genetic_algorithm.py
Implements the Genetic Algorithm. Its main operations include:
- Initial population generation.
- Fitness evaluation and population ranking.
- Tournament selection.
- Crossover (single-point, two-point, and multi-point options).
- Mutation.
- Elitism.
- Repeated generations and termination conditions.
- Recording fitness and population-diversity history.
11. src/local_search.py
Implements a hill-climbing local search that tries to improve a timetable by generating neighboring solutions. The available moves include moving a session to another available time slot, swapping two sessions' time slots, and changing a session's room. An improving neighbor is accepted.
12. src/memetic_algorithm.py
Combines the Genetic Algorithm with local search. Local search is applied to selected candidate solutions according to the configured probability. The module records the MA fitness history in outputs/ma_fitness_history.csv.
13. GUI.py and theme.py
GUI.py provides the graphical interface. It allows users to:
- Load the example dataset or enter a custom scheduling problem.
- Edit readable names for courses, lecturers, groups, and rooms.
- Run GA and MA and compare their results.
- View generated timetables and performance charts.
- Export timetable views to an Excel workbook.
theme.py contains the GUI styling settings. names.json stores the readable names used by the interface.
## Output Files
The project creates or updates files in the outputs/ directory.
File	Description
courses.csv	Extracted course information.
rooms.csv	Available rooms and their capacities.
curricula.csv	Curricula and their associated courses.
unavailability.csv	Course unavailability information from the dataset.
requirements_matrix.csv	Weekly course and lecturer requirements.
course_availability.csv	Course availability across the weekly time slots.
lecturer_availability.csv	Lecturer availability across the weekly time slots.
sessions.csv	Generated teaching sessions.
best_timetable.csv	Best timetable produced by the command-line MA run.
fitness_history.csv	GA fitness history, when generated by the corresponding run.
ma_fitness_history.csv	Fitness history recorded by the MA run.
fitness_history.png	Fitness-history plot, when generated.


The GUI also provides an option to export timetable data to an Excel file chosen by the user.
## Technologies Used
- Python — Main programming language.
- Pandas — Data loading, processing, and CSV export.
- NumPy — Numerical and data-processing support.
- Matplotlib — Fitness and comparison charts in the GUI.
- Tkinter — Graphical user interface (included with many Python installations).
- OpenPyXL — Excel workbook export through Pandas.
- CSV / Excel — Storage and export formats for processed data and timetable results.
## Installation
1. Install Python 3.
2. Open a terminal in the project root directory.
3. Install the required Python packages:
pip install pandas numpy matplotlib openpyxl
Tkinter is part of the Python standard library on many installations. On some Linux distributions, it may need to be installed separately through the operating system's package manager.
## How to Run
Run the command-line workflow
python main.py
This loads the example dataset, prepares the scheduling data, runs the Memetic Algorithm with the parameters configured in main.py, and saves the resulting timetable and MA history in outputs/.
## Launch the graphical interface
python GUI.py
Use the GUI to load the example data or create a custom problem, run GA and MA, compare their results, view timetables and charts, and export timetable data to Excel.
## Project Workflow
              Input Dataset (.ctt)
                       |
                       v
                Data Loading
                       |
                       v
                Data Validation
                       |
                       v
              Data Preparation
                       |
                       v
             Requirements Matrices
                       |
                       v
                Session Creation
                       |
                       v
          Gene and Chromosome Creation
                       |
                       v
              Initial Population
                       |
                       v
             Constraint Evaluation
                       |
                       v
                Fitness Evaluation
                       |
                       v
                GA Optimization
                       |
              +--------+--------+
              |                 |
              v                 v
         Best GA Result    Local Search
                                |
                                v
                         MA Optimization
              |                 |
              +--------+--------+
                       |
                       v
                Timetable Results
                       |
                       v
              CSV / Excel Export
## Project Scope
The project covers the main stages of the timetable scheduling process:
1. Data Preparation: Loading, validating, and organizing the original scheduling information.
2. Timetable Representation: Generating sessions, genes, chromosomes, and an initial population.
3. Constraint Evaluation: Checking hard constraints and calculating soft constraint penalties.
4. Fitness Evaluation: Measuring the quality of each candidate timetable.
5. Optimization: Using a Genetic Algorithm to evolve candidate timetables and a Memetic Algorithm to enhance the search with local improvement.
6. Results and Visualization: Displaying timetable results, comparing algorithm performance, and exporting results.
The goal is to generate a high-quality timetable that satisfies the scheduling requirements while minimizing conflicts and other penalties.