"""Native translator for typed or pasted text, and setup for the Shell shortcuts."""

import json
import os
import sys

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gio, GLib, Gtk, Pango

from . import __version__, config, offline
from .languages import LANGUAGES
from .preferences import Preferences, background, extension_status, group, selected


def dropdown(title):
    menu = Gtk.DropDown(tooltip_text=title, hexpand=True)
    menu.update_property([Gtk.AccessibleProperty.LABEL], [title])
    return menu


def label(**props):
    return Gtk.Label(xalign=0, wrap=True, wrap_mode=Pango.WrapMode.WORD_CHAR, **props)


class ShortcutsDialog(Adw.Dialog):
    def __init__(self):
        super().__init__(title="Keyboard Shortcuts", content_width=440, content_height=520)
        toolbar = Adw.ToolbarView()
        header = Adw.HeaderBar(show_end_title_buttons=False, show_start_title_buttons=False)
        close = Gtk.Button(label="Close")
        close.connect("clicked", lambda *_: self.close())
        header.pack_end(close)
        toolbar.add_top_bar(header)
        page = Adw.PreferencesPage()
        toolbar.set_content(page)
        self.set_child(toolbar)
        for title, shortcuts in (
            (
                "Bellelangue window",
                (
                    ("Translate typed text", "Ctrl + Enter"),
                    ("Open Settings", "Ctrl + ,"),
                    ("Close window", "Ctrl + W"),
                    ("Quit Bellelangue", "Ctrl + Q"),
                ),
            ),
            (
                "GNOME desktop",
                (
                    ("Translate selected text", "Super + Alt + T"),
                    ("Translate a screen area", "Super + Alt + Shift + T"),
                ),
            ),
            (
                "Translation popup",
                (
                    ("Copy translation", "Ctrl + C"),
                    ("Cancel capture or close", "Esc"),
                    ("Navigate controls", "Tab or arrow keys"),
                    ("Choose the focused control", "Enter"),
                    ("Scroll a long translation", "Page Up or Page Down"),
                ),
            ),
        ):
            group(
                page,
                title,
                *(Adw.ActionRow(title=name, subtitle=keys) for name, keys in shortcuts),
            )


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
        self.menu = Gtk.MenuButton(icon_name="open-menu-symbolic", tooltip_text="Main menu")
        self.menu.update_property([Gtk.AccessibleProperty.LABEL], ["Main menu"])
        menu = Gio.Menu()
        menu.append("Settings", "win.settings")
        menu.append("Keyboard Shortcuts", "win.shortcuts")
        menu.append("About Bellelangue", "win.about")
        section = Gio.Menu()
        section.append("Quit", "win.quit")
        menu.append_section(None, section)
        self.menu.set_menu_model(menu)
        for name, callback in (
            ("settings", self.settings),
            ("shortcuts", self.show_shortcuts),
            ("about", self.about),
            ("quit", self.quit),
        ):
            action = Gio.SimpleAction.new(name, None)
            action.connect("activate", callback)
            self.add_action(action)
        bar.pack_end(self.menu)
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
        menus.append(Gtk.Image(icon_name="go-next-symbolic"))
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
        self.copy_original.connect("clicked", self.copy_input)
        controls.append(self.copy_original)
        self.read_original = Gtk.Button(
            icon_name="audio-volume-high-symbolic", tooltip_text="Listen to original"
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
        self.note = label(selectable=True)
        self.copy = Gtk.Button(label="Copy translation", halign=Gtk.Align.START)
        self.copy.connect("clicked", self.copy_text)
        self.read_translation = Gtk.Button(
            label="Listen", tooltip_text="Listen to translation", visible=self.voice_available
        )
        self.read_translation.connect("clicked", self.listen)
        self.actions = Gtk.Box(spacing=8)
        self.actions.append(self.copy)
        self.actions.append(self.read_translation)
        self.speech_error = label(visible=False)
        for widget in (self.output, self.note, self.actions):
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

    def show_shortcuts(self, *_):
        if not self.get_visible_dialog():
            ShortcutsDialog().present(self)

    def about(self, *_):
        if self.get_visible_dialog():
            return
        dialog = Adw.AboutDialog(
            application_name="Bellelangue",
            application_icon=config.APP_ID,
            developer_name="Bellelangue developers",
            version=__version__,
            website="https://github.com/L-K-M/Bellelangue",
            issue_url="https://github.com/L-K-M/Bellelangue/issues",
            license_type=Gtk.License.CUSTOM,
            license="Bellelangue is released under the Unlicense.\nhttps://unlicense.org",
            copyright="Bellelangue contributors",
        )
        dialog.present(self)

    def quit(self, *_):
        self.close()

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
        empty = self.buffer.get_char_count() == 0
        self.hint.set_visible(empty)
        self.go.set_sensitive(not empty)
        self.copy_original.set_sensitive(not empty)
        self.copy_original.set_icon_name("edit-copy-symbolic")
        self.read_original.set_visible(
            self.voice_available and not empty and self.source.get_selected() != 0
        )
        self.output.set_label("")
        self.note.set_label("")

    def copy_text(self, *_):
        self.get_clipboard().set(self.output.get_label())
        self.copy.set_label("Copied")

    def copy_input(self, *_):
        self.get_clipboard().set(self.buffer.get_text(*self.buffer.get_bounds(), False))
        self.copy_original.set_icon_name("object-select-symbolic")

    def stop_speech(self):
        if self.speech:
            self.speech.force_exit()
            self.speech = None
        self.speaker = None
        self.speech_error.set_visible(False)
        self.read_translation.set_label("Listen")
        self.read_original.set_icon_name("audio-volume-high-symbolic")
        self.read_original.set_tooltip_text("Listen to original")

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
        else:
            text = self.output.get_label()
            code = selected(self.target, self.targets)
            button.set_label("Stop")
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
        for widget in (self.source, self.target, self.input, self.menu, self.read_original):
            widget.set_sensitive(True)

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
        self.go.set_label("Stop")
        for widget in (self.source, self.target, self.input, self.menu, self.read_original):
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
        self.copy.set_label("Copy translation")
        self.output.set_label(state.get("translation", ""))
        self.note.set_label(state.get("error") or state.get("note", ""))
        self.note.set_visible(bool(self.note.get_label()))
        source = self.detected = state.get("detected", "")
        self.read_original.set_visible(
            self.voice_available and (bool(source) or self.source.get_selected() != 0)
        )
        if source and self.source.get_selected() == 0:
            self.engine.set_label(f"{LANGUAGES[source]} · {config.PROVIDERS[self.prefs.provider][0]}")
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
        ("quit", "<Control>q"),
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
