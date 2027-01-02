"""The window opens as large as it was last closed, within the monitor."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

try:
    import gi

    gi.require_version("Gtk", "4.0")
    gi.require_version("Adw", "1")
    from gi.repository import Gdk, Gtk  # noqa: F401

    from bellelangue import config, desktop
except (ImportError, ValueError):  # the tests also run where GTK is not installed
    desktop = None


@unittest.skipUnless(desktop, "GTK is not installed")
class WindowSizeTests(unittest.TestCase):
    def area(self, width=1600, height=1000):
        return (width, height)

    def test_saved_size_is_kept(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(config, "PATH", Path(folder) / "settings.json"):
            self.assertIsNone(desktop.last_size(*self.area()))
            (Path(folder) / "window.json").write_text(json.dumps({"width": 700, "height": 480}))
            self.assertEqual(desktop.last_size(*self.area()), (700, 480))

    def test_a_larger_monitor_size_is_kept_inside_the_work_area(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(config, "PATH", Path(folder) / "settings.json"):
            (Path(folder) / "window.json").write_text(json.dumps({"width": 1900, "height": 1400}))
            self.assertEqual(desktop.last_size(*self.area(1366, 768)), (1346, 748))
            # and never below the smallest useful window
            self.assertEqual(desktop.last_size(*self.area(600, 400)), (580, 380))

    def test_damaged_file_falls_back_to_the_default(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(config, "PATH", Path(folder) / "settings.json"):
            for content in ("", "{", "[]", '{"width": "wide"}', '{"width": 700}', "null"):
                with self.subTest(content=content):
                    (Path(folder) / "window.json").write_text(content)
                    self.assertIsNone(desktop.last_size(*self.area()))
            (Path(folder) / "window.json").write_text(json.dumps({"width": -5, "height": 10}))
            self.assertEqual(desktop.last_size(*self.area()), (320, 340))

    def test_remembered_size_is_written_beside_the_settings(self):
        window = Gtk.Window(default_width=640, default_height=480)
        with tempfile.TemporaryDirectory() as folder, patch.object(config, "PATH", Path(folder) / "bellelangue/settings.json"):
            desktop.remember_size(window)  # never mapped: nothing to remember
            self.assertFalse((Path(folder) / "bellelangue/window.json").exists())


if __name__ == "__main__":
    unittest.main()
