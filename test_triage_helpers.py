import unittest

from triage_helpers import emergency_notice, find_nearby_clinics, split_message


class TriageHelpersTests(unittest.TestCase):
    def test_extracts_text_and_uploaded_file_paths(self):
        message = {
            "text": "  I have chest pain  ",
            "files": [{"path": "/tmp/symptoms.wav"}],
        }

        self.assertEqual(
            split_message(message),
            ("I have chest pain", ["/tmp/symptoms.wav"]),
        )

    def test_empty_message_has_no_parts(self):
        self.assertEqual(split_message({"text": " ", "files": []}), ("", []))

    def test_missing_files_are_handled(self):
        self.assertEqual(
            split_message({"text": "I feel dizzy", "files": None}),
            ("I feel dizzy", []),
        )

    def test_city_lookup_is_case_insensitive(self):
        result = find_nearby_clinics("  PESHAWAR  ")

        self.assertIn("Lady Reading Hospital", result)

    def test_empty_location_has_safe_fallback(self):
        result = find_nearby_clinics(None)

        self.assertIn("nearest district hospital", result)

    def test_unknown_city_has_safe_fallback(self):
        result = find_nearby_clinics("Mardan")

        self.assertIn("nearest district hospital", result)

    def test_red_flags_get_an_emergency_notice(self):
        for text in (
            "I have chest pain since morning",
            "my father can't breathe",
            "He can’t breathe",
            "She is unconscious",
            "snake bite on his leg",
            "seene mein dard hai",
            "میرے سینے میں درد ہے",
            "وہ بے ہوش ہے",
            "No fever but chest pain",
        ):
            with self.subTest(text=text):
                self.assertIn("1122", emergency_notice(text))

    def test_minor_or_absent_symptoms_do_not(self):
        for text in ("I have a mild headache", "cough but no chest pain", "without any chest pain", "", None):
            with self.subTest(text=text):
                self.assertEqual(emergency_notice(text), "")


if __name__ == "__main__":
    unittest.main()
