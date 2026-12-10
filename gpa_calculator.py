# AI DEVELOPMENT LOG
#
# Copilot Prompt 1: 
#
# "Add an option to enter the course name when entering the credits and grade so we can keep track"
#
# Copilot Prompt 2: 
#
# "Lets make a project using python for my CS 101 class. Can you make a GPA calculator tool that students could use."
#
# Copilot Prompt 3:
#
# "Make sure it aligns with SBCC's grading system."
#
# Copilot Prompt 4:
#
# "Ensure its easy to use for new users"
#
# Copilot Prompt 5:
#
# "make it also pleasant to the eyes"
#
# One problem or bug I encountered:
#
# At first, there was no way to remove a class if I made a mistake when entering grades.
#
# How I fixed it:
#
# I asked Copilot to add a feature so we can remove incorrect courses/grades/etc. without having to start all over.
#
# One change I made myself without Copilot:
#
# I changed the title of the calculator from "GPA Calculator" to "Santa Barbara City College GPA Calculator"
#
# One feature of my project that I am most proud of:
#
# I am most proud of how easy it is to use the program for new users. The program gives lots of guidance step-by-step instead of front-loading it all in the beginning.
#
# 1. What does your program do?
#
# My program allows students to input their grades to make various GPA calculations. It calculates projected, cumulative, and semester GPA.
#
# 2. Explain two important functions in your program.
#
# calculate_gpa(courses) converts each grade into points and calculates a GPA weighed with the amount of credits. It skips grades that don't count towards the GPA. load_semesters(path) reads saved courses and validates them. It lets students keep a list of their courses between runs and catches invalid data before it is used.
#
# 3. What was one problem you encountered while building the project?
#
# There was no way to remove courses if you made a mistake so I worked with Copilot to add that feature.
#
# 4. What did Copilot help you with the most?
#
# Copilot helped the most with creating the calculator code that served as the foundation for the program.







"""A simple command-line GPA calculator."""

import json
import math
import os
from decimal import Decimal
from pathlib import Path
import sys


DATA_FILE = Path("gpa_data.json")
ANSI_STYLES = {
    "bold": "1",
    "cyan": "36",
    "bold_cyan": "1;36",
    "green": "32",
    "yellow": "33",
    "dim": "2",
}

GRADE_POINTS = {
    "A+": 4.0,
    "A": 4.0,
    "A-": 3.7,
    "B+": 3.3,
    "B": 3.0,
    "B-": 2.7,
    "C+": 2.3,
    "C": 2.0,
    "D+": 1.3,
    "D": 1.0,
    "D-": 0.7,
    "F": 0.0,
    "FW": 0.0,
}

NON_GPA_GRADES = {"P", "NP", "SP", "I", "IP", "RD", "W", "MW", "EW", "CR", "NC"}
ALL_GRADES = set(GRADE_POINTS) | NON_GPA_GRADES


class EndRequested(Exception):
    """Raised when the user types END at an input prompt."""


def get_user_input(prompt):
    value = input(prompt)
    if value.strip().casefold() == "end":
        raise EndRequested
    return value


def styled(text, style):
    if not sys.stdout.isatty() or os.getenv("NO_COLOR"):
        return text
    return f"\033[{ANSI_STYLES[style]}m{text}\033[0m"


def print_heading(title):
    print(f"\n{styled(title, 'bold_cyan')}")
    print(styled("-" * len(title), "dim"))


