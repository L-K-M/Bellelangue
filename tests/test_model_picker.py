import importlib
import sys
import types
import unittest
from unittest.mock import patch

from bellelangue import model


class FakeSignalMixin:
    def __init__(self, *args, **kwargs):
        self._init_args = (args, kwargs)
        self._signals = {}
        self._props = dict(kwargs)
        self._sensitive = True
        self._visible = True
        self._text = kwargs.get("text", "")
        self._label = kwargs.get("label", "")
        self._tooltip = kwargs.get("tooltip_text", "")
        self._children = []
        self._popover = None
        self.popped_down = False
        self.focused = False

    def connect(self, signal, callback):
        self._signals.setdefault(signal, []).append(callback)

    def emit(self, signal, *args):
        for cb in list(self._signals.get(signal, [])):
            cb(self, *args)

    def append(self, child):
        self._children.append(child)

    def get_first_child(self):
        return self._children[0] if self._children else None

    def get_next_sibling(self):
        return getattr(self, "_next_sibling", None)

    def set_child(self, child):
        self._child = child

    def get_child(self):
        return getattr(self, "_child", None)

    def set_visible(self, value):
        self._visible = bool(value)

    def get_visible(self):
        return self._visible

    def set_sensitive(self, value):
        self._sensitive = bool(value)

    def get_sensitive(self):
        return self._sensitive

    def set_text(self, value):
        self._text = value
        self.emit("changed")
        self.emit("search-changed")

    def get_text(self):
        return self._text

    def set_label(self, value):
        self._label = value

    def get_label(self):
        return self._label

    def set_tooltip_text(self, value):
        self._tooltip = value

    def get_tooltip_text(self):
        return self._tooltip

    def set_popover(self, popover):
        self._popover = popover

    def popdown(self):
        self.popped_down = True
        if self._popover is not None:
            self._popover.popdown()

    def grab_focus(self):
        self.focused = True


class FakeStringObject:
    def __new__(cls, value):
        obj = object.__new__(cls)
        obj._value = value
        return obj

    def get_string(self):
        return self._value


class FakeStringList:
    def __init__(self, items):
        self._items = list(items)

    @classmethod
    def new(cls, items):
        return cls(items)

    def get_n_items(self):
        return len(self._items)

    def get_item(self, pos):
        if 0 <= pos < len(self._items):
            return self._items[pos]
        return None


class FakeSelection:
    def __init__(self):
        self._model = None
        self._selected = 0

    def set_model(self, model):
        self._model = model
        self._selected = 0

    def get_model(self):
        return self._model

    def get_selected(self):
        return self._selected

    def get_item(self, position):
        if self._model is None:
            return None
        return self._model.get_item(position)

    def get_selected_item(self):
        return self.get_item(self._selected)


class FakeListItem:
    def __init__(self, item=None):
        self._child = None
        self._item = item

    def set_child(self, child):
        self._child = child

    def get_child(self):
        return self._child

    def get_item(self):
        return self._item


class FakeItemWrapper:
    def __init__(self, name, current=False):
        self.name = name
        self.current = bool(current)


class FakeModelList:
    def __init__(self, items):
        self._items = list(items)

    def get_n_items(self):
        return len(self._items)

    def get_item(self, pos):
        if 0 <= pos < len(self._items):
            return self._items[pos]
        return None


class FakeTimers:
    def __init__(self):
        self.next_id = 1
        self.active = {}
        self.removed = []
        self.idle = []

    def timeout_add(self, ms, cb, *args):
        tid = self.next_id
        self.next_id += 1
        self.active[tid] = (ms, cb, args)
        return tid

    def remove(self, tid):
        self.removed.append(tid)
        self.active.pop(tid, None)

    def fire(self, tid):
        ms, cb, args = self.active.pop(tid)
        return cb(*args)

    def idle_add(self, cb, *args):
        self.idle.append((cb, args))
        return len(self.idle)

    def flush_idle(self):
        while self.idle:
            cb, args = self.idle.pop(0)
            cb(*args)


