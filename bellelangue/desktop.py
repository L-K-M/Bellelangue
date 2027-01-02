"""Native translator for typed or pasted text, and setup for the Shell shortcuts."""

import json
import os
import sys

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gdk, Gio, GLib, Gtk, Pango

from . import config, offline
from .languages import LANGUAGES
from .preferences import Preferences, background, extension_status, group, selected


def dropdown(title):
    menu = Gtk.DropDown(tooltip_text=title, hexpand=True)
    menu.update_property([Gtk.AccessibleProperty.LABEL], [title])
    return menu


def label(**props):
    return Gtk.Label(xalign=0, wrap=True, wrap_mode=Pango.WrapMode.WORD_CHAR, **props)


def worker_command():
    if os.path.basename(sys.argv[0]) == "bellelangue" and os.access(sys.argv[0], os.X_OK):
        return [sys.argv[0], "--selection"]
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return [
        sys.executable,
        "-c",
        (
            "import sys; sys.path.insert(0, sys.argv[1]); "
            "from bellelangue.worker import main; sys.exit(main(False))"
        ),
        root,
    ]


class Window(Adw.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app, title="Bellelangue", default_width=558, default_height=552)
        self.pending = None
        self.speech = None
        self.detected = ""
        self.voice_available = os.access("/usr/bin/espeak-ng", os.X_OK)
        self.set_icon_name(config.APP_ID)
        self.connect("close-request", self.stop)
        keys = Gtk.EventControllerKey()
        keys.connect("key-pressed", self.key_pressed)
        self.add_controller(keys)
        toolbar = Adw.ToolbarView()
        bar = Adw.HeaderBar()
        self.gear = Gtk.Button(icon_name="emblem-system-symbolic", tooltip_text="Settings")
        self.gear.update_property([Gtk.AccessibleProperty.LABEL], ["Settings"])
        self.gear.connect("clicked", self.settings)
        bar.pack_end(self.gear)
        toolbar.add_top_bar(bar)
        self.setup = Adw.Banner(
            title="Download an offline pack or choose a provider.",
            button_label="Settings",
            use_markup=False,
        )
        self.setup.connect("button-clicked", self.settings)
        toolbar.add_top_bar(self.setup)
        page = Adw.PreferencesPage()
        toolbar.set_content(page)
        self.set_content(toolbar)

        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        menus = Gtk.Box(spacing=10)
        self.source, self.target = dropdown("Translate from"), dropdown("Translate into")
        self.swap = Gtk.Button(
            icon_name="object-flip-horizontal-symbolic",
            tooltip_text="Translate once to detect the source language.",
            valign=Gtk.Align.CENTER,
            sensitive=False,
        )
        self.swap.add_css_class("flat")
        self.swap.update_property(
            [Gtk.AccessibleProperty.LABEL], ["Swap languages"]
        )
        self.swap.connect("clicked", self.swap_languages)
        menus.append(self.source)
        menus.append(self.swap)
        menus.append(self.target)
        box.append(menus)
        self.input = Gtk.TextView(
            top_margin=12,
            bottom_margin=12,
            left_margin=14,
            right_margin=14,
            accepts_tab=False,
            wrap_mode=Gtk.WrapMode.WORD_CHAR,
        )
        self.input.update_property([Gtk.AccessibleProperty.LABEL], ["Original text"])
        self.buffer = self.input.get_buffer()
        self.hint = label(
            label="Type or paste text",
            css_classes=["dim-label"],
            valign=Gtk.Align.START,
            margin_top=12,
            margin_start=14,
            can_target=False,
        )
        field = Gtk.Overlay()
        field.set_child(
            Gtk.ScrolledWindow(
                child=self.input, min_content_height=110, hscrollbar_policy=Gtk.PolicyType.NEVER
            )
        )
        field.add_overlay(self.hint)
        field.add_css_class("card")
        field.set_overflow(Gtk.Overflow.HIDDEN)
        box.append(field)
        controls = Gtk.Box(spacing=8)
        self.engine = label(hexpand=True)
        controls.append(self.engine)
        self.copy_original = Gtk.Button(icon_name="edit-copy-symbolic", tooltip_text="Copy original")
        self.copy_original.update_property(
            [Gtk.AccessibleProperty.LABEL], ["Copy original"]
        )
        self.copy_original.connect("clicked", self.copy_input)
        controls.append(self.copy_original)
        self.read_original = Gtk.Button(
            icon_name="audio-volume-high-symbolic", tooltip_text="Listen to original"
        )
        self.read_original.update_property(
            [Gtk.AccessibleProperty.LABEL], ["Listen to original"]
        )
        self.read_original.connect("clicked", self.listen)
        controls.append(self.read_original)
        self.go = Gtk.Button(
            label="Translate",
            css_classes=["suggested-action"],
            tooltip_text="Translate (Ctrl+Enter)",
            valign=Gtk.Align.CENTER,
        )
        self.go.connect("clicked", self.translate)
        controls.append(self.go)
        box.append(controls)
        self.result = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        self.output = label(selectable=True, css_classes=["title-3"])
        self.note = label(selectable=True, css_classes=["dim-label"])
        self.error_box = Gtk.Box(spacing=10)
        self.error_icon = Gtk.Image(
            icon_name="dialog-warning-symbolic", valign=Gtk.Align.START
        )
        self.error_icon.add_css_class("error")
        self.error_label = label(hexpand=True)
        self.error_label.add_css_class("error")
        self.error_settings = Gtk.Button(label="Open Settings", valign=Gtk.Align.CENTER)
        self.error_settings.connect("clicked", self.settings)
        for widget in (self.error_icon, self.error_label, self.error_settings):
            self.error_box.append(widget)
        self.error_box.set_visible(False)
        self.copy = Gtk.Button(label="Copy translation", halign=Gtk.Align.START)
        self.copy.connect("clicked", self.copy_text)
        self.read_translation = Gtk.Button(
            label="Listen", tooltip_text="Listen to translation", visible=self.voice_available
        )
        self.read_translation.update_property(
            [Gtk.AccessibleProperty.LABEL], ["Listen to translation"]
        )
        self.read_translation.connect("clicked", self.listen)
        self.actions = Gtk.Box(spacing=8)
        self.actions.append(self.copy)
        self.actions.append(self.read_translation)
        self.speech_error = label(visible=False)
        for widget in (
            self.output,
            self.error_box,
            self.note,
            self.actions,
            self.speech_error,
        ):
            self.result.append(widget)
        group(page, "Translate", box)
        self.result_group = group(page, "Translation", self.result)
        self.result_group.set_visible(False)

        self.enable = Gtk.Button(label="Enable", valign=Gtk.Align.CENTER, visible=False)
        self.enable.connect("clicked", lambda *_: self.check_shell(True))
        self.set_size_request(320, 340)
        narrow = Adw.Breakpoint.new(Adw.BreakpointCondition.parse("max-width: 460sp"))
        rows = []
        for title, keys, shortcut in (
            ("Translate selected text", "<Super><Alt>t", "Super + Alt + T"),
            ("Translate a screen area", "<Super><Alt><Shift>t", "Super + Alt + Shift + T"),
        ):
            row = Adw.ActionRow(title=title)
            keycaps = Gtk.ShortcutLabel(accelerator=keys, valign=Gtk.Align.CENTER)
            row.add_suffix(keycaps)
            narrow.add_setter(keycaps, "visible", False)
            narrow.add_setter(row, "subtitle", shortcut)
            rows.append(row)
        self.add_breakpoint(narrow)
        self.shortcuts = group(page, "GNOME shortcuts", *rows)
        self.shortcuts.set_header_suffix(self.enable)
        self.check_shell()
        for menu in (self.source, self.target):
            menu.connect("notify::selected", self.changed)
        self.buffer.connect("changed", self.changed)
        try:
            self.configure(config.load())
        except ValueError as exc:
            self.configure(config.Settings())
            self.setup.set_title(str(exc))
            self.setup.set_revealed(True)
        self.input.grab_focus()

    def check_shell(self, enable=False):
        self.enable.set_sensitive(False)

        def done(message, problem):
            self.enable.set_sensitive(True)
            self.enable.set_visible(bool(problem or message))
            self.shortcuts.set_description(problem or message or "")

        background(lambda: extension_status(enable), done)

    def settings(self, *_):
        if self.pending or self.get_visible_dialog():
            return
        self.stop_speech()
        dialog = Preferences(self)
        dialog.connect("closed", lambda *_: self.update_setup())
        dialog.present(self)

    def update_setup(self):
        self.setup.set_revealed(
            self.prefs.provider == "offline"
            and not any(offline.installed(pair) for pair in offline.PAIRS)
        )

    def configure(self, prefs):
        self.prefs = prefs
        self.targets = offline.OFFLINE if prefs.provider == "offline" else LANGUAGES
        self.sources = {"auto": "Detect language", **self.targets}
        for menu, mapping, value in (
            (self.source, self.sources, prefs.source),
            (self.target, self.targets, prefs.target),
        ):
            menu.set_model(Gtk.StringList.new(list(mapping.values())))
            menu.set_enable_search(len(mapping) > 12)
            menu.set_selected(list(mapping).index(value))
        self.engine.set_label(config.PROVIDERS[prefs.provider][0])
        self.setup.set_title("Download an offline pack or choose a provider.")
        self.update_setup()
        self.changed()

    def changed(self, *_):
        self.stop_speech()
        self.detected = ""
        self.engine.set_label(config.PROVIDERS[self.prefs.provider][0])
        self.result.set_visible(False)
        self.result_group.set_visible(False)
        empty = self.buffer.get_char_count() == 0
        self.hint.set_visible(empty)
        self.go.set_sensitive(not empty)
        self.copy_original.set_sensitive(not empty)
        self.copy_original.set_icon_name("edit-copy-symbolic")
        self.copy_original.set_tooltip_text("Copy original")
        self.copy_original.update_property(
            [Gtk.AccessibleProperty.LABEL], ["Copy original"]
        )
        self.read_original.set_visible(
            self.voice_available and not empty and self.source.get_selected() != 0
        )
        self.output.set_label("")
        self.copy.set_label("Copy translation")
        self.copy.update_property(
            [Gtk.AccessibleProperty.LABEL], ["Copy translation"]
        )
        self.error_box.set_visible(False)
        self.error_label.set_label("")
        self.note.set_label("")
        self.note.set_visible(False)
        self.update_swap()

    def copy_text(self, *_):
        self.get_clipboard().set(self.output.get_label())
        self.copy.set_label("Copied")
        self.copy.update_property(
            [Gtk.AccessibleProperty.LABEL], ["Translation copied"]
        )

    def copy_input(self, *_):
        self.get_clipboard().set(self.buffer.get_text(*self.buffer.get_bounds(), False))
        self.copy_original.set_icon_name("object-select-symbolic")
        self.copy_original.set_tooltip_text("Original copied")
        self.copy_original.update_property(
            [Gtk.AccessibleProperty.LABEL], ["Original copied"]
        )

    def swap_codes(self):
        source_index = self.source.get_selected()
        target_index = self.target.get_selected()
        if not (
            0 <= source_index < len(self.sources)
            and 0 <= target_index < len(self.targets)
        ):
            return None
        source = list(self.sources)[source_index]
        target = list(self.targets)[target_index]
        if source == "auto":
            source = self.detected
        if not source or source not in self.targets or source == target:
            return None
        return target, source

    def update_swap(self):
        codes = self.swap_codes()
        self.swap.set_sensitive(bool(codes))
        if codes:
            hint = "Swap languages"
        elif self.source.get_selected() == 0 and not self.detected:
            hint = "Translate once to detect the source language."
        else:
            hint = "Choose two different languages to swap."
        self.swap.set_tooltip_text(hint)

    def swap_languages(self, *_):
        codes = self.swap_codes()
        if not codes:
            return
        source, target = codes
        self.source.set_selected(list(self.sources).index(source))
        self.target.set_selected(list(self.targets).index(target))

    def key_pressed(self, _controller, keyval, _keycode, _state):
        if keyval != Gdk.KEY_Escape:
            return False
        if self.pending:
            self.stop()
            return True
        if self.get_visible_dialog():
            return False
        self.close()
        return True

    def stop_speech(self):
        if self.speech:
            self.speech.force_exit()
            self.speech = None
        self.speaker = None
        self.speech_error.set_visible(False)
        self.read_translation.set_label("Listen")
        self.read_translation.update_property(
            [Gtk.AccessibleProperty.LABEL], ["Listen to translation"]
        )
        self.read_original.set_icon_name("audio-volume-high-symbolic")
        self.read_original.set_tooltip_text("Listen to original")
        self.read_original.update_property(
            [Gtk.AccessibleProperty.LABEL], ["Listen to original"]
        )

    def listen(self, button):
        stopping = button == self.speaker
        self.stop_speech()
        if stopping:
            return
        if button == self.read_original:
            text = self.buffer.get_text(*self.buffer.get_bounds(), False)
            code = self.detected or selected(self.source, self.sources)
            button.set_icon_name("media-playback-stop-symbolic")
            button.set_tooltip_text("Stop listening")
            button.update_property(
                [Gtk.AccessibleProperty.LABEL], ["Stop listening"]
            )
        else:
            text = self.output.get_label()
            code = selected(self.target, self.targets)
            button.set_label("Stop")
            button.update_property(
                [Gtk.AccessibleProperty.LABEL], ["Stop listening"]
            )
        voice = {"zh": "cmn", "nb": "no"}.get(code, code)

        def unavailable():
            self.stop_speech()
            self.speech_error.set_label("Couldn’t play this voice. Check eSpeak NG and your audio output.")
            self.speech_error.set_visible(True)

        def completed(process, result):
            if self.speech != process:
                return
            self.speech = None
            try:
                process.communicate_utf8_finish(result)
                if process.get_successful():
                    self.stop_speech()
                    return
            except GLib.Error:
                pass
            unavailable()

        try:
            self.speaker = button
            self.speech = Gio.Subprocess.new(
                ["/usr/bin/espeak-ng", "-v", voice, "--stdin"],
                Gio.SubprocessFlags.STDIN_PIPE | Gio.SubprocessFlags.STDERR_SILENCE,
            )
            self.speech.communicate_utf8_async(text, None, completed)
        except GLib.Error:
            unavailable()

    def stop(self, *_):
        self.stop_speech()
        if self.pending:
            self.pending.force_exit()
            self.pending = None
        self.go.set_label("Translate")
        for widget in (self.source, self.target, self.input, self.gear, self.read_original):
            widget.set_sensitive(True)
        self.update_swap()

    def translate(self, *_):
        if self.pending:
            self.stop()
            return
        if not self.go.get_sensitive():
            return
        self.stop_speech()
        request = {
            "text": self.buffer.get_text(*self.buffer.get_bounds(), False),
            "target": selected(self.target, self.targets),
            "source": selected(self.source, self.sources),
        }
        self.result.set_visible(False)
        self.result_group.set_visible(False)
        self.go.set_label("Stop")
        for widget in (
            self.source,
            self.target,
            self.swap,
            self.input,
            self.gear,
            self.read_original,
        ):
            widget.set_sensitive(False)
        try:
            self.pending = Gio.Subprocess.new(
                worker_command(),
                Gio.SubprocessFlags.STDIN_PIPE | Gio.SubprocessFlags.STDOUT_PIPE,
            )
            self.pending.communicate_utf8_async(json.dumps(request), None, self.completed)
        except GLib.Error:
            self.stop()
            self.display({"error": "Couldn’t launch the translator. Check your installation."})

    def completed(self, process, result):
        if process != self.pending:
            return
        self.pending = None
        self.stop()
        try:
            _, output, _ = process.communicate_utf8_finish(result)
            state = json.loads(output)
        except (GLib.Error, ValueError, TypeError):
            state = {"error": "Couldn’t translate this text. Check Settings."}
        self.display(state)

    def display(self, state):
        self.result_group.set_visible(True)
        self.result.set_visible(True)
        translation = state.get("translation", "")
        error = state.get("error", "")
        note = state.get("note", "")
        self.output.set_visible(bool(translation))
        self.actions.set_visible(bool(translation))
        self.copy.set_label("Copy translation")
        self.copy.update_property(
            [Gtk.AccessibleProperty.LABEL], ["Copy translation"]
        )
        self.output.set_label(translation)
        self.error_label.set_label(error)
        self.error_box.set_visible(bool(error))
        self.note.set_label(note if not error else "")
        self.note.set_visible(bool(note) and not error)
        source = self.detected = state.get("detected", "")
        self.read_original.set_visible(
            self.voice_available and (bool(source) or self.source.get_selected() != 0)
        )
        if source and self.source.get_selected() == 0:
            self.engine.set_label(f"{LANGUAGES[source]} · {config.PROVIDERS[self.prefs.provider][0]}")
        self.update_swap()
        self.input.grab_focus()


def main():
    app = Adw.Application(application_id=config.APP_ID, flags=Gio.ApplicationFlags.HANDLES_COMMAND_LINE)

    def activate(application, command):
        window = application.get_active_window() or Window(application)
        window.present()
        if "--settings" in command.get_arguments():
            window.settings()
        return 0

    app.connect("command-line", activate)
    for name, accelerator in (
        ("translate", "<Control>Return"),
        ("settings", "<Control>comma"),
        ("close", "<Control>w"),
    ):
        action = Gio.SimpleAction.new(name, None)

        def invoke(*_, method=name):
            window = app.get_active_window()
            if window and not window.get_visible_dialog():
                getattr(window, method)()

        action.connect("activate", invoke)
        app.add_action(action)
        app.set_accels_for_action("app." + name, [accelerator])
    return app.run(sys.argv)


if __name__ == "__main__":
    raise SystemExit(main())