def load_semesters(path=DATA_FILE):
    """Load saved semesters, validating the data before using it."""
    try:
        with Path(path).open(encoding="utf-8") as data_file:
            data = json.load(data_file)
    except FileNotFoundError:
        return {}

    if not isinstance(data, dict):
        raise ValueError("Saved GPA data must contain a semester dictionary.")

    semesters = {}
    for semester, courses in data.items():
        if not isinstance(semester, str) or not semester.strip():
            raise ValueError("Saved GPA data contains an invalid semester name.")
        if not isinstance(courses, list):
            raise ValueError(f"Saved courses for {semester} must be a list.")

        semesters[semester] = []
        for course in courses:
            if not isinstance(course, list) or len(course) not in {2, 3}:
                raise ValueError(
                    f"Saved course in {semester} has an invalid format."
                )
            grade, credits = course[:2]
            course_name = course[2] if len(course) == 3 else ""
            if (
                not isinstance(grade, str)
                or isinstance(credits, bool)
                or not isinstance(credits, (int, float))
                or not isinstance(course_name, str)
            ):
                raise ValueError(f"Saved course in {semester} has invalid values.")
            try:
                validated_course = validate_course(grade, credits)
                if len(course) == 3:
                    validated_course += (course_name.strip(),)
                semesters[semester].append(validated_course)
            except ValueError as error:
                raise ValueError(
                    f"Invalid saved course in {semester}: {error}"
                ) from error

    return semesters


def save_semesters(semesters, path=DATA_FILE):
    """Save semester data as readable JSON."""
    with Path(path).open("w", encoding="utf-8") as data_file:
        json.dump(semesters, data_file, indent=2)
        data_file.write("\n")


def validate_course(grade, credits):
    """Return a normalized grade and valid credit-hour value."""
    if not isinstance(grade, str):
        raise ValueError("Grade must be text.")
    if isinstance(credits, bool) or not isinstance(credits, (int, float)):
        raise ValueError("Credit hours must be a number.")

    grade = grade.strip().upper()
    if grade not in ALL_GRADES:
        raise ValueError(f"Unknown grade: {grade}")
    try:
        finite_credits = math.isfinite(credits)
    except OverflowError as error:
        raise ValueError(
            "Credit hours are outside the supported numeric range."
        ) from error
    if not finite_credits or credits <= 0:
        raise ValueError("Credit hours must be finite and greater than zero.")
    return grade, credits


def format_credits(credits):
    unit = "credit" if credits == 1 else "credits"
    return f"{credits:g} {unit}"


def calculate_gpa(courses):
    """Return the credit-weighted GPA for (grade, credit_hours[, name]) courses."""
    if not courses:
        raise ValueError("Add at least one course to calculate a GPA.")

    graded_courses = []
    for course in courses:
        grade, credits, _ = course_details(course)
        grade, credits = validate_course(grade, credits)
        if grade in NON_GPA_GRADES:
            continue
        graded_courses.append((grade, credits))

    if not graded_courses:
        raise ValueError("No GPA-bearing grades were entered.")

    largest_credit_value = max(credits for _, credits in graded_courses)
    weighted_courses = [
        (grade, credits / largest_credit_value)
        for grade, credits in graded_courses
    ]
    total_weight = sum(weight for _, weight in weighted_courses)
    total_points = sum(
        GRADE_POINTS[grade] * weight for grade, weight in weighted_courses
    )
    return total_points / total_weight


def course_details(course):
    """Return a course's grade, credits, and optional name."""
    if len(course) == 2:
        grade, credits = course
        return grade, credits, ""
    grade, credits, course_name = course
    return grade, credits, course_name


def prompt_course():
    """Prompt for an optional name, a recognized grade, and valid credits."""
    course_name = get_user_input(
        f"{styled('Course name', 'bold')} "
        "(optional; press Enter to skip; type END to exit): "
    ).strip()

    while True:
        grade = get_user_input(
            f"{styled('Course grade', 'bold')} (for example, A-, B+, or P; "
            "press Enter or Q to cancel; type END to exit): "
        ).strip().upper()
        if not grade or grade == "Q":
            return None
        if grade in ALL_GRADES:
            break
        print(styled("That grade is not recognized. Choose one from the list above.", "yellow"))

    while True:
        try:
            credits = float(
                get_user_input(
                    f"{styled('Course credit hours', 'bold')} "
                    "(for example, 3; type END to exit): "
                )
            )
            validated_course = validate_course(grade, credits)
            if course_name:
                return validated_course + (course_name,)
            return validated_course
        except ValueError as error:
            print(styled(str(error), "yellow"))


