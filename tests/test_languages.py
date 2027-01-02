import unittest

from bellelangue.languages import swap_direction


class SwapDirectionTests(unittest.TestCase):
    def test_explicit_source_and_target_are_exchanged(self):
        self.assertEqual(swap_direction("fr", "en"), ("en", "fr"))

    def test_detected_source_replaces_auto(self):
        self.assertEqual(swap_direction("auto", "en", "fr"), ("en", "fr"))

    def test_auto_without_a_detection_cannot_swap(self):
        self.assertIsNone(swap_direction("auto", "en"))

    def test_same_or_unknown_languages_cannot_swap(self):
        for source, target, detected in (
            ("fr", "fr", ""),
            ("auto", "fr", "fr"),
            ("auto", "en", "unknown"),
            ("unknown", "en", ""),
            ("fr", "unknown", ""),
        ):
            with self.subTest(source=source, target=target, detected=detected):
                self.assertIsNone(swap_direction(source, target, detected))


if __name__ == "__main__":
    unittest.main()
