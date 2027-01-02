"""Construct the real GTK window and Preferences in the headless session.

This never contacts a provider and never runs a pack download: it exercises
widget construction, the composer state, result rendering, Settings
validation and the extension-status D-Bus call. Writes
/tmp/result-desktop = pass|fail: ...
"""

import sys
import traceback

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, GLib  # noqa: E402

failures = []


def check(condition, message):
    if not condition:
        failures.append(message)
        print("CHECK FAIL:", message)
    else:
        print("check ok:", message)


def wait_for(predicate, callback, timeout_ms=15000, interval=100):
    elapsed = 0

    def tick():
        nonlocal elapsed
        try:
            if predicate():
                callback()
                return GLib.SOURCE_REMOVE
        except Exception:
            failures.append("predicate raised")
            traceback.print_exc()
        elapsed += interval
        if elapsed >= timeout_ms:
            failures.append("wait timeout")
            callback()
            return GLib.SOURCE_REMOVE
        return GLib.SOURCE_CONTINUE

    GLib.timeout_add(interval, tick)


def run():
    from bellelangue.desktop import Window

    app = Adw.Application(application_id="ch.lkmc.Bellelangue.Smoke")
    state = {"win": None, "dlg": None}

    def finish():
        try:
            if state["dlg"] is not None:
                state["dlg"].close()
        except Exception:
            pass
        result = "pass" if not failures else "fail: " + "; ".join(failures)
        with open("/tmp/result-desktop", "w", encoding="utf-8") as handle:
            handle.write(result)
        print("DESKTOP SMOKE", result)
        GLib.timeout_add(150, app.quit)

    def open_preferences():
        win = state["win"]
        win.settings()

        def dialog_ready():
            dlg = win.get_visible_dialog()
            if dlg is None:
                return False
            state["dlg"] = dlg
            try:
                check(dlg.provider is not None, "preferences has provider row")
                names = [
                    "offline", "deepl-free", "deepl", "libre", "ollama", "llama",
                    "openai", "anthropic", "venice", "openrouter", "custom",
                ]
                dlg.provider.set_selected(names.index("openai"))
                dlg.model.set_text("gpt-smoke-model")
                # No key and no consent: Save must warn and stay open.
                dlg.save()
                GLib.timeout_add(400, verify_save_warning)
            except Exception:
                failures.append("preferences interaction raised")
                traceback.print_exc()
                GLib.timeout_add(0, finish)
            return True

        wait_for(lambda: win.get_visible_dialog() is not None, dialog_ready)

    def verify_save_warning():
        dlg = state["dlg"]
        try:
            check(dlg.banner.get_revealed(), "invalid Save reveals a banner")
            check(bool(dlg.banner.get_title()), "banner has a message")
            check(dlg.get_visible(), "dialog stays open after invalid Save")
        except Exception:
            failures.append("save warning check raised")
            traceback.print_exc()
        finish()

    def on_activate(_app):
        try:
            win = Window(app)
            state["win"] = win
            win.set_default_size(558, 640)
            win.present()
        except Exception:
            failures.append("Window construction raised")
            traceback.print_exc()
            finish()
            return

        def steps():
            try:
                check(win.setup.get_revealed(), "first-run setup banner visible without packs")
                win.buffer.set_text("Bonjour le monde", -1)
                check(win.go.get_sensitive(), "Translate enabled for text")
                win.display({
                    "translation": "Hello world",
                    "note": "noun phrase",
                    "detected": "fr",
                    "target": "en",
                })
                check(win.output.get_visible(), "result output shown")
                check("Hello world" in win.output.get_label(), "result label populated")
                check(win.actions.get_visible(), "copy/listen actions shown")
                # The extension is enabled by the session setup, so the Enable
                # button must disappear after the status D-Bus round-trip.
                GLib.timeout_add(1500, lambda: (
                    check(not win.enable.get_visible(), "Enable control hidden for active extension"),
                    open_preferences(),
                    GLib.SOURCE_REMOVE)[2])
            except Exception:
                failures.append("window steps raised")
                traceback.print_exc()
                finish()

        GLib.timeout_add(600, steps)

    app.connect("activate", on_activate)
    GLib.timeout_add_seconds(40, lambda: (failures.append("hard timeout"), finish(), GLib.SOURCE_REMOVE)[2])
    app.run(sys.argv)


if __name__ == "__main__":
    run()
