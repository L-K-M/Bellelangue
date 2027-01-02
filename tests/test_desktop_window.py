import unittest
from unittest.mock import patch

try:
    import gi

    gi.require_version("Gtk", "4.0")
    gi.require_version("Adw", "1")
    from gi.repository import Adw, Gdk
    from bellelangue import config, desktop

    HAVE_GTK = True
except (ImportError, ValueError):
    HAVE_GTK = False


@unittest.skipUnless(HAVE_GTK, "requires GTK 4 and libadwaita")
class WindowConfigureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        display = Gdk.Display.get_default()
        if display is None:
            try:
                display = Gdk.Display.open(None)
            except Exception:  # noqa: BLE001 - no usable display is a skip, not a failure
                display = None
        if display is None:
            raise unittest.SkipTest("no graphical display")
        cls.display = display
        cls.app = Adw.Application(application_id="ch.lkmc.Bellelangue.Tests")
        cls.app.connect("activate", lambda *_: None)
        try:
            cls.app.register(None)
            cls.app.activate()
        except Exception:  # noqa: BLE001 - windows still construct without a session bus
            pass

    def window(self):
        for patcher in (
            patch.multiple("bellelangue.desktop", extension_status=lambda enable=False: ""),
            patch("bellelangue.config.load", return_value=config.Settings()),
            patch("bellelangue.offline.installed", return_value=False),
        ):
            patcher.start()
            self.addCleanup(patcher.stop)
        return desktop.Window(self.app)

    def remote_prefs(self):
        return config.Settings(
            provider="ollama", url=config.PROVIDERS["ollama"][1], model="llama3"
        )

    def test_saving_settings_keeps_the_translation(self):
        window = self.window()
        self.assertFalse(window.result.get_visible())
        self.assertTrue(window.hint.get_visible())
        self.assertFalse(window.go.get_sensitive())

        window.display({"translation": "red wine", "detected": "fr", "note": ""})
        self.assertEqual(window.output.get_label(), "red wine")
        self.assertTrue(window.result.get_visible())

        window.configure(self.remote_prefs())

        self.assertEqual(window.prefs.provider, "ollama")
        self.assertEqual(window.output.get_label(), "red wine")
        self.assertTrue(window.result.get_visible())
        self.assertEqual(window.engine.get_label(), "French · Ollama")

    def test_saving_without_a_translation_keeps_the_empty_state(self):
        window = self.window()
        window.configure(self.remote_prefs())

        self.assertFalse(window.result.get_visible())
        self.assertFalse(window.go.get_sensitive())
        self.assertTrue(window.hint.get_visible())

    def test_editing_after_a_save_still_clears_the_result(self):
        window = self.window()
        window.display({"translation": "red wine", "detected": "fr", "note": ""})
        window.configure(self.remote_prefs())

        window.buffer.set_text("hola")

        self.assertFalse(window.result.get_visible())
        self.assertEqual(window.output.get_label(), "")
