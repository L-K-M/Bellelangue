import importlib
import json
import sys
import types
import unittest


class FakeGLibError(Exception):
    pass


def load_desktop():
    def fake_timeout_add_seconds(interval, function, *user_data):
        if not isinstance(interval, int) or not callable(function):
            raise TypeError("GLib.timeout_add_seconds expects (interval, callable, *args)")
        return 42

    glib = types.SimpleNamespace(
        Error=FakeGLibError,
        PRIORITY_DEFAULT=0,
        Source=types.SimpleNamespace(remove=lambda sid: None),
        timeout_add_seconds=fake_timeout_add_seconds,
    )
    gio = types.SimpleNamespace(
        ApplicationFlags=types.SimpleNamespace(HANDLES_COMMAND_LINE=1),
        Application=type("Application", (), {}),
        Subprocess=types.SimpleNamespace(new=lambda *a, **k: None),
        SubprocessFlags=types.SimpleNamespace(
            STDIN_PIPE=1, STDOUT_PIPE=2, STDERR_SILENCE=4, NONE=0
        ),
    )
    gtk = types.SimpleNamespace(
        Label=type("Label", (), {}),
        Button=type("Button", (), {}),
        Box=type("Box", (), {}),
        Image=type("Image", (), {}),
        TextView=type("TextView", (), {}),
        Overlay=type("Overlay", (), {}),
        ScrolledWindow=type("ScrolledWindow", (), {}),
        DropDown=type("DropDown", (), {}),
        StringList=type("StringList", (), {}),
        ShortcutLabel=type("ShortcutLabel", (), {}),
        AccessibleProperty=types.SimpleNamespace(LABEL=0),
        Orientation=types.SimpleNamespace(VERTICAL=1),
        PolicyType=types.SimpleNamespace(NEVER=0),
        WrapMode=types.SimpleNamespace(WORD_CHAR=0),
        Align=types.SimpleNamespace(START=0, CENTER=1),
        Overflow=types.SimpleNamespace(HIDDEN=0),
    )
    adw = types.SimpleNamespace(
        ApplicationWindow=type("ApplicationWindow", (), {}),
        Application=type("Application", (), {}),
        ToolbarView=type("ToolbarView", (), {}),
        HeaderBar=type("HeaderBar", (), {}),
        Banner=type("Banner", (), {}),
        PreferencesPage=type("PreferencesPage", (), {}),
        PreferencesGroup=type("PreferencesGroup", (), {}),
        ActionRow=type("ActionRow", (), {}),
        Dialog=type("Dialog", (), {}),
        ComboRow=type("ComboRow", (), {}),
        EntryRow=type("EntryRow", (), {}),
        PasswordEntryRow=type("PasswordEntryRow", (), {}),
        SwitchRow=type("SwitchRow", (), {}),
        ExpanderRow=type("ExpanderRow", (), {}),
        Breakpoint=types.SimpleNamespace(new=lambda cond: types.SimpleNamespace(add_setter=lambda *a: None)),
        BreakpointCondition=types.SimpleNamespace(parse=lambda text: text),
    )
    pango = types.SimpleNamespace(WrapMode=types.SimpleNamespace(WORD_CHAR=0))
    picker_stub = types.SimpleNamespace(ModelPicker=object)
    modules = {
        "gi": types.SimpleNamespace(require_version=lambda *a: None),
        "gi.repository": types.SimpleNamespace(Adw=adw, Gio=gio, GLib=glib, Gtk=gtk, Pango=pango),
    }
    saved = {
        k: sys.modules.get(k)
        for k in (*modules, "bellelangue.model_picker", "bellelangue.preferences", "bellelangue.desktop")
    }
    try:
        sys.modules["bellelangue.model_picker"] = picker_stub
        sys.modules.pop("bellelangue.preferences", None)
        sys.modules.pop("bellelangue.desktop", None)
        sys.modules.update(modules)
        module = importlib.import_module("bellelangue.desktop")
        return module, glib
    finally:
        for name, original in saved.items():
            if original is None:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = original


class FakeWidget:
    def __init__(self):
        self.label = ""
        self.visible = True
        self.sensitive = True
        self.focused = False

    def set_label(self, value):
        if not isinstance(value, str):
            raise TypeError("label must be str")
        self.label = value

    def set_visible(self, value):
        self.visible = bool(value)

    def set_sensitive(self, value):
        self.sensitive = bool(value)

    def get_sensitive(self):
        return self.sensitive

    def set_icon_name(self, _value):
        pass

    def set_tooltip_text(self, _value):
        pass

    def get_selected(self):
        return 0

    def grab_focus(self):
        self.focused = True


class FakeProcess:
    def __init__(self):
        self.exited = False

    def force_exit(self):
        self.exited = True


class DesktopWorkerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.desktop, cls.glib = load_desktop()

    def make_window(self):
        win = object.__new__(self.desktop.Window)
        win.pending = None
        win.pending_timeout = 0
        win.speech = None
        win.speaker = None
        win.speech_error = FakeWidget()
        win.read_translation = FakeWidget()
        win.read_original = FakeWidget()
        win.go = FakeWidget()
        win.source = FakeWidget()
        win.target = FakeWidget()
        win.input = FakeWidget()
        win.gear = FakeWidget()
        win.result = FakeWidget()
        win.output = FakeWidget()
        win.actions = FakeWidget()
        win.copy = FakeWidget()
        win.note = FakeWidget()
        win.engine = FakeWidget()
        win.engine.set_label("Offline language packs")
        win.prefs = types.SimpleNamespace(provider="offline")
        win.detected = ""
        win.voice_available = True
        win.events = []
        win.stop_speech = lambda: win.events.append("stop_speech")
        win.display = lambda state: win.events.append(("display", state))
        return win

    def test_parse_worker_state_accepts_valid_translation_and_note(self):
        payload = json.dumps({"translation": "red wine", "detected": "fr", "note": "noun"})
        self.assertEqual(
            self.desktop.parse_worker_state(payload),
            {"translation": "red wine", "detected": "fr", "note": "noun"},
        )

    def test_parse_worker_state_rejects_malformed_and_non_dict_outputs(self):
        for raw in (
            None,
            "",
            "not json",
            "[]",
            '"hello"',
            "123",
            "null",
            "{}",
            '{"translation": ""}',
            '{"translation": 42}',
            '{"error": ["bad"]}',
            '{"translation": null, "error": null}',
        ):
            with self.subTest(raw=raw):
                self.assertEqual(
                    self.desktop.parse_worker_state(raw),
                    {"error": self.desktop.INVALID_RESPONSE_ERROR},
                )

    def test_parse_worker_state_ignores_unknown_detected_language_and_non_string_fields(self):
        payload = json.dumps(
            {
                "translation": "hello",
                "detected": "xx",
                "note": None,
                "error": 123,
            }
        )
        self.assertEqual(
            self.desktop.parse_worker_state(payload),
            {"translation": "hello", "detected": ""},
        )
        list_detected = json.dumps({"translation": "hello", "detected": ["fr"]})
        self.assertEqual(
            self.desktop.parse_worker_state(list_detected),
            {"translation": "hello", "detected": ""},
        )

    def test_timeout_kills_pending_worker_and_displays_timeout_error(self):
        win = self.make_window()
        proc = FakeProcess()
        win.pending = proc
        win.pending_timeout = 99
        win.go.set_label("Stop")
        win.input.set_sensitive(False)
        keep = win._timed_out(proc)
        self.assertFalse(keep)
        self.assertTrue(proc.exited)
        self.assertIsNone(win.pending)
        self.assertEqual(win.pending_timeout, 0)
        self.assertEqual(win.go.label, "Translate")
        self.assertTrue(win.input.sensitive)
        self.assertEqual(
            win.events[-1],
            ("display", {"error": self.desktop.TIMEOUT_ERROR}),
        )

    def test_stale_timeout_after_completion_or_retry_does_nothing(self):
        win = self.make_window()
        old_proc = FakeProcess()
        new_proc = FakeProcess()
        win.pending = new_proc
        win.pending_timeout = 77
        keep = win._timed_out(old_proc)
        self.assertFalse(keep)
        self.assertFalse(new_proc.exited)
        self.assertIs(win.pending, new_proc)
        self.assertEqual(win.pending_timeout, 0)
        self.assertEqual(win.events, [])

    def test_translate_registers_timeout_with_valid_glib_signature(self):
        scheduled = []
        win = self.make_window()
        win.buffer = types.SimpleNamespace(
            get_text=lambda *_: "Bonjour",
            get_bounds=lambda: (None, None),
            get_char_count=lambda: 7,
        )
        win.targets = {"en": "English"}
        win.sources = {"auto": "Detect language", "fr": "French"}
        proc = FakeProcess()
        proc.communicate_utf8_async = lambda *a, **k: None
        orig_new = self.desktop.Gio.Subprocess.new
        orig_timeout = self.desktop.GLib.timeout_add_seconds
        self.desktop.Gio.Subprocess.new = lambda *a, **k: proc

        def record_timeout(interval, fn, *args):
            if not isinstance(interval, int) or not callable(fn):
                raise TypeError("invalid GLib.timeout_add_seconds arguments")
            scheduled.append((interval, fn, args))
            return 42

        self.desktop.GLib.timeout_add_seconds = record_timeout
        try:
            win.translate()
        finally:
            self.desktop.Gio.Subprocess.new = orig_new
            self.desktop.GLib.timeout_add_seconds = orig_timeout
        self.assertEqual(
            scheduled,
            [(self.desktop.TRANSLATION_TIMEOUT_SECONDS, win._timed_out, (proc,))],
        )
        self.assertEqual(win.pending_timeout, 42)

    def test_stop_removes_pending_timeout(self):
        removed = []
        win = self.make_window()
        proc = FakeProcess()
        win.pending = proc
        win.pending_timeout = 55
        orig_remove = self.desktop.GLib.Source.remove
        self.desktop.GLib.Source.remove = removed.append
        try:
            win.stop()
        finally:
            self.desktop.GLib.Source.remove = orig_remove
        self.assertEqual(removed, [55])
        self.assertTrue(proc.exited)
        self.assertEqual(win.pending_timeout, 0)


if __name__ == "__main__":
    unittest.main()
