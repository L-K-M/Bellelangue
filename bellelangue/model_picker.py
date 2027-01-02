"""Searchable model dropdown. The adjacent ID remains editable even when offline."""

from threading import Event, Thread

import gi

gi.require_version("Gtk", "4.0")
from gi.repository import Gio, GLib, GObject, Gtk, Pango

from . import model
from .keys import keyring

SEARCH_DEBOUNCE_MS = 90


class _ModelItem(GObject.Object):
    __gtype_name__ = "BellelangueModelItem"

    def __init__(self, name, current=False):
        super().__init__()
        self.name = name
        self.current = bool(current)


class _ModelList(GObject.GObject, Gio.ListModel):
    __gtype_name__ = "BellelangueModelList"

    def __init__(self, items):
        super().__init__()
        self._items = list(items)

    def do_get_item_type(self):
        return _ModelItem.__gtype__

    def do_get_n_items(self):
        return len(self._items)

    def do_get_item(self, position):
        if 0 <= position < len(self._items):
            return self._items[position]
        return None


class ModelPicker(Gtk.MenuButton):
    def __init__(self, entry, credentials):
        super().__init__(
            label="Models",
            always_show_arrow=True,
            valign=Gtk.Align.CENTER,
            tooltip_text="Load models from this provider",
        )
        self.entry = entry
        self.credentials = credentials
        self.pending = None
        self._request_id = 0
        self._disposed = False
        self._filter_timer = 0
        self.names = []
        self.search = Gtk.SearchEntry(placeholder_text="Search models", hexpand=True)
        self.search.connect("changed", self.schedule_filter)
        self.search.connect("activate", self.select_match)
        self.search.connect("stop-search", lambda *_: self.popdown())
        self.refresh = Gtk.Button(icon_name="view-refresh-symbolic", tooltip_text="Reload models")
        self.refresh.connect("clicked", self.load)
        bar = Gtk.Box(spacing=6)
        bar.append(self.search)
        bar.append(self.refresh)

        self.status = Gtk.Label(
            wrap=True,
            wrap_mode=Pango.WrapMode.WORD_CHAR,
            max_width_chars=28,
            xalign=0,
            margin_top=6,
            margin_bottom=6,
        )
        self.selection = Gtk.SingleSelection()
        factory = Gtk.SignalListItemFactory()
        factory.connect("setup", self.setup_item)
        factory.connect("bind", self.bind_item)
        view = Gtk.ListView(model=self.selection, factory=factory, single_click_activate=True)
        view.connect("activate", self.choose)
        self.scroll = Gtk.ScrolledWindow(
            child=view,
            hscrollbar_policy=Gtk.PolicyType.NEVER,
            max_content_height=230,
            propagate_natural_height=True,
        )
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6, width_request=260)
        box.append(bar)
        box.append(self.status)
        box.append(self.scroll)
        popover = Gtk.Popover(child=box, has_arrow=False, halign=Gtk.Align.END)
        popover.connect("show", self.opened)
        popover.connect("closed", self.closed)
        self.set_popover(popover)

    def _cancel_filter(self):
        if self._filter_timer:
            GLib.Source.remove(self._filter_timer)
            self._filter_timer = 0

    @staticmethod
    def setup_item(_, item):
        row = Gtk.Box(spacing=6)
        label = Gtk.Label(
            xalign=0,
            hexpand=True,
            ellipsize=Pango.EllipsizeMode.MIDDLE,
            margin_top=7,
            margin_bottom=7,
            margin_start=6,
            margin_end=6,
        )
        check = Gtk.Image(
            icon_name="object-select-symbolic",
            valign=Gtk.Align.CENTER,
            margin_end=6,
            visible=False,
        )
        row.append(label)
        row.append(check)
        item.set_child(row)

    @staticmethod
    def bind_item(_, item):
        row = item.get_child()
        if row is None:
            return
        label = row.get_first_child()
        check = label.get_next_sibling() if label is not None else None
        entry = item.get_item()
        name = entry.name if hasattr(entry, "name") else str(entry)
        current = bool(getattr(entry, "current", False))
        label.set_label(name)
        tooltip = f"{name} (current model)" if current else name
        label.set_tooltip_text(tooltip)
        if check is not None:
            check.set_visible(current)

    def opened(self, *_):
        self._cancel_filter()
        self.search.set_text("")
        if self.names:
            self.filter_names()
            self.search.grab_focus()
        elif self.pending:
            self.message("Loading models…")
            self.search.grab_focus()
        else:
            self.load()
            self.search.grab_focus()

    def closed(self, *_):
        self._cancel_filter()
        if self.pending:
            self.pending.set()
            self.pending = None
        self.refresh.set_sensitive(True)

    def invalidate(self, *_):
        self._request_id += 1
        self.closed()
        self.popdown()
        self.names = []
        self.selection.set_model(None)
        if not self._disposed:
            self.message("")

    def dispose(self):
        self._disposed = True
        self.invalidate()

    def message(self, text):
        self.status.set_label(text)
        self.status.set_visible(bool(text))
        self.scroll.set_visible(not text)

    def load(self, *_):
        if self._disposed or self.pending:
            return
        prefs, key = self.credentials()
        self.names = []
        self.refresh.set_sensitive(False)
        self.message("Loading models…")
        self.pending = pending = Event()
        self._request_id += 1
        request_id = self._request_id

        def worker():
            try:
                token = key or (keyring(prefs) if prefs.use_key else "")
                names = model.list_models(prefs, token, pending.is_set)
                problem = "" if names else "No models available. Enter an ID or reload the list."
            except ValueError as exc:
                names, problem = [], str(exc)
            except Exception:  # noqa: BLE001 - Keep private input and credentials out of diagnostics.
                names, problem = [], "Couldn’t load models. Enter an ID or try again."
            GLib.idle_add(self.loaded, request_id, pending, names, problem)

        Thread(target=worker, daemon=True).start()

    def loaded(self, request_id, pending, names, problem):
        if self._disposed or request_id != self._request_id or pending is not self.pending:
            return False
        self.pending = None
        self.refresh.set_sensitive(True)
        if problem:
            self.message(problem)
        else:
            self.names = names
            self.filter_names()
        return False

    def schedule_filter(self, *_):
        if self._disposed or not self.names:
            return
        self._cancel_filter()
        self._filter_timer = GLib.timeout_add(SEARCH_DEBOUNCE_MS, self._run_scheduled_filter)

    def _run_scheduled_filter(self):
        self._filter_timer = 0
        if not self._disposed:
            self.filter_names()
        return False

    def filter_names(self, *_):
        self._cancel_filter()
        if self._disposed or not self.names:
            return
        query = self.search.get_text().strip().casefold()
        current = self.entry.get_text().strip()
        matches = []
        found_current = False
        for name in self.names:
            if query in name.casefold():
                is_current = bool(current) and name == current
                if is_current:
                    if found_current:
                        continue
                    found_current = True
                matches.append((name, is_current))
        if found_current:
            matches.sort(key=lambda pair: not pair[1])
        if not matches:
            self.selection.set_model(None)
            self.message("No matching models.")
            return
        self.selection.set_model(_ModelList([_ModelItem(n, c) for n, c in matches]))
        self.message("")

    def select_match(self, *_):
        if self._disposed or not self.names:
            return
        if self._filter_timer or self.status.get_visible():
            self.filter_names()
            if self.selection.get_selected_item():
                self.choose(None, self.selection.get_selected())

    def choose(self, _, position):
        item = self.selection.get_item(position)
        if self._disposed or not self.names or not item:
            return
        name = item.name if hasattr(item, "name") else str(item)
        self.popdown()
        if self.entry.get_text() != name:
            self.entry.set_text(name)
        self.entry.grab_focus()