def choose_number(prompt, maximum):
    """Prompt for a 1-based selection from a numbered list."""
    while True:
        try:
            selection = int(get_user_input(prompt))
        except ValueError:
            print("Enter a number from the list.")
            continue

        if 1 <= selection <= maximum:
            return selection - 1
        print(f"Enter a number from 1 to {maximum}.")


def add_course(semesters):
    if semesters:
        print_heading("Existing semesters (reuse a name to add to that term)")
        for name in semesters:
            print(f"- {name}")
    semester = get_user_input(
        f"{styled('Semester name', 'bold')} "
        "(for example, Fall 2026; type END to exit): "
    ).strip()
    if not semester:
        print(styled("Semester name cannot be empty. No course was added.", "yellow"))
        return False

    existing_name = next(
        (name for name in semesters if name.casefold() == semester.casefold()),
        semester,
    )
    course = prompt_course()
    if course is None:
        print("Course entry cancelled.\n")
        return False
    semesters.setdefault(existing_name, []).append(course)
    grade, credits, course_name = course_details(course)
    course_label = f"{course_name}: " if course_name else ""
    message = (
        f"Added {course_label}{grade} ({format_credits(credits)}) "
        f"to {existing_name}."
    )
    print(f"{styled(message, 'green')}\n")
    if grade in NON_GPA_GRADES:
        message = f"{grade} is recorded but does not count toward your GPA."
        print(f"{styled(message, 'yellow')}\n")
    return True


def edit_or_remove_course(semesters):
    if not semesters:
        print("No semesters yet. Choose 1 to add your first course.\n")
        return False

    semester_names = list(semesters)
    print("Semesters:")
    for index, name in enumerate(semester_names, start=1):
        print(f"{index}. {name}")
    semester_index = choose_number(
        f"Choose a semester number (1-{len(semester_names)}): ",
        len(semester_names),
    )
    semester_name = semester_names[semester_index]
    courses = semesters[semester_name]

    if not courses:
        print(f"{semester_name} has no courses to edit or remove.\n")
        return False

    print(f"\nCourses in {semester_name}:")
    for index, course in enumerate(courses, start=1):
        grade, credits, course_name = course_details(course)
        course_label = course_name or "Unnamed course"
        print(f"{index}. {course_label} — {grade} — {format_credits(credits)}")
    course_index = choose_number(
        f"Choose a course number (1-{len(courses)}): ",
        len(courses),
    )

    while True:
        action = get_user_input(
            "Enter E to edit, R to remove, or C to cancel (END exits): "
        ).strip().upper()
        if action in {"E", "R", "C"}:
            break
        print("Enter E, R, or C.")

    if action == "E":
        updated_course = prompt_course()
        if updated_course is None:
            print("Edit cancelled; the course was not changed.\n")
            return False
        courses[course_index] = updated_course
        print("Course updated.\n")
    elif action == "R":
        while True:
            confirmation = get_user_input(
                "Remove this course? [y/N] (END exits): "
            ).strip().upper()
            if confirmation in {"Y", "N", ""}:
                break
            print("Enter Y to remove or N to keep the course.")
        if confirmation != "Y":
            print("Course kept.\n")
            return False
        removed = courses.pop(course_index)
        grade, credits, course_name = course_details(removed)
        course_label = f"{course_name}: " if course_name else ""
        print(f"Removed {course_label}{grade} ({format_credits(credits)}).\n")
    else:
        print("No changes made.\n")
        return False
    return True


def save_changes(semesters):
    try:
        save_semesters(semesters)
        print(f"Saved courses to {DATA_FILE}.\n")
    except OSError as error:
        print(f"Could not save courses to {DATA_FILE}: {error}\n")


def show_gpa(courses):
    """Print a GPA and its GPA-bearing credit hours, if any."""
    graded_courses = [course for course in courses if course[0] in GRADE_POINTS]
    if not graded_courses:
        print(styled("GPA: not available (no GPA-bearing grades)", "yellow"))
        return

    gpa = calculate_gpa(graded_courses)
    credits = sum(
        (Decimal(str(course_details(course)[1])) for course in graded_courses),
        Decimal(0),
    )
    credit_total = format(credits.normalize(), ".6g")
    print(
        styled(
            f"GPA: {gpa:.2f} across {credit_total} GPA credit hours",
            "green",
        )
    )


