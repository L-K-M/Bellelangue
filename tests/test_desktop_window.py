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

    def test_saving_keeps_the_languages_the_result_was_made_with(self):
        window = self.window()
        window.target.set_selected(list(window.targets).index("de"))
        window.display({
            "translation": "Zug",
            "detected": "en",
            "source": "auto",
            "target": "de",
            "note": "",
        })

        window.configure(config.Settings())  # saved default target is still English

        self.assertEqual(window.output.get_label(), "Zug")
        self.assertTrue(window.result.get_visible())
        self.assertEqual(desktop.selected(window.target, window.targets), "de")
        self.assertEqual(desktop.selected(window.source, window.sources), "auto")
        self.assertEqual(window.engine.get_label(), "English · Offline language packs")
        spoken = []

        class Speech:
            def communicate_utf8_async(self, text, cancellable, callback):
                pass

            def force_exit(self):
                pass

        with patch.object(desktop.Gio, "Subprocess", type(
            "Subprocess", (), {"new": staticmethod(lambda argv, flags: spoken.append(argv) or Speech())}
        )):
            window.listen(window.read_translation)
        self.assertEqual(spoken[0][spoken[0].index("-v") + 1], "de")

    def test_saving_clears_the_result_when_the_new_provider_lacks_its_languages(self):
        window = self.window()
        window.configure(self.remote_prefs())
        window.target.set_selected(list(window.targets).index("ja"))
        window.display({
            "translation": "Zug",
            "detected": "en",
            "source": "auto",
            "target": "ja",
            "note": "",
        })

        window.configure(config.Settings())  # offline packs have no Japanese target

        self.assertFalse(window.result.get_visible())
        self.assertEqual(window.output.get_label(), "")
        self.assertEqual(desktop.selected(window.target, window.targets), "en")
        self.assertEqual(desktop.selected(window.source, window.sources), "auto")
