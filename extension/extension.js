import Clutter from 'gi://Clutter';
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import Meta from 'gi://Meta';
import Pango from 'gi://Pango';
import Shell from 'gi://Shell';
import St from 'gi://St';
import {Extension} from 'resource:///org/gnome/shell/extensions/extension.js';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import {SelectArea} from 'resource:///org/gnome/shell/ui/screenshot.js';
import {GrabHelper} from 'resource:///org/gnome/shell/ui/grabHelper.js';
import {ensureActorVisibleInScrollView} from 'resource:///org/gnome/shell/misc/animationUtils.js';

const ACTIONS = ['selection', 'area'];
const clipboard = () => St.Clipboard.get_default();

function column(style) {
    return new St.BoxLayout({orientation: Clutter.Orientation.VERTICAL, style_class: style});
}

function paragraph(text, style) {
    const label = new St.Label({text, style_class: style, x_expand: true});
    label.clutter_text.line_wrap = true;
    label.clutter_text.line_wrap_mode = Pango.WrapMode.WORD_CHAR;
    label.clutter_text.ellipsize = Pango.EllipsizeMode.NONE;
    return label;
}

function button(name, callback, icon = '', style = '') {
    const widget = new St.Button({style_class: 'bl-button ' + style, accessible_name: name,
        reactive: true, can_focus: true, y_align: Clutter.ActorAlign.CENTER});
    if (icon)
        widget.child = new St.Icon({icon_name: icon, icon_size: 16});
    else
        widget.label = name;
    widget.connect('clicked', callback);
    return widget;
}

function languageButton(name, description, callback) {
    const widget = button(description + ' ' + name, callback);
    const row = new St.BoxLayout({style_class: 'bl-row'});
    row.add_child(new St.Label({text: name, y_align: Clutter.ActorAlign.CENTER}));
    row.add_child(new St.Icon({icon_name: 'pan-down-symbolic', icon_size: 12}));
    widget.child = row;
    return widget;
}

function controls(actor) {
    if (!actor.visible)
        return [];
    if (actor instanceof St.Button)
        return [actor];
    if (actor instanceof St.Entry)
        return [actor.clutter_text];
    return actor.get_children().flatMap(controls);
}

function moveFocus(sheet, focus, key) {
    const buttons = controls(sheet);
    if (!buttons.includes(focus)) {
        buttons[0]?.grab_key_focus();
        return;
    }
    const horizontal = key === Clutter.KEY_Left || key === Clutter.KEY_Right;
    const direction = key === Clutter.KEY_Left || key === Clutter.KEY_Up ? -1 : 1;
    const center = actor => {
        const [x, y] = actor.get_transformed_position();
        return [x + actor.width / 2, y + actor.height / 2];
    };
    const [x, y] = center(focus);
    let closest = null;
    let distance = Infinity;
    for (const candidate of buttons) {
        const [cx, cy] = center(candidate);
        const along = horizontal ? cx - x : cy - y;
        const across = horizontal ? cy - y : cx - x;
        if (along * direction <= 2 || (horizontal && Math.abs(across) > 2))
            continue;
        const score = Math.abs(along) * 1000 + Math.abs(across);
        if (score < distance) {
            closest = candidate;
            distance = score;
        }
    }
    closest?.grab_key_focus();
}

function scrollable(content, height) {
    const scroll = new St.ScrollView({style: 'max-height: ' + height + 'px;',
        overlay_scrollbars: true});
    scroll.set_policy(St.PolicyType.NEVER, St.PolicyType.AUTOMATIC);
    scroll.set_child(content);
    return scroll;
}

function showActorInScroll(scroll, actor) {
    const adjustment = scroll.vadjustment;
    const [, actorY] = actor.get_transformed_position();
    const [, viewportY] = scroll.get_transformed_position();
    const bottom = actorY - viewportY + actor.height;
    if (bottom > adjustment.page_size) {
        adjustment.value = Math.min(
            adjustment.upper - adjustment.page_size,
            bottom - adjustment.page_size);
    }
}

export default class Bellelangue extends Extension {
    enable() {
        this._sequence ??= 0;
        this._launcher = this.metadata['bellelangue-flatpak']
            ? ['/usr/bin/flatpak', 'run', 'ch.lkmc.Bellelangue']
            : [this.path.startsWith(GLib.get_home_dir() + '/.local/')
                ? GLib.get_home_dir() + '/.local/bin/bellelangue' : '/usr/bin/bellelangue'];
        this._keys = this.getSettings();
        for (const name of ACTIONS) {
            Main.wm.addKeybinding('bellelangue-' + name, this._keys,
                Meta.KeyBindingFlags.IGNORE_AUTOREPEAT, Shell.ActionMode.NORMAL,
                () => this._start(name));
        }
        this._signals = [
            [Main.overview, 'showing'],
            [Main.sessionMode, 'updated'],
            [Main.layoutManager, 'monitors-changed'],
        ].map(([obj, signal]) => [obj, obj.connect(signal, () => this._close())]);
    }

