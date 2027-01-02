"""Native translator for typed or pasted text, and setup for the Shell shortcuts."""

import json
import os
import sys

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gio, GLib, Gtk, Pango

from . import config, model, offline
from .languages import LANGUAGES
from .preferences import Preferences, background, extension_status, group, selected


def dropdown(title):
    menu = Gtk.DropDown(tooltip_text=title, hexpand=True)
    menu.update_property([Gtk.AccessibleProperty.LABEL], [title])
    return menu


def label(**props):
    return Gtk.Label(xalign=0, wrap=True, wrap_mode=Pango.WrapMode.WORD_CHAR, **props)


def accessible(widget, name):
    widget.update_property([Gtk.AccessibleProperty.LABEL], [name])


class Window(Adw.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app, title="Bellelangue", default_width=558, default_height=552)
        self.pending = None
        self.speech = None
        self.voice_available = os.access("/usr/bin/espeak-ng", os.X_OK)
        self.set_icon_name(config.APP_ID)
        self.connect("close-request", self.stop)
        toolbar = Adw.ToolbarView()
        bar = Adw.HeaderBar()
        self.gear = Gtk.Button(icon_name="emblem-system-symbolic", tooltip_text="Settings")
        accessible(self.gear, "Settings")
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
        menus.append(self.source)
        self.swap = Gtk.Button(
            icon_name="object-flip-horizontal-symbolic",
            tooltip_text="Swap languages (Ctrl+Shift+S)",
            valign=Gtk.Align.CENTER,
        )
        accessible(self.swap, "Swap languages")
        self.swap.connect("clicked", self.swap_languages)
        menus.append(self.swap)
        menus.append(self.target)
        box.append(menus)
        self.input = Gtk.TextView(
            top_margin=12,
            bottom_margin=34,
            left_margin=14,
            right_margin=14,
            accepts_tab=False,
            wrap_mode=Gtk.WrapMode.WORD_CHAR,
        )
        self.input.update_property([Gtk.AccessibleProperty.LABEL], ["Original text"])
        self.input.update_property(
            [Gtk.AccessibleProperty.DESCRIPTION], [f"Type or paste up to {model.LIMIT:,} characters."]
        )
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
        self.counter = Gtk.Label(
            label=f"0 / {model.LIMIT:,}",
            xalign=1,
            hexpand=True,
            css_classes=["caption", "dim-label"],
        )
        self.limit_hint = Gtk.Label(
            xalign=0,
            css_classes=["caption", "error"],
            visible=False,
        )
        counter_row = Gtk.Box(spacing=12)
        counter_row.set_halign(Gtk.Align.FILL)
        counter_row.set_valign(Gtk.Align.END)
        counter_row.set_margin_start(14)
        counter_row.set_margin_end(12)
        counter_row.set_margin_bottom(10)
        counter_row.set_can_target(False)
        counter_row.append(self.limit_hint)
        counter_row.append(self.counter)
        field.add_overlay(counter_row)
        field.add_css_class("card")
        field.set_overflow(Gtk.Overflow.HIDDEN)
        box.append(field)
        controls = Gtk.Box(spacing=8)
        self.engine = label(hexpand=True)
        controls.append(self.engine)
        self.clear = Gtk.Button(icon_name="edit-clear-all-symbolic", tooltip_text="Clear original")
        accessible(self.clear, "Clear original")
        self.clear.connect("clicked", self.clear_input)
        controls.append(self.clear)
        self.copy_original = Gtk.Button(icon_name="edit-copy-symbolic", tooltip_text="Copy original")
        accessible(self.copy_original, "Copy original")
        self.copy_original.connect("clicked", self.copy_input)
        controls.append(self.copy_original)
        self.read_original = Gtk.Button(
            icon_name="audio-volume-high-symbolic", tooltip_text="Listen to original"
        )
        accessible(self.read_original, "Listen to original")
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
        self.note = label(selectable=True)
        self.copy = Gtk.Button(label="Copy translation", halign=Gtk.Align.START)
        self.copy.connect("clicked", self.copy_text)
        self.read_translation = Gtk.Button(
            label="Listen", tooltip_text="Listen to translation", visible=self.voice_available
        )
        accessible(self.read_translation, "Listen to translation")
        self.read_translation.connect("clicked", self.listen)
        self.actions = Gtk.Box(spacing=8)
        self.actions.append(self.copy)
        self.actions.append(self.read_translation)
        self.open_settings = Gtk.Button(label="Open Settings")
        self.open_settings.connect("clicked", self.settings)
        self.error_actions = Gtk.Box(spacing=8, visible=False)
        self.error_actions.append(self.open_settings)
        self.speech_error = label(visible=False, css_classes=["error"])
        for widget in (self.output, self.note, self.actions, self.error_actions):
            self.result.append(widget)
        box.append(self.result)
        box.append(self.speech_error)
        group(page, "", box)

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
            self.shortcuts.set_description(problem or (message if enable else "") or "")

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
        count = self.buffer.get_char_count()
        empty = count == 0
        too_long = count > model.LIMIT
        self.hint.set_visible(empty)
        self.counter.set_label(f"{count:,} / {model.LIMIT:,}")
        self.counter.remove_css_class("dim-label")
        self.counter.remove_css_class("error")
        self.counter.add_css_class("error" if too_long else "dim-label")
        remaining = max(0, count - model.LIMIT)
        self.limit_hint.set_label(f"Over limit by {remaining:,}")
        self.limit_hint.set_visible(too_long)
        self.go.set_sensitive(not empty and not too_long)
        self.go.set_tooltip_text(
            f"Over the {model.LIMIT:,}-character limit."
            if too_long
            else "Translate (Ctrl+Enter)"
        )
        self.clear.set_sensitive(not empty)
        self.copy_original.set_sensitive(not empty)
        self.copy_original.set_icon_name("edit-copy-symbolic")
        accessible(self.copy_original, "Copy original")
        self.read_original.set_visible(
            self.voice_available and not empty and self.source.get_selected() != 0
        )
        self.refresh_swap()
        self.output.set_label("")
        self.note.set_label("")
        self.error_actions.set_visible(False)

    def copy_text(self, *_):
        text = self.output.get_label()
        if not text:
            return
        self.get_clipboard().set(text)
        self.copy.set_label("Copied")
        accessible(self.copy, "Translation copied")

    def copy_input(self, *_):
        text = self.buffer.get_text(*self.buffer.get_bounds(), False)
        if not text:
            return
        self.get_clipboard().set(text)
        self.copy_original.set_icon_name("object-select-symbolic")
        accessible(self.copy_original, "Original copied")

    def clear_input(self, *_):
        self.buffer.set_text("")
        self.input.grab_focus()

    def refresh_swap(self):
        source_index = self.source.get_selected()
        target_index = self.target.get_selected()
        if (
            self.source.get_model() is None
            or self.target.get_model() is None
            or not 0 <= source_index < len(self.sources)
            or not 0 <= target_index < len(self.targets)
        ):
            self.swap.set_sensitive(False)
            return
        source = selected(self.source, self.sources)
        source = self.detected if source == "auto" else source
        target = selected(self.target, self.targets)
        possible = (
            bool(source)
            and source != target
            and source in self.targets
            and target in self.sources
        )
        self.swap.set_sensitive(possible)

    def swap_languages(self, *_):
        source = selected(self.source, self.sources)
        source = self.detected if source == "auto" else source
        target = selected(self.target, self.targets)
        if (
            not source
            or source == target
            or source not in self.targets
            or target not in self.sources
        ):
            return
        translated = self.output.get_label() if self.result.get_visible() else ""
        self.source.set_selected(list(self.sources).index(target))
        self.target.set_selected(list(self.targets).index(source))
        if translated:
            self.buffer.set_text(translated)
            self.translate()
        else:
            self.input.grab_focus()

    def stop_speech(self):
        if self.speech:
            self.speech.force_exit()
            self.speech = None
        self.speaker = None
        self.speech_error.set_visible(False)
        self.read_translation.set_label("Listen")
        accessible(self.read_translation, "Listen to translation")
        self.read_original.set_icon_name("audio-volume-high-symbolic")
        self.read_original.set_tooltip_text("Listen to original")
        accessible(self.read_original, "Listen to original")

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
            accessible(button, "Stop listening")
        else:
            text = self.output.get_label()
            code = selected(self.target, self.targets)
            button.set_label("Stop")
            accessible(button, "Stop listening")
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
        self.clear.set_sensitive(self.buffer.get_char_count() > 0)
        if getattr(self, "prefs", None):
            self.engine.set_label(config.PROVIDERS[self.prefs.provider][0])
            self.refresh_swap()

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
        self.engine.set_label("Translating…")
        self.go.set_label("Stop")
        for widget in (
            self.source,
            self.target,
            self.input,
            self.gear,
            self.read_original,
            self.clear,
            self.swap,
        ):
            widget.set_sensitive(False)
        try:
            self.pending = Gio.Subprocess.new(
                [sys.argv[0], "--selection"],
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
        self.result.set_visible(True)
        self.output.set_visible("translation" in state)
        self.actions.set_visible("translation" in state)
        error = state.get("error", "")
        note = state.get("note", "")
        self.error_actions.set_visible(bool(error))
        self.copy.set_label("Copy translation")
        accessible(self.copy, "Copy translation")
        self.output.set_label(state.get("translation", ""))
        self.note.set_label(error or note)
        self.note.remove_css_class("error")
        self.note.remove_css_class("dim-label")
        if error:
            self.note.add_css_class("error")
        elif note:
            self.note.add_css_class("dim-label")
        self.note.set_visible(bool(error or note))
        source = self.detected = state.get("detected", "")
        self.read_original.set_visible(
            self.voice_available and (bool(source) or self.source.get_selected() != 0)
        )
        if source and self.source.get_selected() == 0:
            self.engine.set_label(f"{LANGUAGES[source]} · {config.PROVIDERS[self.prefs.provider][0]}")
        self.refresh_swap()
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
        ("swap", "<Control><Shift>s"),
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
