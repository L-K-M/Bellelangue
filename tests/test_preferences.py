"""The settings window. These tests need GTK 4, libadwaita and a display."""

import unittest
from types import SimpleNamespace
from unittest.mock import patch

from bellelangue.config import PROVIDERS, Settings

try:
    from bellelangue import preferences
    from gi.repository import Adw, Gdk

    display = Gdk.Display.get_default()
except (ImportError, ValueError):
    display = None


@unittest.skipUnless(display, "needs GTK 4, libadwaita and a display")
class PreferencesTests(unittest.TestCase):
    def setUp(self):
        Adw.init()
        prefs = Settings(
            provider="ollama", url=PROVIDERS["ollama"][1], model="test", source="ja", target="nl"
        )
        with patch.object(preferences, "background"):
            self.window = preferences.Preferences(SimpleNamespace(prefs=prefs))

    def choose(self, menu, mapping, code):
        menu.set_selected(list(mapping).index(code))

    def languages(self):
        window = self.window
        return (
            preferences.selected(window.source, window.sources),
            preferences.selected(window.target, window.targets),
        )

    def test_looking_at_the_packs_keeps_the_languages(self):
        window = self.window
        self.choose(window.provider, PROVIDERS, "offline")
        self.assertEqual(self.languages(), ("auto", "en"))
        self.choose(window.provider, PROVIDERS, "ollama")
        self.assertEqual(self.languages(), ("ja", "nl"))

    def test_a_language_chosen_offline_is_kept(self):
        window = self.window
        self.choose(window.provider, PROVIDERS, "offline")
        self.choose(window.target, window.targets, "fr")
        self.choose(window.provider, PROVIDERS, "ollama")
        self.assertEqual(self.languages(), ("ja", "fr"))
        self.choose(window.provider, PROVIDERS, "offline")
        self.assertEqual(self.languages(), ("auto", "fr"))