    disable() {
        for (const name of ACTIONS)
            Main.wm.removeKeybinding('bellelangue-' + name);
        for (const [obj, id] of this._signals)
            obj.disconnect(id);
        this._close();
        this._keys = null;
    }

    _stopProcess() {
        this._task?.force_exit();
        this._task = null;
        this._speaker = null;
        if (this._timeout)
            GLib.Source.remove(this._timeout);
        this._timeout = 0;
    }

    _close() {
        this._sequence++;
        this._stopProcess();
        this._state = null;
        this._copyButton = null;
        this._scroll = null;
        this._monitor = null;
        this._languageChoices = null;
        this._languageSearch = null;
        this._pickType = '';
        if (this._selector) {
            this._selector._grabHelper?.ungrab();
            this._selector = null;
        }
        if (this._grab) {
            const grab = this._grab;
            this._grab = null;
            grab.ungrab();
        }
        this._popup?.destroy();
        this._popup = null;
    }

    async _start(name) {
        this._close();
        const seq = this._sequence;
        this._anchor = global.get_pointer().slice(0, 2);
        this._monitor = global.display.get_current_monitor();
        if (name === 'selection') {
            this._timeout = GLib.timeout_add(GLib.PRIORITY_DEFAULT, 4000, () => {
                this._timeout = 0;
                this._sequence++;
                this._show({error: 'Couldn’t read the selection. Try capturing an area.'});
                return GLib.SOURCE_REMOVE;
            });
            clipboard().get_text(St.ClipboardType.PRIMARY, (_clip, text) => {
                if (this._sequence !== seq)
                    return;
                this._stopProcess();
                if (!text?.trim())
                    this._show({error: 'Select text or press Super + Alt + Shift + T to capture an area.'});
                else if ([...text.slice(0, 8001).replace(/\r\n/g, '\n')].length > 4000)
                    this._show({error: 'Select up to 4,000 characters.'});
                else
                    this._translate({text});
            });
            return;
        }

        try {
            this._selector = new SelectArea();
            const rect = await this._selector.selectAsync();
            if (this._sequence !== seq || !rect)
                return;
            this._selector = null;
            const {x, y, width, height} = rect;
            this._anchor = [x, y + height, y];
            if (width * height > 16000000 || Math.min(width, height) < 4) {
                this._show({error: 'Draw a rectangle around a few lines of text.'});
                return;
            }
            const stream = Gio.MemoryOutputStream.new_resizable();
            await new Shell.Screenshot().screenshot_area(x, y, width, height, stream);
            stream.close(null);
            if (this._sequence === seq)
                this._translate({}, stream.steal_as_bytes());
        } catch {
            if (this._sequence === seq)
                this._show({error: 'Couldn’t capture this area. Try again on an unlocked desktop.'});
        } finally {
            if (this._sequence === seq)
                this._selector = null;
        }
    }

    _translate(request, image = null) {
        this._stopProcess();
        const seq = ++this._sequence;
        this._show({busy: image ? 'Reading the screen…' : 'Translating…'});
        if (seq !== this._sequence)
            return;
        const failed = {error: 'Couldn’t start Bellelangue. Check the installation.'};
        try {
            const task = Gio.Subprocess.new([...this._launcher, image ? '--area' : '--selection'],
                Gio.SubprocessFlags.STDIN_PIPE | Gio.SubprocessFlags.STDOUT_PIPE |
                Gio.SubprocessFlags.STDERR_SILENCE);
            this._task = task;
            this._timeout = GLib.timeout_add_seconds(GLib.PRIORITY_DEFAULT, 120, () => {
                this._timeout = 0;
                this._sequence++;
                this._stopProcess();
                this._show({error: 'Translation timed out. Try less text or another provider.'});
                return GLib.SOURCE_REMOVE;
            });
            const input = image ?? new GLib.Bytes(new TextEncoder().encode(JSON.stringify(request)));
            task.communicate_async(input, null, (proc, result) => {
                if (seq !== this._sequence)
                    return;
                this._task = null;
                this._stopProcess();
                let state;
                try {
                    const [, bytes] = proc.communicate_finish(result);
                    state = JSON.parse(new TextDecoder().decode(bytes.get_data()));
                } catch {
                    state = failed;
                }
                this._show(state);
            });
        } catch {
            this._stopProcess();
            this._show(failed);
        }
    }

