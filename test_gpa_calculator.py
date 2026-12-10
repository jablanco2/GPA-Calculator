import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from gpa_calculator import (
    EndRequested,
    add_course,
    calculate_gpa,
    edit_or_remove_course,
    get_user_input,
    load_semesters,
    main,
    prompt_course,
    save_semesters,
    show_help,
    show_gpa,
    show_report,
    styled,
)


class CalculateGpaTests(unittest.TestCase):
    def test_calculates_credit_weighted_gpa(self):
        self.assertAlmostEqual(calculate_gpa([("A", 4), ("B", 2)]), 3.67, places=2)

    def test_large_finite_credit_values_do_not_overflow_the_gpa(self):
        self.assertAlmostEqual(
            calculate_gpa([("A", 1e308), ("B", 1e308)]),
            3.5,
        )

    def test_grade_input_is_case_insensitive(self):
        self.assertAlmostEqual(calculate_gpa([("a-", 3)]), 3.7)

    def test_sbcc_a_plus_and_fw_values(self):
        self.assertEqual(calculate_gpa([("A+", 1)]), 4.0)
        self.assertEqual(calculate_gpa([("FW", 1)]), 0.0)

    def test_non_gpa_grades_do_not_affect_gpa_or_credits(self):
        self.assertEqual(calculate_gpa([("A", 3), ("P", 4), ("NP", 2)]), 4.0)

    def test_rejects_empty_course_list(self):
        with self.assertRaises(ValueError):
            calculate_gpa([])

    def test_rejects_courses_without_gpa_bearing_grades(self):
        with self.assertRaises(ValueError):
            calculate_gpa([("P", 3), ("W", 2)])

    def test_rejects_unknown_grade(self):
        with self.assertRaises(ValueError):
            calculate_gpa([("X", 3)])

    def test_rejects_malformed_course_values(self):
        for course in ((None, 3), ("A", "3"), ("A", True)):
            with self.subTest(course=course):
                with self.assertRaises(ValueError):
                    calculate_gpa([course])

    def test_rejects_non_positive_credit_hours(self):
        with self.assertRaises(ValueError):
            calculate_gpa([("A", 0)])

    def test_rejects_non_finite_credit_hours(self):
        for credits in (float("nan"), float("inf"), float("-inf")):
            with self.subTest(credits=credits):
                with self.assertRaises(ValueError):
                    calculate_gpa([("A", credits)])

    def test_rejects_credit_hours_outside_supported_numeric_range(self):
        with self.assertRaisesRegex(ValueError, "supported numeric range"):
            calculate_gpa([("A", 10**400)])

    def test_add_course_to_a_semester(self):
        semesters = {}
        with patch("builtins.input", side_effect=["Fall 2026", "", "A", "3"]):
            add_course(semesters)
        self.assertEqual(semesters, {"Fall 2026": [("A", 3.0)]})

    def test_add_course_with_a_name(self):
        semesters = {}
        output = io.StringIO()
        with (
            patch("builtins.input", side_effect=["Fall 2026", "Biology 101", "A", "3"]),
            redirect_stdout(output),
        ):
            add_course(semesters)

        self.assertEqual(
            semesters,
            {"Fall 2026": [("A", 3.0, "Biology 101")]},
        )
        self.assertIn("Added Biology 101: A", output.getvalue())

    def test_course_prompt_repeats_after_invalid_grade_and_credit_hours(self):
        output = io.StringIO()
        answers = ["", "A++", "B+", "nan", "3"]
        with patch("builtins.input", side_effect=answers), redirect_stdout(output):
            course = prompt_course()
        self.assertEqual(course, ("B+", 3.0))
        self.assertIn("grade is not recognized", output.getvalue())
        self.assertIn("finite and greater than zero", output.getvalue())

    def test_course_prompt_can_be_cancelled(self):
        with patch("builtins.input", side_effect=["", ""]):
            self.assertIsNone(prompt_course())

    def test_end_command_is_case_insensitive(self):
        with patch("builtins.input", return_value=" End "):
            with self.assertRaises(EndRequested):
                get_user_input("Prompt: ")

    def test_help_explains_the_basic_workflow(self):
        output = io.StringIO()
        with redirect_stdout(output):
            show_help()
        self.assertIn("Reuse it for that term's courses", output.getvalue())
        self.assertIn("saves automatically", output.getvalue())

    def test_terminal_styling_stays_plain_when_output_is_redirected(self):
        with redirect_stdout(io.StringIO()):
            self.assertEqual(styled("GPA", "cyan"), "GPA")

    def test_edit_course(self):
        semesters = {"Fall 2026": [("A", 3)]}
        with patch(
            "builtins.input",
            side_effect=["1", "1", "E", "Biology 101", "B+", "4"],
        ):
            edit_or_remove_course(semesters)
        self.assertEqual(
            semesters["Fall 2026"],
            [("B+", 4.0, "Biology 101")],
        )

    def test_remove_course(self):
        semesters = {"Fall 2026": [("A", 3)]}
        with patch("builtins.input", side_effect=["1", "1", "R", "Y"]):
            edit_or_remove_course(semesters)
        self.assertEqual(semesters["Fall 2026"], [])

    def test_declined_removal_keeps_course(self):
        semesters = {"Fall 2026": [("A", 3)]}
        with patch("builtins.input", side_effect=["1", "1", "R", "N"]):
            changed = edit_or_remove_course(semesters)
        self.assertFalse(changed)
        self.assertEqual(semesters["Fall 2026"], [("A", 3)])

    def test_cancelled_edit_keeps_course(self):
        semesters = {"Fall 2026": [("A", 3)]}
        with patch("builtins.input", side_effect=["1", "1", "E", "", "Q"]):
            changed = edit_or_remove_course(semesters)
        self.assertFalse(changed)
        self.assertEqual(semesters["Fall 2026"], [("A", 3)])

    def test_report_handles_very_large_total_credits(self):
        output = io.StringIO()
        with redirect_stdout(output):
            show_gpa([("A", 1e308), ("B", 1e308)])
        self.assertIn("2e+308 GPA credit hours", output.getvalue())

    def test_report_shows_course_summary_and_weighted_cumulative_gpa(self):
        semesters = {
            "Fall 2026": [("A", 3)],
            "Spring 2027": [("C", 1), ("P", 2)],
        }
        output = io.StringIO()
        with redirect_stdout(output):
            show_report(semesters)

        report = output.getvalue()
        self.assertIn("Course summary", report)
        self.assertIn("Fall 2026\n---------", report)
        self.assertIn("Spring 2027\n-----------", report)
        self.assertIn("Cumulative GPA", report)
        self.assertIn("GPA: 3.50 across 4 GPA credit hours", report)

    def test_report_shows_course_names_and_unnamed_legacy_courses(self):
        output = io.StringIO()
        with redirect_stdout(output):
            show_report(
                {"Fall 2026": [("A", 3), ("B", 2, "English 101")]}
            )

        report = output.getvalue()
        self.assertIn("  2   English 101", report)
        self.assertIn("GPA: 3.60 across 5 GPA credit hours", report)

    def test_saves_and_loads_semesters(self):
        semesters = {
            "Fall 2026": [("A-", 3.0), ("P", 1.0), ("B+", 4.0, "History 101")]
        }
        with tempfile.TemporaryDirectory() as temporary_directory:
            path = Path(temporary_directory) / "gpa_data.json"
            save_semesters(semesters, path)
            self.assertEqual(load_semesters(path), semesters)

    def test_loads_legacy_courses_without_names(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            path = Path(temporary_directory) / "gpa_data.json"
            path.write_text(json.dumps({"Fall 2026": [["A", 3]]}))
            self.assertEqual(load_semesters(path), {"Fall 2026": [("A", 3)]})

    def test_missing_save_file_starts_with_no_semesters(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            path = Path(temporary_directory) / "missing.json"
            self.assertEqual(load_semesters(path), {})

    def test_rejects_invalid_saved_course_data(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            path = Path(temporary_directory) / "gpa_data.json"
            path.write_text(json.dumps({"Fall 2026": [["A", float("inf")]]}))
            with self.assertRaisesRegex(ValueError, "Invalid saved course"):
                load_semesters(path)

    def test_rejects_extreme_saved_credit_hours(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            path = Path(temporary_directory) / "gpa_data.json"
            path.write_text(json.dumps({"Fall 2026": [["A", 10**400]]}))
            with self.assertRaisesRegex(ValueError, "Invalid saved course"):
                load_semesters(path)

    def test_main_exits_cleanly_when_input_ends(self):
        output = io.StringIO()
        with (
            patch("gpa_calculator.load_semesters", return_value={}),
            patch("builtins.input", side_effect=EOFError),
            redirect_stdout(output),
        ):
            main()
        self.assertIn("Quick start and help", output.getvalue())
        self.assertIn("Input ended. Goodbye!", output.getvalue())

    def test_main_end_command_exits_from_course_entry(self):
        output = io.StringIO()
        with (
            patch("gpa_calculator.load_semesters", return_value={}),
            patch("gpa_calculator.save_changes") as save_changes,
            patch("builtins.input", side_effect=["1", "Fall 2026", "END"]),
            redirect_stdout(output),
        ):
            main()

        self.assertIn("Goodbye!", output.getvalue())
        save_changes.assert_not_called()


if __name__ == "__main__":
    unittest.main()
