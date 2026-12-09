# Faculty Timetable Scheduling Using Genetic and Memetic Algorithms

## Project Overview

This project focuses on solving the Faculty Timetable Scheduling Problem using **Genetic Algorithms (GA)** and **Memetic Algorithms (MA)**.

The system processes the original scheduling dataset, validates and organizes the input data, generates course sessions, and prepares the required data structures for timetable generation.

It also represents possible timetables as chromosomes, evaluates them using hard and soft constraints, and calculates fitness scores to measure the quality of each solution.

The main objective is to generate a valid and optimized timetable while minimizing scheduling conflicts and satisfying the faculty's requirements.

## Project Structure

```text
Faculty-Timetable-Scheduling/
│
├── data/
│   └── comp01.ctt
│
├── outputs/
│   ├── courses.csv
│   ├── rooms.csv
│   ├── curricula.csv
│   ├── unavailability.csv
│   ├── requirements_matrix.csv
│   ├── course_availability.csv
│   ├── lecturer_availability.csv
│   └── sessions.csv
│
├── src/
│   ├── data_loader.py
│   ├── entities.py
│   ├── requirements_matrix.py
│   ├── sessions.py
│   ├── chromosome.py
│   ├── constraints.py
│   └── fitness.py
│
└── main.py
```

## Files Description

### 1. main.py

The main entry point of the project.

Responsibilities:
- Coordinates the project workflow.
- Loads and validates the input dataset.
- Calls the required preprocessing functions.
- Generates requirements and availability matrices.
- Creates course sessions.
- Builds the initial population of chromosomes.
- Initializes the session and course-curriculum mappings.
- Evaluates a chromosome using the fitness function.
- Exports the processed data into CSV files.
- Displays basic information and evaluation results.

### 2. data/comp01.ctt

The input dataset used by the project.

It contains the original scheduling information, including:
- Courses and their scheduling requirements.
- Available rooms and their capacities.
- Curricula and their associated courses.
- Lecturer information.
- Course unavailability constraints.

The dataset is read and processed by the data loader module.

### 3. src/data_loader.py

Responsible for reading and validating the input data.

Main responsibilities:
- Reading the `.ctt` file.
- Extracting the different data sections.
- Organizing the extracted information into Pandas DataFrames.
- Checking data consistency and validating the input.
- Exporting the extracted data into CSV files.

### 4. src/entities.py

Contains the main entity classes used to represent the scheduling components.

These classes include:
- **Course:** Represents a course and its scheduling requirements.
- **Room:** Represents an available room and its capacity.
- **StudentGroup:** Represents a student group or curriculum.
- **Lecturer:** Represents a lecturer.
- **Session:** Represents an individual teaching session.

These entities provide structured representations of the scheduling data.

### 5. src/requirements_matrix.py

Responsible for generating the matrices required for timetable preparation.

It includes:

- **Requirements Matrix:** Represents the weekly teaching-hour requirements of lecturers for different courses.
- **Course Availability Matrix:** Represents the available and unavailable time slots for each course.
- **Lecturer Availability Matrix:** Represents lecturer availability derived from the availability of their assigned courses.

### 6. src/sessions.py

Responsible for preparing individual course sessions.

Main responsibilities:
- Creating session objects based on the required weekly teaching hours.
- Assigning unique identifiers to generated sessions.
- Organizing the generated sessions.
- Converting session information into a Pandas DataFrame.

### 7. src/chromosome.py

Responsible for representing possible timetable solutions and generating the initial population.

Main responsibilities:
- Defining the Gene and Chromosome representations.
- Representing each teaching session through a gene containing its session ID, day, period, and assigned room.
- Generating initial chromosomes.
- Creating an initial population of candidate timetables.

### 8. src/constraints.py

Responsible for checking the validity of generated timetable solutions.

It implements hard and soft constraint checks.

**Hard Constraints:**
- **Room Occupancy:** Prevents multiple sessions from using the same room at the same time.
- **Lecturer Conflict:** Prevents a lecturer from teaching multiple sessions simultaneously.
- **Curriculum Conflict:** Prevents courses belonging to the same curriculum from being scheduled simultaneously.
- **Course Availability:** Ensures that courses are scheduled only in available time slots.
- **Weekly Hours:** Ensures that each course receives its required number of weekly sessions.
- **Session Integrity:** Ensures that every expected session appears exactly once in a chromosome.

**Soft Constraints:**
- **Minimum Working Days:** Encourages courses to be distributed across their required minimum number of working days.
- **Room Capacity:** Penalizes assigning sessions to rooms that exceed the allowed capacity threshold.

The constraint-checking functions return violation counts or penalties used by the fitness function.

### 9. src/fitness.py

Responsible for evaluating the quality of a chromosome.

Main responsibilities:
- Calculating the total hard constraint violations.
- Calculating the total soft constraint penalties.
- Applying penalty weights to prioritize hard constraints.
- Computing the fitness score for each candidate timetable.

The fitness function uses the following approach:

```python
total_penalty = (hard_violations * 1000) + soft_penalties

fitness = 1 / (1 + total_penalty)
```

A higher fitness score indicates a better timetable solution, while a chromosome with no violations achieves the maximum fitness score of 1.

## Output Files

The processed data is saved in the `outputs/` directory.

| File | Description |
|---|---|
| `courses.csv` | Contains the extracted course information. |
| `rooms.csv` | Contains the available room information and capacities. |
| `curricula.csv` | Contains curriculum information and associated courses. |
| `unavailability.csv` | Contains the original course unavailability constraints. |
| `requirements_matrix.csv` | Contains the lecturer-course weekly requirements matrix. |
| `course_availability.csv` | Represents course availability across time slots. |
| `lecturer_availability.csv` | Represents lecturer availability across time slots. |
| `sessions.csv` | Contains the generated course sessions. |

## Technologies Used

- **Python:** Main programming language.
- **Pandas:** Used for data loading, manipulation, validation, and CSV generation.
- **Genetic Algorithms (GA):** Used to evolve candidate timetable solutions.
- **Memetic Algorithms (MA):** Used to enhance candidate solutions through additional local improvement.
- **CSV:** Used to store and exchange the prepared data.

## How to Run

1. Make sure Python is installed.
2. Install the required library:

```bash
pip install pandas
```

3. Open a terminal in the project root directory.
4. Run the main script:

```bash
python main.py
```

## Project Workflow

```text
       Input Dataset (.ctt)
                |
                v
          Data Loading
                |
                v
         Data Validation
                |
                v
         Data Processing
                |
                v
       Requirements Matrices
                |
                v
         Session Creation
                |
                v
      Chromosome Representation
                |
                v
       Initial Population
                |
                v
      Constraint Evaluation
                |
                v
         Fitness Function
                |
                v
       GA / MA Optimization
                |
                v
       Optimized Timetable
```

## Project Scope

The project covers the complete timetable scheduling workflow, from processing the original dataset to generating and evaluating candidate timetable solutions.

It is divided into several main stages:

1. **Data Preparation:** Loading, validating, and organizing the original scheduling information.
2. **Timetable Representation:** Creating sessions, genes, chromosomes, and the initial population.
3. **Constraint Evaluation:** Checking hard and soft constraints to identify scheduling violations.
4. **Fitness Evaluation:** Measuring the quality of candidate timetable solutions.
5. **Optimization:** Applying Genetic and Memetic Algorithm techniques to improve timetable solutions.

The final goal is to produce a timetable that satisfies the required scheduling constraints while improving the overall quality of the generated solution.