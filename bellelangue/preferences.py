"""Provider and shortcut defaults. A pack download is independent of Save."""

from dataclasses import replace
from threading import Event, Thread
from time import sleep

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gio, GLib, Gtk

from . import config, model, ocr, offline
from .config import CHAT, CONFIGURABLE, PROVIDERS
from .keys import keyring
from .languages import LANGUAGES, OCR, SOURCES
from .model_picker import ModelPicker


def background(job, done):
    def worker():
        try:
            value, problem = job(), ""
        except ValueError as exc:
            value, problem = None, str(exc)
        except Exception:  # noqa: BLE001 - Keep private input and credentials out of diagnostics.
            value, problem = None, "Couldn’t complete the operation. Check your installation."
        GLib.idle_add(done, value, problem)

    Thread(target=worker, daemon=True).start()


def group(page, title, *rows, description=""):
    section = Adw.PreferencesGroup(title=title, description=description)
    for row in rows:
        section.add(row)
    page.add(section)
    return section


def combo(title, mapping, value):
    return Adw.ComboRow(
        title=title,
        model=Gtk.StringList.new(list(mapping.values())),
        selected=list(mapping).index(value),
        enable_search=len(mapping) > 12,
    )


def selected(row, mapping):
    return list(mapping)[row.get_selected()]


def extension_status(enable=False):
    try:

        def call(name):
            bus = Gio.bus_get_sync(Gio.BusType.SESSION)
            return bus.call_sync(
                "org.gnome.Shell",
                "/org/gnome/Shell",
                "org.gnome.Shell.Extensions",
                name,
                GLib.Variant("(s)", (config.UUID,)),
                None,
                Gio.DBusCallFlags.NONE,
                2500,
                None,
            ).unpack()[0]

        info = call("GetExtensionInfo")
        if not info:
            if enable:
                # Newly installed extensions are discovered at the next Shell startup.
                shell = Gio.Settings.new("org.gnome.shell")
                ids = shell.get_strv("enabled-extensions")
                if config.UUID not in ids:
                    shell.set_strv("enabled-extensions", [*ids, config.UUID])
                disabled = shell.get_strv("disabled-extensions")
                shell.set_strv("disabled-extensions", [x for x in disabled if x != config.UUID])
            return "Sign out and back in so GNOME can load the Bellelangue extension."
        if enable and info.get("state") != 1:
            # The enable call starts loading the extension asynchronously.
            # Only the activation worker may wait here, never the GTK main loop.
            call("EnableExtension")
            for delay in (0.05, 0.1, 0.2, 0.4, 0.8):
                sleep(delay)
                info = call("GetExtensionInfo")
                if info.get("state") == 1:
                    break
        if info.get("state") == 1:
            return ""
        return "Enable Bellelangue in GNOME Extensions to use shortcuts."
    except GLib.Error:
        return "Open Bellelangue in a GNOME desktop session to enable the extension."