def load_model_picker():
    timers = FakeTimers()

    class FakeBox(FakeSignalMixin):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self._siblings = {}

        def append(self, child):
            if self._children:
                self._children[-1]._next_sibling = child
            child._next_sibling = None
            self._children.append(child)

    class FakeBoxStatic:
        def __new__(cls, *args, **kwargs):
            return FakeBox(*args, **kwargs)

    gtk = types.SimpleNamespace(
        MenuButton=FakeSignalMixin,
        SearchEntry=FakeSignalMixin,
        Button=FakeSignalMixin,
        Box=FakeBoxStatic,
        Label=FakeSignalMixin,
        Image=FakeSignalMixin,
        SingleSelection=FakeSelection,
        SignalListItemFactory=FakeSignalMixin,
        ListView=FakeSignalMixin,
        ScrolledWindow=FakeSignalMixin,
        Popover=FakeSignalMixin,
        StringList=FakeStringList,
        StringObject=FakeStringObject,
        Align=types.SimpleNamespace(CENTER=1, END=2),
        PolicyType=types.SimpleNamespace(NEVER=0),
        Orientation=types.SimpleNamespace(VERTICAL=1),
    )
    pango = types.SimpleNamespace(
        WrapMode=types.SimpleNamespace(WORD_CHAR=0),
        EllipsizeMode=types.SimpleNamespace(MIDDLE=0),
    )
    glib = types.SimpleNamespace(
        timeout_add=timers.timeout_add,
        idle_add=timers.idle_add,
        Source=types.SimpleNamespace(remove=timers.remove),
    )

    class FakeGObject:
        def __init__(self, *args, **kwargs):
            pass

    class FakeListModel:
        pass

    class FakeGObjectNamespace:
        Object = FakeGObject
        GObject = FakeGObject

    class FakeListModelNamespace:
        ListModel = FakeListModel

    gobject = FakeGObjectNamespace
    gio = FakeListModelNamespace

    modules = {
        "gi": types.SimpleNamespace(require_version=lambda *a: None),
        "gi.repository": types.SimpleNamespace(Gio=gio, GLib=glib, GObject=gobject, Gtk=gtk, Pango=pango),
    }
    saved = {k: sys.modules.get(k) for k in (*modules, "bellelangue.model_picker")}
    try:
        sys.modules.pop("bellelangue.model_picker", None)
        sys.modules.update(modules)
        mod = importlib.import_module("bellelangue.model_picker")
        # On macOS (no real PyGObject), swap _ModelItem/_ModelList with fake equivalents
        mod._ModelItem = FakeItemWrapper
        mod._ModelList = FakeModelList
        return mod, timers, gtk, FakeListItem
    finally:
        for name, original in saved.items():
            if original is None:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = original


