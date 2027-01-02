import unittest

from bellelangue.result import status


class ResultStatusTests(unittest.TestCase):
    def test_current_response_replaces_previous_detection(self):
        german, label = status("offline", True, {"detected": "de"})
        self.assertEqual((german, label), ("de", "German · Offline language packs"))
        self.assertEqual(
            status("offline", True, {"error": "No pack"}),
            ("", "Offline language packs"),
        )
        self.assertEqual(
            status("offline", True, {"detected": "unknown"}),
            ("", "Offline language packs"),
        )
        self.assertEqual(
            status("offline", True, {"detected": ["de"]}),
            ("", "Offline language packs"),
        )

    def test_manual_source_is_not_replaced_by_model_metadata(self):
        self.assertEqual(status("deepl", False, {"detected": "de"}), ("", "DeepL API Pro"))


if __name__ == "__main__":
    unittest.main()
