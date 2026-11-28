# Faculty Timetable Scheduling

## Project Overview

This project focuses on preparing and organizing the data required for a Faculty Timetable Scheduling system.

It reads course scheduling data from a `.ctt` input file, validates and processes the data, creates the required data structures, and exports the results into CSV files.

The prepared data can then be used as input for the next stages of the timetable scheduling process.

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
│   └── sessions.py
│
└── main.py
```

## Files Description

### 1. main.py

The main entry point of the project.

Responsibilities:
- Coordinates the data preparation process.
- Reads the input file.
- Calls the required functions from the source modules.
- Validates and organizes the loaded data.
- Generates the required data structures.
- Saves the processed data into CSV files.
- Displays basic information about the processed data.

### 2. data/comp01.ctt

The input dataset used by the project.

It contains the original scheduling information, including:
- Courses
- Rooms
- Curricula
- Unavailability constraints

The data is read and processed by the data loader module.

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
- **Course:** Represents a course and its information.
- **Room:** Represents an available room.
- **StudentGroup:** Represents a student group.
- **Lecturer:** Represents a lecturer.
- **Session:** Represents a course session.

These entities help organize the project data into structured objects.

### 5. src/requirements_matrix.py

Responsible for generating the matrices required for timetable preparation.

It includes:
- **Requirements Matrix:** Represents the weekly teaching-hour requirements for lecturers and courses.
- **Course Availability Matrix:** Represents the available and unavailable time slots for courses.
- **Lecturer Availability Matrix:** Represents lecturer availability based on the availability of their assigned courses.

### 6. src/sessions.py

Responsible for preparing course sessions.

Main responsibilities:
- Creating session objects based on the required weekly teaching hours.
- Organizing the generated sessions.
- Converting session information into a Pandas DataFrame.

## Output Files

The processed data is saved in the `outputs/` directory.

| File | Description |
|---|---|
| `courses.csv` | Contains the extracted course information. |
| `rooms.csv` | Contains the available room information. |
| `curricula.csv` | Contains the curriculum information. |
| `unavailability.csv` | Contains the original unavailability constraints. |
| `requirements_matrix.csv` | Contains the lecturer-course weekly requirements matrix. |
| `course_availability.csv` | Represents course availability across time slots. |
| `lecturer_availability.csv` | Represents lecturer availability across time slots. |
| `sessions.csv` | Contains the generated course sessions. |

## Technologies Used

- **Python:** Main programming language.
- **Pandas:** Used for data loading, manipulation, validation, and CSV generation.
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
 Data Organization
        |
        v
 Requirements Matrices
        |
        v
   Session Creation
        |
        v
   CSV Output Files
```

## Project Scope

This part of the project focuses on **Data Loading, Validation, and Preprocessing**.

Its main goal is to transform the original scheduling dataset into structured and organized data that can be used by the following stages of the Faculty Timetable Scheduling system.
