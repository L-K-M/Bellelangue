// End-to-end popup smoke test against a headless GNOME Shell.
// Runs outside Shell and drives the real extension over its Eval D-Bus API
// plus virtual keyboard events. Writes /tmp/result-smoke = pass|fail: ...
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';

const sleep = ms => new Promise(resolve => GLib.timeout_add_once(GLib.PRIORITY_DEFAULT, ms, resolve));

function evaluate(code) {
    const [ok, result] = Gio.DBus.session.call_sync(
        'org.gnome.Shell', '/org/gnome/Shell', 'org.gnome.Shell', 'Eval',
        new GLib.Variant('(s)', [`(() => {
            const {Clutter, GLib, St} = imports.gi;
            const B = globalThis.__bl = globalThis.__bl || {};
            B.seat = B.seat || global.stage.context.get_backend().get_default_seat();
            B.kb = B.kb || B.seat.create_virtual_device(Clutter.InputDeviceType.KEYBOARD_DEVICE);
            B.press = (...keys) => {
                const now = () => GLib.get_monotonic_time();
                keys.forEach(k => B.kb.notify_keyval(now(), k, Clutter.KeyState.PRESSED));
                keys.reverse().forEach(k => B.kb.notify_keyval(now(), k, Clutter.KeyState.RELEASED));
            };
            ${code}
        })()`]),
        null, Gio.DBusCallFlags.NONE, 15000, null).recursiveUnpack();
    if (!ok)
        throw new Error(`Shell Eval failed: ${result}`);
    return result ? JSON.parse(result) : undefined;
}

async function until(fn, what, tries = 400) {
    for (let i = 0; i < tries; i++) {
        const value = fn();
        if (value)
            return value;
        await sleep(25);
    }
    throw new Error(`timed out waiting for ${what}`);
}

async function clipboard() {
    evaluate(`globalThis.__bl.clip = null;
        St.Clipboard.get_default().get_text(St.ClipboardType.CLIPBOARD, (_c, t) => {
            globalThis.__bl.clip = t;
        });`);
    await until(() => evaluate(`return globalThis.__bl.clip;`), 'clipboard read');
    return evaluate(`return globalThis.__bl.clip;`);
}

function setClipboard(text) {
    evaluate(`St.Clipboard.get_default().set_text(St.ClipboardType.CLIPBOARD, ${JSON.stringify(text)});`);
}

function requestLogHas(fragment) {
    return evaluate(`
        try {
            const [ok, bytes] = GLib.file_get_contents('/tmp/fake-requests.log');
            return ok && new TextDecoder().decode(bytes).includes(${JSON.stringify(fragment)});
        } catch (e) { return false; }
    `);
}

function finish(ok, detail = '') {
    const value = ok ? 'pass' : `fail: ${detail}`;
    GLib.file_set_contents('/tmp/result-smoke', value);
    print(`SMOKE RESULT ${ok ? 'PASS' : 'FAIL'} ${detail}`);
}

async function main() {
    GLib.file_set_contents('/tmp/fake-mode', 'translate');
    try { GLib.unlink('/tmp/fake-requests.log'); } catch (e) { /* absent */ }

    const state = evaluate(`return Main.extensionManager.lookup('bellelangue@lkmc.ch')?.state;`);
    if (state !== 1)
        throw new Error(`extension not active (state=${state})`);

    // Open a translation result.
    evaluate(`const ext = globalThis.__bl.ext = Main.extensionManager.lookup('bellelangue@lkmc.ch').stateObj;
              ext._anchor = [520, 420];
              ext._translate({text: 'Bonjour les amis'});`);
    await until(() => evaluate(`return globalThis.__bl.ext._state?.translation ?? null;`), 'translation');
    await sleep(200);

    // Enter on the focused Copy button must activate it and copy the answer.
    setClipboard('before');
    evaluate(`globalThis.__bl.ext._copyButton.grab_key_focus();`);
    await sleep(80);
    evaluate(`globalThis.__bl.press(Clutter.KEY_Return);`);
    await until(async () => (await clipboard()) === 'red wine', 'clipboard copy');
    const copied = await clipboard();
    if (copied !== 'red wine')
        throw new Error(`Ctrl/Enter copy gave ${JSON.stringify(copied)}`);
    const copyLabel = evaluate(`return globalThis.__bl.ext._copyButton?.label ?? null;`);
    if (copyLabel !== 'Copied')
        throw new Error(`copy button did not acknowledge: ${copyLabel}`);

    // Target language picker: five languages, current one marked primary.
    evaluate(`globalThis.__bl.ext._draw('target');`);
    await sleep(200);
    const picker = evaluate(`
        const out = {buttons: 0, german: false, englishPrimary: false};
        const walk = a => {
            if (a instanceof St.Button) {
                out.buttons++;
                if (a.accessible_name === 'German') out.german = true;
                if (a.accessible_name === 'English' && a.has_style_class_name('bl-primary'))
                    out.englishPrimary = true;
            } else a.get_children().forEach(walk);
        };
        walk(globalThis.__bl.ext._popup);
        return out;
    `);
    if (picker.buttons !== 7 || !picker.german || !picker.englishPrimary)
        throw new Error(`picker structure wrong: ${JSON.stringify(picker)}`);

    // Choosing German with the keyboard sends target=de and re-translates.
    evaluate(`
        let german = null;
        const walk = a => { if (a instanceof St.Button) { if (a.accessible_name === 'German') german = a; }
                            else a.get_children().forEach(walk); };
        walk(globalThis.__bl.ext._popup);
        german.grab_key_focus();
        globalThis.__bl.press(Clutter.KEY_Return);
    `);
    await until(() => requestLogHas('"target": "de"'), 'de request');
    await until(() => evaluate(`return globalThis.__bl.ext._state?.translation ?? null;`), 'second translation');
    await sleep(150);

    // Error responses render a contextual Try again action.
    GLib.file_set_contents('/tmp/fake-mode', 'error');
    evaluate(`globalThis.__bl.ext._translate({text: 'ouch'});`);
    await until(() => evaluate(`return !!globalThis.__bl.ext._state?.error;`), 'error state');
    await sleep(150);
    const hasRetry = evaluate(`
        let found = false;
        const walk = a => { if (a instanceof St.Button) { if ((a.accessible_name || a.label) === 'Try again') found = true; }
                            else a.get_children().forEach(walk); };
        walk(globalThis.__bl.ext._popup);
        return found;
    `);
    if (!hasRetry)
        throw new Error('error state lacks Try again');
    GLib.file_set_contents('/tmp/fake-mode', 'translate');

    // Esc closes the popup through the GrabHelper.
    evaluate(`globalThis.__bl.press(Clutter.KEY_Escape);`);
    await until(() => evaluate(`return !globalThis.__bl.ext._popup;`), 'popup close');

    finish(true);
}

try {
    await main();
} catch (error) {
    finish(false, error.stack || String(error));
}
await sleep(100);
