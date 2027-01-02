"""Desktop layout tests; skipped when GTK/libadwaita are unavailable."""

import unittest
from unittest.mock import patch

try:
    from bellelangue import desktop
except (ImportError, ValueError) as exc:
    raise unittest.SkipTest(str(exc)) from exc


class DesktopTests(unittest.TestCase):
    def setUp(self):
        desktop.Adw.init()
        if not desktop.Gtk.init_check():
            self.skipTest("No display")
        desktop.apply_css()
        with (
            patch.object(desktop.Window, "check_shell"),
            patch.object(desktop.config, "load", return_value=desktop.config.Settings()),
        ):
            self.window = desktop.Window(None)
        self.addCleanup(self.window.destroy)

    def test_long_translation_has_a_bounded_scroll_area(self):
        parent = self.window.output.get_parent()
        while parent is not None and parent is not self.window.output_scroll:
            parent = parent.get_parent()
        self.assertIs(parent, self.window.output_scroll)
        self.assertEqual(self.window.output_scroll.get_max_content_height(), 240)
        self.assertEqual(
            self.window.output_scroll.get_policy(),
            (desktop.Gtk.PolicyType.NEVER, desktop.Gtk.PolicyType.AUTOMATIC),
        )
        self.window.display({"translation": "Hello. " * 1000})
        self.assertLessEqual(self.window.output_scroll.get_preferred_size()[1].height, 240)
        self.assertTrue(self.window.actions.get_visible())

    def test_errors_are_distinct_from_notes_and_recovery_keeps_text(self):
        self.window.buffer.set_text("original")
        self.window.display({"error": "Download French → English"})
        self.assertEqual(self.window.error.get_label(), "Download French → English")
        self.assertTrue(self.window.error.get_visible())
        self.assertFalse(self.window.note.get_visible())
        self.assertFalse(self.window.actions.get_visible())
        self.assertEqual(self.window.buffer.get_text(*self.window.buffer.get_bounds(), False), "original")
        self.window.display({"translation": "hello", "note": "noun · greeting", "detected": "fr"})
        self.assertFalse(self.window.error.get_visible())
        self.assertEqual(self.window.note.get_label(), "noun · greeting")
        self.assertTrue(self.window.actions.get_visible())

    def test_copy_confirmation_resets(self):
        self.window.display({"translation": "hello"})
        with patch.object(self.window, "get_clipboard") as clipboard:
            self.window.copy_text()
        clipboard.return_value.set.assert_called_once_with("hello")
        self.assertEqual(self.window.copy.get_label(), "Copied")
        self.assertTrue(self.window.copy_feedback)
        self.window.stop()
        self.assertEqual(self.window.copy.get_label(), "Copy translation")
        self.assertEqual(self.window.copy_feedback, 0)