class Preferences(Adw.Dialog):
    def __init__(self, parent):
        super().__init__(title="Settings", content_width=520, content_height=660)
        self.parent_window = parent
        self.saved = prefs = parent.prefs
        self.toolbar = Adw.ToolbarView()
        self.set_child(self.toolbar)
        self.header = header = Adw.HeaderBar(show_end_title_buttons=False, show_start_title_buttons=False)
        for label, action in (("Cancel", self.close), ("Save", self.save)):
            button = Gtk.Button(label=label)
            button.connect("clicked", lambda _, cb=action: cb())
            if label == "Save":
                button.add_css_class("suggested-action")
                header.pack_end(button)
            else:
                header.pack_start(button)
        self.banner = Adw.Banner(use_markup=False)
        self.banner.connect("button-clicked", self.cancel_download)
        self.cancel = None
        self.toolbar.add_top_bar(header)
        self.toolbar.add_top_bar(self.banner)
        self.page = page = Adw.PreferencesPage()
        self.toolbar.set_content(page)

        self.provider = combo("Provider", {k: v[0] for k, v in PROVIDERS.items()}, prefs.provider)
        self.url = Adw.EntryRow(title="API endpoint", text=prefs.url)
        self.model = Adw.EntryRow(title="Model ID", text=prefs.model)
        self.key = Adw.PasswordEntryRow(title="API key")
        self.picker = ModelPicker(self.model, self.credentials)
        self.model.add_suffix(self.picker)
        self.forget = Adw.SwitchRow(
            title="Remove saved key",
            subtitle="Save to delete the key and return to offline translation.",
        )
        self.consent = Adw.SwitchRow(
            title="Allow sending text",
            use_markup=False,
            active=prefs.remote and prefs.consent == prefs.destination,
        )
        self.provider_group = group(
            page, "Translation", self.provider, self.url, self.model, self.key, self.forget, self.consent
        )
        self.packs = Adw.ExpanderRow(title="Language packs")
        self.pack_buttons = {}
        self.pack_group = group(page, "", self.packs)
        self.engine_row = Adw.ActionRow(
            title="Update offline engine", subtitle="Improve detection for short selections."
        )
        update = Gtk.Button(label="Update", valign=Gtk.Align.CENTER)
        update.connect("clicked", lambda _: self.download(None))
        self.engine_row.add_suffix(update)
        self.packs.add_row(self.engine_row)
        for pair, (_, size, _) in offline.PAIRS.items():
            row = Adw.ActionRow(title=offline.label(pair), subtitle=f"{size} MB")
            button = Gtk.Button(valign=Gtk.Align.CENTER)
            button.connect("clicked", lambda _, p=pair: self.change_pack(p))
            self.pack_buttons[pair] = button
            row.add_suffix(button)
            self.packs.add_row(row)
        self.refresh_packs()
        # Without a pack, downloading one is the first thing to do here.
        self.packs.set_expanded(not any(offline.installed(pair) for pair in offline.PAIRS))

        self.sources, self.targets = SOURCES, LANGUAGES
        self.source = combo("Translate from", self.sources, prefs.source)
        self.target = combo("Translate into", self.targets, prefs.target)
        group(page, "Default languages", self.source, self.target)
        self.recognition = Adw.ExpanderRow(title="Text recognition")
        self.codes = {}
        group(
            page,
            "Screen capture",
            self.recognition,
            description="Recognition runs on this device. Install more Tesseract languages to add them here.",
        )
        background(ocr.languages, self.show_ocr)

        self.provider.connect("notify::selected", self.provider_changed)
        self.url.connect("changed", self.endpoint_changed)
        self.model.connect("changed", self.destination_changed)
        self.key.connect("changed", self.picker.invalidate)
        self.forget.connect("notify::active", self.forget_changed)
        self.connect("closed", lambda *_: self.picker.invalidate())
        self.refresh_provider()

    def show_ocr(self, codes, problem):
        if problem:
            self.recognition.set_subtitle(problem)
            return
        for code in codes:
            switch = Adw.SwitchRow(title=OCR.get(code, code), active=code in self.saved.ocr.split("+"))
            switch.connect("notify::active", self.refresh_ocr)
            self.recognition.add_row(switch)
            self.codes[code] = switch
        self.refresh_ocr()

    def refresh_ocr(self, *_):
        self.recognition.set_subtitle(
            ", ".join(row.get_title() for row in self.codes.values() if row.get_active())
            or "Choose a language"
        )

    def warn(self, problem):
        self.banner.set_title(problem)
        self.banner.set_revealed(bool(problem))

    def refresh_packs(self):
        count = 0
        for pair, button in self.pack_buttons.items():
            installed = offline.installed(pair)
            count += installed
            button.set_label("Remove…" if installed else "Download")
            button.update_property(
                [Gtk.AccessibleProperty.LABEL],
                [f"{'Remove' if installed else 'Download'} {offline.label(pair)}"],
            )
        self.engine_row.set_visible(count > 0 and not offline.runtime_ready())
        self.packs.set_subtitle(
            f"{count} installed" if count else "Download a pair to translate offline"
        )

    def change_pack(self, pair):
        if not offline.installed(pair):
            self.download(pair)
            return
        size = offline.PAIRS[pair][1]
        dialog = Adw.AlertDialog(
            heading=f"Remove {offline.label(pair)}?",
            body=f"This frees about {size} MB. You can download the pack again later.",
            close_response="cancel",
            default_response="cancel",
        )
        dialog.add_response("cancel", "Cancel")
        dialog.add_response("remove", "Remove")
        dialog.set_response_appearance("remove", Adw.ResponseAppearance.DESTRUCTIVE)
        dialog.connect("response::remove", lambda *_: self.remove_pack(pair))
        dialog.present(self)

    def remove_pack(self, pair):
        self.packs.set_sensitive(False)

        def done(_, problem):
            self.packs.set_sensitive(True)
            self.refresh_packs()
            self.warn(problem)

        background(lambda: offline.remove(pair), done)

    def cancel_download(self, *_):
        if self.cancel:
            self.cancel.set()
            self.banner.set_button_label(None)
            self.warn("Cancelling download…")

    def download(self, pair):
        self.cancel = cancel = Event()
        self.warn("Preparing download…")
        self.set_can_close(False)
        self.header.set_sensitive(False)
        self.page.set_sensitive(False)

        def progress(message, can_cancel=False):
            if not cancel.is_set():
                self.warn(message)
                self.banner.set_button_label("Cancel download" if can_cancel else None)

        def install():
            if pair is None:
                GLib.idle_add(progress, "Updating the offline engine…")
                offline.prepare_runtime()
            else:
                offline.install(pair, lambda *args: GLib.idle_add(progress, *args), cancel.is_set)

        def done(_, problem):
            self.cancel = None
            self.banner.set_button_label(None)
            self.set_can_close(True)
            self.header.set_sensitive(True)
            self.page.set_sensitive(True)
            self.refresh_packs()
            self.warn("" if cancel.is_set() else problem)

        background(install, done)

    def provider_changed(self, *_):
        provider = selected(self.provider, PROVIDERS)
        same = provider == self.saved.provider
        self.forget.set_active(False)
        self.url.set_text(self.saved.url if same else PROVIDERS[provider][1])
        self.model.set_text(self.saved.model if same else "")
        self.endpoint_changed()

    def endpoint_changed(self, *_):
        self.key.set_text("")
        self.picker.invalidate()
        self.destination_changed()

    def destination_changed(self, *_):
        self.consent.set_active(False)
        self.refresh_provider()

    def forget_changed(self, *_):
        self.key.set_text("")
        self.picker.invalidate()
        for row in (self.key, self.model, self.consent):
            row.set_sensitive(not self.forget.get_active())

    def refresh_provider(self):
        provider = selected(self.provider, PROVIDERS)
        local = provider == "offline"
        self.pack_group.set_visible(local)
        if local != (self.targets is offline.OFFLINE):
            source = selected(self.source, self.sources)
            target = selected(self.target, self.targets)
            self.targets = offline.OFFLINE if local else LANGUAGES
            self.sources = {"auto": "Detect language", **self.targets}
            for menu, choices, code, default in (
                (self.source, self.sources, source, "auto"),
                (self.target, self.targets, target, "en"),
            ):
                menu.set_model(Gtk.StringList.new(list(choices.values())))
                menu.set_selected(list(choices).index(code if code in choices else default))
                menu.set_enable_search(not local)
        self.url.set_visible(provider in CONFIGURABLE)
        self.model.set_visible(PROVIDERS[provider][2] in CHAT)
        self.key.set_visible(not local)
        url = self.url.get_text().strip()
        same = provider == self.saved.provider and self.saved.url == url and self.saved.use_key
        self.forget.set_visible(same)
        if not same:
            self.forget.set_active(False)
        title = "API key (optional)" if provider in CONFIGURABLE else "API key"
        self.key.set_title("Saved API key (type to replace)" if same else title)
        try:
            remote = config.Settings(provider=provider, url=url).remote
        except ValueError:
            remote = True
        self.consent.set_visible(remote)
        self.consent.set_subtitle(
            f"Send selected, recognised or typed text to {url or 'this provider'}. Fees may apply."
        )
        if local:
            description = (
                "Download packs from Argos. The first download also installs the translation "
                "engine from PyPI. Translations stay on this device."
            )
        elif remote:
            description = "API keys are stored in your desktop keyring."
        else:
            description = "Check that your local server keeps text on this device."
        self.provider_group.set_description(description)

    def credentials(self):
        provider = selected(self.provider, PROVIDERS)
        url = self.url.get_text().strip()
        key = self.key.get_text().strip()
        keep = (
            self.saved.provider == provider
            and self.saved.url == url
            and self.saved.use_key
            and not self.forget.get_active()
        )
        return config.Settings(provider=provider, url=url, use_key=keep or bool(key)), key

    def save(self):
        prefs, key = self.credentials()
        forget = self.forget.get_active()
        if forget:
            prefs = config.Settings()
        codes = "+".join(c for c, row in self.codes.items() if row.get_active())
        prefs = replace(
            prefs,
            model="" if forget else self.model.get_text().strip(),
            source=selected(self.source, self.sources),
            target=selected(self.target, self.targets),
            ocr=codes if self.codes else self.saved.ocr,
        )
        if forget:
            prefs = replace(prefs, source="auto", target="en")
        if self.consent.get_active() and not forget:
            prefs = replace(prefs, consent=prefs.destination)
        try:
            prefs.validate()
            if key:
                model.api_headers(prefs, key)
        except ValueError as exc:
            self.warn(str(exc))
            return
        self.set_can_close(False)
        self.toolbar.set_sensitive(False)
        self.warn("Saving…")

        def save_changes():
            if key:
                keyring(prefs, "store", key)
            if forget:
                keyring(self.saved, "clear")
            config.save(prefs)

        def done(_, problem):
            self.set_can_close(True)
            self.toolbar.set_sensitive(True)
            self.warn(problem)
            if not problem:
                self.parent_window.configure(prefs)
                self.close()

        background(save_changes, done)
