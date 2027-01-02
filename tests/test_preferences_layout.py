import unittest
from types import SimpleNamespace
from unittest.mock import patch

from bellelangue import config

try:
    import gi

    gi.require_version("Gtk", "4.0")
    gi.require_version("Adw", "1")
    from gi.repository import Adw, Gtk
except (ImportError, ValueError):
    Adw = Gtk = None


@unittest.skipIf(Gtk is None, "GTK 4 and libadwaita are unavailable")
class PreferencesLayoutTests(unittest.TestCase):
    def test_preferences_page_scrolls_vertically_only(self):
        Adw.init()
        with (
            patch("bellelangue.preferences.background"),
            patch("bellelangue.offline.installed", return_value=False),
            patch("bellelangue.offline.runtime_ready", return_value=True),
        ):
            from bellelangue.preferences import Preferences

            dialog = Preferences(SimpleNamespace(prefs=config.Settings()))
        scroll = dialog.toolbar.get_content()
        self.assertIsInstance(scroll, Gtk.ScrolledWindow)
        self.assertIs(scroll.get_child(), dialog.page)
        self.assertEqual(scroll.get_hscrollbar_policy(), Gtk.PolicyType.NEVER)
        self.assertEqual(scroll.get_vscrollbar_policy(), Gtk.PolicyType.AUTOMATIC)


if __name__ == "__main__":
    unittest.main()
