"""Run under a graphical session with GTK 4 and libadwaita."""

import unittest
from unittest.mock import patch

try:
    import gi

    gi.require_version("Gtk", "4.0")
    gi.require_version("Adw", "1")
except (ImportError, ValueError) as exc:
    raise unittest.SkipTest(str(exc)) from exc


from bellelangue import desktop
from gi.repository import Gdk


class DesktopTests(unittest.TestCase):
    def test_retry_replaces_detected_language(self):
        desktop.Adw.init()
        if Gdk.Display.get_default() is None:
            self.skipTest("No display")
        with (
            patch.object(desktop.Window, "check_shell"),
            patch.object(desktop.config, "load", return_value=desktop.config.Settings()),
            patch.object(desktop.offline, "installed", return_value=True),
        ):
            window = desktop.Window(None)
        self.addCleanup(window.destroy)
        window.buffer.set_text("bonjour")
        window.voice_available = True
        provider = window.engine.get_label()
        for retry in ({"error": "Unavailable"}, {"translation": "hello", "detected": ""}):
            window.display({"translation": "hello", "detected": "fr"})
            self.assertEqual(window.engine.get_label(), f"French · {provider}")
            self.assertTrue(window.read_original.get_visible())
            window.display(retry)
            self.assertEqual(window.engine.get_label(), provider)
            self.assertFalse(window.read_original.get_visible())
        window.source.set_selected(list(window.sources).index("fr"))
        window.display({"translation": "hello", "detected": "fr"})
        self.assertEqual(window.engine.get_label(), provider)
        self.assertTrue(window.read_original.get_visible())
