# GPA Calculator

A beginner-friendly command-line GPA calculator for SBCC students.

## Main features

- Calculates term and cumulative GPA using SBCC grade points.
- Add, edit, and remove named courses, organized by semester.
- Saves courses automatically between runs.
- Includes an in-program quick start and input validation.

## Start the program

In a new VS Code integrated terminal, type:

```bash
start
```

If the terminal was already open when you opened the project, open a new one
for the `start` command to be added to its PATH. You can also launch directly
with Python from the project folder:

```bash
python3 gpa_calculator.py
```

The program displays an in-app quick start on first launch. Choose **H** from
the menu any time to see the instructions again. Enter courses one at a time;
reuse a semester name to group courses from the same term. Type **END** at any
prompt to exit.

When adding or editing a course, you can enter an optional course name before
the grade and credit hours. Leave it blank if you do not want to record a name;
course names appear in the course summary and are saved with your other data.

Course data is saved automatically to `gpa_data.json` in the folder where you
run the program. The data file is excluded from Git so grades are not committed.

## SBCC grading scale

The calculator follows the grade-point values in the
[SBCC 2026–2027 General Catalog](https://catalog.sbcc.edu/academic-standards-policies/#):
A+ and A = 4.0, A- = 3.7, B+ = 3.3, B = 3.0, B- = 2.7, C+ = 2.3,
C = 2.0, D+ = 1.3, D = 1.0, D- = 0.7, and F and FW = 0.0. SBCC does not
list a C- grade.

P, NP, SP, I, IP, RD, W, MW, EW, CR, and NC do not have grade-point values in
the catalog's GPA scale, so the calculator accepts these grades but excludes
their credit hours from the GPA calculation. A GPA cannot be calculated if all
entered courses have grades without grade-point values.

The terminal uses color when supported; color is disabled when output is
redirected or the `NO_COLOR` environment variable is set.

## Run tests

```bash
python3 -m unittest
```