    _show(state) {
        this._state = state;
        if (!this._popup) {
            const popup = this._popup = column('bl-sheet');
            popup.reactive = true;
            popup.can_focus = true;
            Main.layoutManager.addTopChrome(popup);
            popup.connect('captured-event', (_actor, event) => {
                if (event.type() !== Clutter.EventType.KEY_PRESS)
                    return Clutter.EVENT_PROPAGATE;
                const key = event.get_key_symbol();
                const focus = global.stage.key_focus;
                if ([Clutter.KEY_Left, Clutter.KEY_Right, Clutter.KEY_Down, Clutter.KEY_Up].includes(key)) {
                    if (focus === this._languageSearch?.clutter_text) {
                        if ([Clutter.KEY_Left, Clutter.KEY_Right].includes(key))
                            return Clutter.EVENT_PROPAGATE;
                        if (key === Clutter.KEY_Down) {
                            this._focusLanguageChoice();
                            return Clutter.EVENT_STOP;
                        }
                    }
                    moveFocus(popup, focus, key);
                    return Clutter.EVENT_STOP;
                }
                if ([Clutter.KEY_Tab, Clutter.KEY_ISO_Left_Tab].includes(key)) {
                    const backwards = key === Clutter.KEY_ISO_Left_Tab ||
                        !!(event.get_state() & Clutter.ModifierType.SHIFT_MASK);
                    const buttons = controls(popup);
                    const index = buttons.indexOf(focus);
                    const next = backwards ? (index <= 0 ? buttons.length - 1 : index - 1)
                        : (index + 1) % buttons.length;
                    buttons[next]?.grab_key_focus();
                    return Clutter.EVENT_STOP;
                }
                if (focus instanceof St.Button && [Clutter.KEY_Return, Clutter.KEY_KP_Enter].includes(key)) {
                    focus.emit('clicked', 1);
                    return Clutter.EVENT_STOP;
                }
                if (this._scroll && [Clutter.KEY_Page_Down, Clutter.KEY_Page_Up].includes(key)) {
                    const adj = this._scroll.vadjustment;
                    adj.value += (key === Clutter.KEY_Page_Down ? 1 : -1) * adj.page_size;
                    return Clutter.EVENT_STOP;
                }
                if (event.has_control_modifier() && event.get_key_symbol() === Clutter.KEY_c &&
                    this._state?.translation) {
                    this._copy(this._state.translation, this._copyButton);
                    return Clutter.EVENT_STOP;
                }
                return Clutter.EVENT_PROPAGATE;
            });
            this._grab = new GrabHelper(popup);
            const grabbed = this._grab.grab({actor: popup, focus: popup, onUngrab: () => {
                // GrabHelper still needs the actor until it has released its modal grab.
                this._grab = null;
                if (this._popup === popup) {
                    this._popup = null;
                    this._close();
                    GLib.idle_add_once(GLib.PRIORITY_DEFAULT, () => popup.destroy());
                }
            }});
            if (!grabbed) {
                this._grab = null;
                this._close();
                return;
            }
        }
        this._draw();
    }