def show_report(semesters):
    if not semesters:
        print(
            "No courses yet. Choose 1 to add a course, then return here for a report.\n"
        )
        return

    print_heading("Course summary")
    all_courses = []
    for semester, courses in semesters.items():
        print_heading(semester)
        if not courses:
            print("  No courses entered.")
        else:
            print(f"  {'#':<3} {'Course':<24} {'Grade':<6} {'Credits':>8}")
            print(f"  {'---':<3} {'------':<24} {'------':<6} {'--------':>8}")
            for index, course in enumerate(courses, start=1):
                grade, credits, course_name = course_details(course)
                print(
                    f"  {index:<3} {course_name or '—':<24} "
                    f"{grade:<6} {credits:>8g}"
                )
        print("  Term ", end="")
        show_gpa(courses)
        all_courses.extend(courses)

    print_heading("Cumulative GPA")
    print("  ", end="")
    show_gpa(all_courses)
    print()


def show_help():
    print_heading("Quick start and help")
    print("1. Choose [1] Add a course.")
    print("2. Enter a semester name, such as Fall 2026. Reuse it for that term's courses.")
    print("3. Optionally enter a course name, then enter its grade and credit hours.")
    print("   Press Enter at the course-name prompt to leave the name blank.")
    print("4. Repeat for more courses; choose [3] to see term and cumulative GPAs.")
    print("5. Choose [2] to edit a course or remove it (removal asks you to confirm).")
    print("6. Course data saves automatically and is loaded the next time you run the app.")
    print("Grades with no grade points, such as P and NP, are excluded from GPA.")
    print("At any prompt, type END to exit. At a grade prompt, Enter or Q cancels entry.")


def main():
    try:
        semesters = load_semesters()
    except (OSError, ValueError) as error:
        print(f"Could not load saved courses from {DATA_FILE}: {error}")
        return

    print(styled("\n" + "=" * 48, "cyan"))
    print(styled("  SANTA BARBARA CITY COLLEGE GPA CALCULATOR", "bold_cyan"))
    print(styled("=" * 48, "cyan"))
    print("Add courses one at a time, then review your term and cumulative GPA.")
    print("Use the same semester name to group courses; your data saves automatically.")
    print("Type H at the menu for help, or END at any prompt to exit.")
    print("\nGPA grades: A+, A, A-, B+, B, B-, C+, C, D+, D, D-, F, FW")
    print("GPA-excluded grades: P, NP, SP, I, IP, RD, W, MW, EW, CR, NC")

    if semesters:
        course_count = sum(len(courses) for courses in semesters.values())
        print(
            f"\nLoaded {course_count} course(s) across {len(semesters)} "
            f"semester(s) from {DATA_FILE}.\n"
        )
    else:
        print(f"\nNo saved courses found in {DATA_FILE}. Choose 1 to get started.\n")
        show_help()

    try:
        while True:
            print_heading("Main menu")
            print(f"{styled('[1]', 'cyan')} Add a course")
            print(f"{styled('[2]', 'cyan')} Edit or remove a course")
            print(f"{styled('[3]', 'cyan')} Review courses and calculate GPAs")
            print(f"{styled('[4]', 'cyan')} Quit")
            print(f"{styled('[H]', 'cyan')} Help")
            choice = get_user_input("\nChoose an option [1-4/H or END]: ").strip()
            print()

            if choice == "1":
                if add_course(semesters):
                    save_changes(semesters)
            elif choice == "2":
                if edit_or_remove_course(semesters):
                    save_changes(semesters)
            elif choice == "3":
                show_report(semesters)
            elif choice.upper() in {"H", "?"}:
                show_help()
            elif choice == "4":
                print("Goodbye!")
                break
            else:
                print(styled("Choose 1, 2, 3, 4, or H for help.\n", "yellow"))
    except EndRequested:
        print("\nGoodbye!")
    except EOFError:
        print("\nInput ended. Goodbye!")


if __name__ == "__main__":
    main()
