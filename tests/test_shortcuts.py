"""The window shows the shortcuts that are in force, not the documented defaults."""

import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

try:
    import gi

    gi.require_version("Gtk", "4.0")
    gi.require_version("Adw", "1")
    from gi.repository import Gio, Gtk  # noqa: F401

    from bellelangue import desktop
except (ImportError, ValueError):  # the tests also run where GTK is not installed
    desktop = None

EXTENSION = Path(__file__).parent.parent / "extension"


@unittest.skipUnless(desktop, "GTK is not installed")
class ShortcutTests(unittest.TestCase):
    def test_accelerators_are_spelled_out(self):
        self.assertEqual(desktop.shortcut_label("<Super><Alt>t"), "Super + Alt + T")
        self.assertEqual(desktop.shortcut_label("<Super><Alt><Shift>t"), "Super + Alt + Shift + T")
        self.assertEqual(desktop.shortcut_label("<Control><Alt>a"), "Ctrl + Alt + A")
        self.assertEqual(desktop.shortcut_label(""), "Not set")

    def test_without_a_readable_schema_the_defaults_are_used(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(Path, "home", return_value=Path(folder)):
            self.assertIsNone(desktop.extension_settings(Gio.keyfile_settings_backend_new(folder + "/bellelangue.ini", "/", None)))

    @unittest.skipUnless(shutil.which("glib-compile-schemas"), "glib-compile-schemas is not installed")
    def test_bindings_come_from_the_schema_of_the_installed_extension(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(Path, "home", return_value=Path(folder)):
            # A system-wide installation is not expected on a development machine.
            system = patch.object(Path, "exists", lambda path: ".local/" in str(path))
            installed = Path(folder) / ".local/share/gnome-shell/extensions/bellelangue@lkmc.ch"
            (installed / "schemas").mkdir(parents=True)
            shutil.copy(EXTENSION / "schemas/org.gnome.shell.extensions.bellelangue.gschema.xml", installed / "schemas")
            subprocess.run(["glib-compile-schemas", "--strict", str(installed / "schemas")], check=True)
            # A key file instead of dconf: the test must not touch a real binding.
            backend = Gio.keyfile_settings_backend_new(folder + "/bellelangue.ini", "/", None)
            with system:
                settings = desktop.extension_settings(backend)
            self.assertIsNotNone(settings)
            self.assertEqual(settings.get_strv("bellelangue-selection"), ["<Super><Alt>t"])
            self.assertEqual(settings.get_strv("bellelangue-area"), ["<Super><Alt><Shift>t"])
            settings.set_strv("bellelangue-area", ["<Control><Alt>a"])
            self.assertEqual(desktop.shortcut_label(settings.get_strv("bellelangue-area")[0]), "Ctrl + Alt + A")

    def test_the_keys_the_readme_names_exist(self):
        schema = (EXTENSION / "schemas/org.gnome.shell.extensions.bellelangue.gschema.xml").read_text()
        for key in ("bellelangue-selection", "bellelangue-area"):
            self.assertIn(f'name="{key}"', schema)


if __name__ == "__main__":
    unittest.main()