    _draw(pick = '', restore = '') {
        const sheet = this._popup;
        if (!this._state.busy)
            this._stopProcess();
        this._copyButton = null;
        this._scroll = null;
        this._languageChoices = null;
        this._languageSearch = null;
        this._pickType = '';
        sheet.destroy_all_children();
        const state = this._state;
        const voiceAvailable = GLib.file_test('/usr/bin/espeak-ng', GLib.FileTest.IS_EXECUTABLE);
        const monitor = this._monitor ?? global.display.get_current_monitor();
        const area = Main.layoutManager.getWorkAreaForMonitor(monitor);
        const scale = St.ThemeContext.get_for_stage(global.stage).scale_factor;
        sheet.width = Math.min(408 * scale, area.width - 20 * scale);
        const limit = Math.min(320, Math.max(80, area.height / scale - 168));
        const top = new St.BoxLayout({style_class: 'bl-row'});
        sheet.add_child(top);
        const content = column('bl-content');
        let focus = sheet;
        let search = null;
        let currentChoice = null;
        const close = button('Close', () => this._close(), 'window-close-symbolic');
        const settings = button('Settings', () => {
            this._close();
            Gio.Subprocess.new([...this._launcher, '--settings'], Gio.SubprocessFlags.NONE);
        }, 'emblem-system-symbolic');
        if (pick) {
            top.add_child(button('Back', () => this._draw('', pick), 'go-previous-symbolic'));
            top.add_child(paragraph(pick === 'source' ? 'Translate from' : 'Translate into', 'bl-heading'));
            const languages = pick === 'source' ? {auto: 'Detect language', ...state.languages} : state.languages;
            const choose = code => this._translate({
                text: state.text, source: state.source, target: state.target, [pick]: code,
            });
            const choices = [];
            for (const [code, name] of Object.entries(languages)) {
                const choice = button(name, () => choose(code), '',
                    code === state[pick] ? 'bl-primary' : '');
                content.add_child(choice);
                choices.push({code, name, button: choice});
                if (code === state[pick])
                    currentChoice = choice;
            }
            this._languageChoices = choices;
            this._pickType = pick;
            const empty = paragraph('No matching languages.', 'bl-empty');
            empty.visible = false;
            content.add_child(empty);
            search = new St.Entry({
                style_class: 'bl-search',
                hint_text: 'Search languages…',
                accessible_name: 'Search languages',
                can_focus: true,
                x_expand: true,
            });
            search.set_primary_icon(new St.Icon({
                icon_name: 'edit-find-symbolic',
                icon_size: 16,
                style_class: 'bl-search-icon',
            }));
            const filter = () => {
                const query = search.get_text().trim().toLowerCase();
                let shown = 0;
                for (const item of choices) {
                    item.button.visible =
                        !query || item.name.toLowerCase().includes(query);
                    shown += item.button.visible;
                }
                empty.visible = !shown;
                if (this._scroll)
                    this._scroll.vadjustment.value = 0;
            };
            search.clutter_text.connect('text-changed', filter);
            search.clutter_text.connect('activate', () => {
                if (!search.get_text().trim())
                    return;
                const match = choices.find(item => item.button.visible);
                if (match)
                    choose(match.code);
            });
            this._languageSearch = search;
            focus = search;
        } else if (state.text) {
            const langs = state.languages;
            const source = langs[state.detected] ?? langs[state.source] ?? 'Detect';
            const from = languageButton(source, 'Translate from', () => this._draw('source'));
            const into = languageButton(langs[state.target], 'Translate into', () => this._draw('target'));
            if (restore === 'source')
                focus = from;
            if (restore === 'target')
                focus = into;
            top.add_child(from);
            top.add_child(new St.Icon({icon_name: 'go-next-symbolic', icon_size: 14}));
            top.add_child(into);
            top.add_child(new St.Widget({x_expand: true}));
            top.add_child(settings);
            const original = new St.BoxLayout({style_class: 'bl-row'});
            const long = [...state.text].length > 100 || state.text.split('\n').length > 3;
            let text = state.text;
            if (long && !state.expanded) {
                text = text.replace(/\s+/g, ' ');
                if ([...text].length > 85) {
                    text = [...text].slice(0, 85).join('').trimEnd();
                    const boundary = text.lastIndexOf(' ');
                    text = (boundary > 60 ? text.slice(0, boundary) : text) + '…';
                }
            }
            original.add_child(paragraph(text, 'bl-original'));
            if (long) {
                const toggle = button(state.expanded ? 'Collapse original' : 'Show full original', () => {
                    state.expanded = !state.expanded;
                    this._draw('', 'original');
                }, state.expanded ? 'pan-up-symbolic' : 'pan-down-symbolic');
                original.add_child(toggle);
                if (restore === 'original')
                    focus = toggle;
            }
            const code = state.detected || state.source;
            if (voiceAvailable && code && code !== 'auto') {
                original.add_child(button('Listen to original',
                    b => this._listen(b, state.text, code, true), 'audio-volume-high-symbolic'));
            }
            original.add_child(button('Copy original', b => this._copy(state.text, b), 'edit-copy-symbolic'));
            for (const child of controls(original))
                child.y_align = Clutter.ActorAlign.START;
            content.add_child(original);
            if (state.translation)
                content.add_child(paragraph(state.translation, 'bl-translation'));
            if (state.note)
                content.add_child(paragraph(state.note, 'bl-note'));
        } else {
            const busy = new St.BoxLayout({
                style_class: 'bl-busy',
                x_expand: true,
            });
            if (state.busy) {
                const spinner = new St.Icon({
                    icon_name: 'view-refresh-symbolic',
                    icon_size: 16,
                    style_class: 'bl-spinner',
                    y_align: Clutter.ActorAlign.CENTER,
                });
                if (St.Settings.get().enable_animations) {
                    const timeline = new Clutter.Timeline({duration: 900, repeat_count: -1});
                    timeline.connect('new-frame', () => {
                        const angle = timeline.get_progress() * 360;
                        spinner.set_rotation_angle(Clutter.RotateAxis.Z_AXIS, angle);
                    });
                    spinner.connect('destroy', () => timeline.stop());
                    timeline.start();
                }
                busy.add_child(spinner);
            }
            busy.add_child(paragraph(state.busy ?? 'Bellelangue', 'bl-heading'));
            top.add_child(busy);
            if (!state.busy)
                top.add_child(settings);
        }
        top.add_child(close);
        if (state.error && !pick) {
            const error = new St.BoxLayout({style_class: 'bl-error-box'});
            error.add_child(new St.Icon({
                icon_name: 'dialog-warning-symbolic',
                icon_size: 16,
                style_class: 'bl-error-icon',
                y_align: Clutter.ActorAlign.CENTER,
            }));
            error.add_child(paragraph(state.error, 'bl-error'));
            content.add_child(error);
        }
        if (!state.busy) {
            const scroll = this._scroll = scrollable(
                content, pick ? Math.max(80, limit - 44) : limit);
            if (search)
                sheet.add_child(search);
            sheet.add_child(scroll);
            for (const child of controls(content))
                child.connect('key-focus-in', () => ensureActorVisibleInScrollView(scroll, child));
            if (currentChoice) {
                GLib.timeout_add(GLib.PRIORITY_DEFAULT, 50, () => {
                    if (this._scroll === scroll && currentChoice.visible)
                        showActorInScroll(scroll, currentChoice);
                    return GLib.SOURCE_REMOVE;
                });
            }
        }
        if (!pick && state.translation) {
            const actions = new St.BoxLayout({style_class: 'bl-row'});
            this._copyButton = button('Copy translation',
                b => this._copy(state.translation, b), '', 'bl-primary');
            actions.add_child(this._copyButton);
            if (voiceAvailable)
                actions.add_child(button('Listen', b => this._listen(b, state.translation, state.target)));
            sheet.add_child(actions);
        } else if (!pick && state.error && state.text) {
            sheet.add_child(button('Try again', () => this._translate({
                text: state.text, target: state.target, source: state.source,
            })));
        }
        const [x, y, above] = this._anchor;
        const height = sheet.get_preferred_height(sheet.width)[1];
        const bottom = area.y + area.height - 10 * scale;
        const topY = y + height + 10 * scale <= bottom ? y + 10 * scale : (above ?? y) - height - 10 * scale;
        sheet.set_position(Math.round(Math.max(area.x + 10, Math.min(x, area.x + area.width - sheet.width - 10))),
            Math.round(Math.max(area.y + 10, Math.min(topY, bottom - height))));
        focus.grab_key_focus();
    }