class ModelPickerTests(unittest.TestCase):
    def setUp(self):
        self.mp, self.timers, self.gtk, self.list_item_cls = load_model_picker()
        self.creds = [object(), "typed-key"]
        self.entry = self.gtk.Entry = self.gtk.Button()
        self.picker = self.mp.ModelPicker(self.entry, lambda: self.creds)

    def items_in_selection(self):
        model = self.picker.selection.get_model()
        if model is None:
            return []
        return [model.get_item(i) for i in range(model.get_n_items())]

    def test_debounce_coalesces_rapid_typing_and_marks_current_model(self):
        catalog = [f"model-{i:04d}" for i in range(4096)]
        self.picker.names = catalog
        self.entry.set_text("model-0042")

        calls = []
        orig_filter = self.picker.filter_names

        def tracked_filter(*a):
            calls.append(self.picker.search.get_text())
            return orig_filter(*a)

        self.picker.filter_names = tracked_filter

        for ch in ("m", "mo", "mod", "mode", "model", "model-"):
            self.picker.search.set_text(ch)
        self.assertEqual(calls, [])
        self.assertEqual(len(self.timers.active), 1)
        tid, (delay, _, _) = next(iter(self.timers.active.items()))
        self.assertEqual(delay, self.mp.SEARCH_DEBOUNCE_MS)

        self.timers.fire(tid)
        self.assertEqual(calls, ["model-"])
        self.assertEqual(self.picker._filter_timer, 0)
        items = self.items_in_selection()
        self.assertEqual(len(items), 4096)
        self.assertEqual(items[0].name, "model-0042")
        self.assertTrue(items[0].current)
        self.assertEqual(items[1].name, "model-0000")
        self.assertFalse(items[1].current)

        # Rapidly refine to an exact match: debounced to one filter call
        for q in ("model-0", "model-00", "model-004", "model-0042"):
            self.picker.search.set_text(q)
        self.assertEqual(len(calls), 1)
        tid = next(iter(self.timers.active))
        self.timers.fire(tid)
        self.assertEqual(calls, ["model-", "model-0042"])
        items = self.items_in_selection()
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0].name, "model-0042")
        self.assertTrue(items[0].current)

        # Empty query marks the current model, moves it first, and binds check icon + tooltip
        self.picker.search.set_text("")
        tid = next(iter(self.timers.active))
        self.timers.fire(tid)
        items = self.items_in_selection()
        self.assertEqual(len(items), 4096)
        self.assertEqual(items[0].name, "model-0042")
        self.assertTrue(items[0].current)
        self.assertFalse(items[1].current)

        list_item = self.list_item_cls()
        self.picker.setup_item(None, list_item)
        row = list_item.get_child()
        label = row.get_first_child()
        check = label.get_next_sibling()

        class BoundItem:
            def __init__(self, child, item):
                self._child = child
                self._item = item

            def get_child(self):
                return self._child

            def get_item(self):
                return self._item

        self.picker.bind_item(None, BoundItem(row, items[0]))
        self.assertEqual(label.get_label(), "model-0042")
        self.assertEqual(label.get_tooltip_text(), "model-0042 (current model)")
        self.assertTrue(check.get_visible())

        self.picker.bind_item(None, BoundItem(row, items[1]))
        self.assertEqual(label.get_label(), "model-0000")
        self.assertEqual(label.get_tooltip_text(), "model-0000")
        self.assertFalse(check.get_visible())

    def test_enter_flushes_pending_debounce_and_choose_updates_entry(self):
        self.picker.names = ["alpha", "beta", "gamma"]
        self.entry.set_text("gamma")
        self.picker.search.set_text("bet")
        self.assertEqual(len(self.timers.active), 1)

        # Pressing Enter before debounce fires must flush filter and select beta
        self.picker.select_match()
        self.assertEqual(self.timers.active, {})
        self.assertEqual(self.entry.get_text(), "beta")
        self.assertTrue(self.picker.popped_down)
        self.assertTrue(self.entry.focused)

        # Pressing Enter AFTER the debounce timer has already fired must still select the match
        self.entry.set_text("beta")
        self.picker.popped_down = False
        self.picker.entry.focused = False
        self.picker.search.set_text("alp")
        self.assertEqual(len(self.timers.active), 1)
        tid = next(iter(self.timers.active))
        self.timers.fire(tid)
        self.assertEqual(self.timers.active, {})
        self.assertEqual(self.picker._filter_timer, 0)
        self.picker.select_match()
        self.assertEqual(self.entry.get_text(), "alpha")
        self.assertTrue(self.picker.popped_down)
        self.assertTrue(self.entry.focused)

        # Pressing Enter when no matches exist must not crash or call choose
        self.entry.set_text("gamma")
        self.picker.popped_down = False
        self.picker.search.set_text("zzz")
        self.picker.filter_names()
        self.assertIsNone(self.picker.selection.get_model())
        self.assertEqual(self.picker.status.get_label(), "No matching models.")
        self.assertFalse(self.picker.status.get_visible() is False)
        self.picker.select_match()
        self.assertFalse(self.picker.popped_down)
        self.assertEqual(self.entry.get_text(), "gamma")

    def test_close_and_reopen_generation_scoping_and_busy_state(self):
        def start_blocked(_prefs, _key, _cancelled):
            return ["model-a"]

        with patch.object(model, "list_models", side_effect=start_blocked):
            self.picker.load()
            req1_id = self.picker._request_id
            pending1 = self.picker.pending
            self.assertFalse(self.picker.refresh.get_sensitive())
            self.assertEqual(self.picker.status.get_label(), "Loading models…")

            # Reopening while request 1 is still winding down must not stack request 2
            self.picker.opened()
            self.assertIs(self.picker.pending, pending1)
            self.assertEqual(self.picker.status.get_label(), "Loading models…")
            self.assertFalse(self.picker.refresh.get_sensitive())

            # Closing popover cancels pending1 and immediately restores Refresh
            self.picker.closed()
            self.assertTrue(pending1.is_set())
            self.assertIsNone(self.picker.pending)
            self.assertTrue(self.picker.refresh.get_sensitive())

            # Stale completion of req1 after reopening with req2 must be ignored
            self.picker.load()
            req2_id = self.picker._request_id
            pending2 = self.picker.pending
            self.assertGreater(req2_id, req1_id)

            self.picker.loaded(req1_id, pending1, ["stale-model"], "")
            self.assertIs(self.picker.pending, pending2)
            self.assertEqual(self.picker.names, [])
            self.assertEqual(self.picker.status.get_label(), "Loading models…")

            # Failed refresh keeps self.entry text intact and shows error state
            self.entry.set_text("custom-typed-id")
            self.picker.loaded(req2_id, pending2, [], "Couldn’t load models. Check the API key.")
            self.assertIsNone(self.picker.pending)
            self.assertTrue(self.picker.refresh.get_sensitive())
            self.assertEqual(self.entry.get_text(), "custom-typed-id")
            self.assertEqual(self.picker.status.get_label(), "Couldn’t load models. Check the API key.")
            self.assertTrue(self.picker.status.get_visible())
            self.assertFalse(self.picker.scroll.get_visible())

            # Empty catalog state
            self.picker.load()
            req3_id = self.picker._request_id
            pending3 = self.picker.pending
            self.picker.loaded(req3_id, pending3, [], "No models available. Enter an ID or reload the list.")
            self.assertIsNone(self.picker.pending)
            self.assertTrue(self.picker.refresh.get_sensitive())
            self.assertEqual(self.picker.names, [])
            self.assertTrue(self.picker.status.get_visible())
            self.assertFalse(self.picker.scroll.get_visible())

    def test_close_and_dispose_cancel_pending_debounce_and_ignore_late_callbacks(self):
        self.picker.names = ["one", "two"]
        self.picker.search.set_text("on")
        self.assertEqual(len(self.timers.active), 1)

        self.picker.closed()
        self.assertEqual(self.timers.active, {})

        self.picker.search.set_text("tw")
        self.assertEqual(len(self.timers.active), 1)
        self.picker.dispose()
        self.assertTrue(self.picker._disposed)
        self.assertEqual(self.timers.active, {})
        self.assertIsNone(self.picker.selection.get_model())

        # Late idle callback after disposal returns False and touches no GTK widgets
        self.picker.message = lambda *_: (_ for _ in ()).throw(AssertionError("touched disposed status"))
        self.picker.filter_names = lambda *_: (_ for _ in ()).throw(AssertionError("touched disposed filter"))
        self.assertFalse(self.picker.loaded(999, None, ["late"], ""))
        self.assertFalse(self.picker.loaded(999, None, ["late"], ""))
        self.picker.load()  # must be a no-op


if __name__ == "__main__":
    unittest.main()
