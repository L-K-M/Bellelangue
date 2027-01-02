import importlib
import sys
import types
import unittest
from unittest.mock import patch

from bellelangue import config


class FakeGLibError(Exception):
    pass


class FakeVariant:
    def __init__(self, value):
        self.value = value

    def unpack(self):
        return (self.value,)


class FakeBus:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    def call_sync(self, dest, path, iface, method, params, *args):
        self.calls.append(method)
        response = self.responses.pop(0)
        if isinstance(response, Exception):
            raise response
        return FakeVariant(response)


class FakeShellSettings:
    def __init__(self, state):
        self.state = state
        self.writes = []

    def get_strv(self, key):
        return list(self.state.get(key, []))

    def set_strv(self, key, value):
        self.state[key] = list(value)
        self.writes.append((key, list(value)))


def stub_gi(bus=None, schema_source=None, settings_factory=None):
    gio = types.SimpleNamespace(
        BusType=types.SimpleNamespace(SESSION=1),
        DBusCallFlags=types.SimpleNamespace(NONE=0),
        bus_get_sync=lambda _type: bus,
        SettingsSchemaSource=types.SimpleNamespace(get_default=lambda: schema_source),
        Settings=types.SimpleNamespace(
            new=settings_factory
            or (lambda schema: (_ for _ in ()).throw(AssertionError("Settings.new called")))
        ),
    )
    glib = types.SimpleNamespace(
        Variant=lambda _fmt, value: value,
        Error=FakeGLibError,
    )
    adw = types.SimpleNamespace(
        Dialog=type("Dialog", (), {}),
        ToolbarView=type("ToolbarView", (), {}),
        HeaderBar=type("HeaderBar", (), {}),
        Banner=type("Banner", (), {}),
        PreferencesPage=type("PreferencesPage", (), {}),
        PreferencesGroup=type("PreferencesGroup", (), {}),
        ComboRow=type("ComboRow", (), {}),
        EntryRow=type("EntryRow", (), {}),
        PasswordEntryRow=type("PasswordEntryRow", (), {}),
        SwitchRow=type("SwitchRow", (), {}),
        ExpanderRow=type("ExpanderRow", (), {}),
        ActionRow=type("ActionRow", (), {}),
    )
    gtk = types.SimpleNamespace(StringList=type("StringList", (), {}))
    modules = {
        "gi": types.SimpleNamespace(require_version=lambda *a: None),
        "gi.repository": types.SimpleNamespace(Adw=adw, Gio=gio, GLib=glib, Gtk=gtk),
    }
    return modules, gio, glib, adw, gtk


def load_preferences(bus=None, schema_source=None, settings_factory=None):
    modules, gio, glib, adw, gtk = stub_gi(
        bus=bus, schema_source=schema_source, settings_factory=settings_factory
    )
    picker_stub = types.SimpleNamespace(ModelPicker=object)
    saved = {k: sys.modules.get(k) for k in (*modules, "bellelangue.model_picker", "bellelangue.preferences")}
    try:
        sys.modules["bellelangue.model_picker"] = picker_stub
        sys.modules.pop("bellelangue.preferences", None)
        sys.modules.update(modules)
        module = importlib.import_module("bellelangue.preferences")
        return module, gio, glib
    finally:
        for name, original in saved.items():
            if original is None:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = original


class ExtensionStatusTests(unittest.TestCase):
    def test_missing_shell_schema_does_not_call_gio_settings(self):
        bus = FakeBus([{}])
        source = types.SimpleNamespace(lookup=lambda name, recursive: None)
        prefs, gio, glib = load_preferences(bus=bus, schema_source=source)
        message = prefs.extension_status(enable=True)
        self.assertEqual(message, "Sign out and back in so GNOME can load the Bellelangue extension.")
        self.assertEqual(bus.calls, ["GetExtensionInfo"])

    def test_missing_schema_source_does_not_call_gio_settings(self):
        bus = FakeBus([{}])
        prefs, gio, glib = load_preferences(bus=bus, schema_source=None)
        message = prefs.extension_status(enable=True)
        self.assertEqual(message, "Sign out and back in so GNOME can load the Bellelangue extension.")
        self.assertEqual(bus.calls, ["GetExtensionInfo"])

    def test_disabled_status_does_not_touch_shell_settings(self):
        bus = FakeBus([{}])
        source = types.SimpleNamespace(lookup=lambda name, recursive: object())
        prefs, gio, glib = load_preferences(bus=bus, schema_source=source)
        message = prefs.extension_status(enable=False)
        self.assertEqual(message, "Sign out and back in so GNOME can load the Bellelangue extension.")
        self.assertEqual(bus.calls, ["GetExtensionInfo"])

    def test_present_shell_schema_updates_enabled_and_disabled_lists(self):
        bus = FakeBus([{}])
        source = types.SimpleNamespace(lookup=lambda name, recursive: object())
        shell = FakeShellSettings(
            {"enabled-extensions": ["other@example"], "disabled-extensions": ["keep@example", config.UUID]}
        )
        requested = []

        def make_settings(schema):
            requested.append(schema)
            return shell

        prefs, gio, glib = load_preferences(
            bus=bus, schema_source=source, settings_factory=make_settings
        )
        message = prefs.extension_status(enable=True)
        self.assertEqual(message, "Sign out and back in so GNOME can load the Bellelangue extension.")
        self.assertEqual(requested, ["org.gnome.shell"])
        self.assertEqual(shell.state["enabled-extensions"], ["other@example", config.UUID])
        self.assertEqual(shell.state["disabled-extensions"], ["keep@example"])

    def test_enable_poll_handles_empty_info_during_reload(self):
        bus = FakeBus([{"state": 2}, {}, {"state": 1}])
        prefs, gio, glib = load_preferences(bus=bus)
        message = prefs.extension_status(enable=True)
        self.assertEqual(message, "")
        self.assertEqual(bus.calls, ["GetExtensionInfo", "EnableExtension", "GetExtensionInfo"])

    def test_enable_poll_handles_empty_info_when_never_enabled(self):
        bus = FakeBus([{"state": 2}, {}, {}, {}, {}, {}, {}])
        prefs, gio, glib = load_preferences(bus=bus)
        with patch.object(prefs, "sleep", lambda _delay: None):
            message = prefs.extension_status(enable=True)
        self.assertEqual(message, "Enable Bellelangue in GNOME Extensions to use shortcuts.")
        self.assertEqual(len(bus.calls), 7)

    def test_dbus_error_returns_gnome_session_message(self):
        bus = FakeBus([FakeGLibError("no shell")])
        prefs, gio, glib = load_preferences(bus=bus)
        message = prefs.extension_status(enable=False)
        self.assertEqual(message, "Open Bellelangue in a GNOME desktop session to enable the extension.")

    def test_active_extension_returns_empty_string(self):
        bus = FakeBus([{"state": 1}, {"state": 1}])
        prefs, gio, glib = load_preferences(bus=bus)
        self.assertEqual(prefs.extension_status(enable=False), "")
        self.assertEqual(prefs.extension_status(enable=True), "")


if __name__ == "__main__":
    unittest.main()