    _focusLanguageChoice() {
        const choices = (this._languageChoices ?? []).filter(
            item => item.button.visible);
        const current = choices.find(
            item => item.code === this._state?.[this._pickType]);
        (current ?? choices[0])?.button.grab_key_focus();
    }

    _copy(text, widget) {
        clipboard().set_text(St.ClipboardType.CLIPBOARD, text);
        if (widget === this._copyButton)
            widget.label = 'Copied';
        else
            widget.child.icon_name = 'object-select-symbolic';
    }

    _listen(widget, text, language, original = false) {
        if (this._speaker) {
            const previous = this._speaker;
            this._stopProcess();
            previous.reset();
            if (previous.widget === widget)
                return;
        }
        const voice = {zh: 'cmn', nb: 'no'}[language] ?? language;
        const display = (label, icon) => {
            if (original)
                widget.child.icon_name = icon;
            else
                widget.label = label;
            widget.accessible_name = label;
        };
        const reset = () => display(original ? 'Listen to original' : 'Listen', 'audio-volume-high-symbolic');
        const failed = () => display('Voice unavailable', 'audio-volume-muted-symbolic');
        try {
            const task = this._task = Gio.Subprocess.new(['/usr/bin/espeak-ng', '-v', voice, '--stdin'],
                Gio.SubprocessFlags.STDIN_PIPE | Gio.SubprocessFlags.STDERR_SILENCE);
            this._speaker = {widget, reset};
            display('Stop', 'media-playback-stop-symbolic');
            task.communicate_utf8_async(text, null, (proc, result) => {
                if (task !== this._task)
                    return;
                this._task = null;
                this._speaker = null;
                try {
                    proc.communicate_utf8_finish(result);
                    if (proc.get_successful())
                        reset();
                    else
                        failed();
                } catch {
                    failed();
                }
            });
        } catch {
            this._stopProcess();
            failed();
        }
    }
}
