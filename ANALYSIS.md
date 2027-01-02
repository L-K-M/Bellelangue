# Bellelangue follow-up work

Audit base: v0.1.2 (`7293bdd`). The product direction is a fast, quiet GNOME
translator: invoke a shortcut, verify the original and detected language, read
the answer, then copy or listen. Keep the existing burgundy-and-gold enamel
identity and native libadwaita behavior. Prefer stable layouts, clear recovery
and restrained feedback over additional ornament.

The three pre-existing pull requests about ambiguous short words, preserving
languages while browsing offline packs, and Ctrl+C in the language picker are
treated as settled and are not duplicated here.

## Completed in open pull requests

These are implemented but not merged:

- [#7](https://github.com/L-K-M/Bellelangue/pull/7): derive desktop language
  status only from the current response and reset copy confirmations.
- [#8](https://github.com/L-K-M/Bellelangue/pull/8): cancel offline runtime
  preparation by terminating its owned process group.
- [#9](https://github.com/L-K-M/Bellelangue/pull/9): make all Settings groups
  reachable with a vertical scroller.
- [#11](https://github.com/L-K-M/Bellelangue/pull/11): keep the popup and current
  translation visible when Settings cannot launch.
- [#13](https://github.com/L-K-M/Bellelangue/pull/13): reset popup copy
  confirmations and cancel stale feedback timers.
- [#4](https://github.com/L-K-M/Bellelangue/pull/4): declare the RPM's
  `python3-venv` dependency for offline engine setup.
- [#34](https://github.com/L-K-M/Bellelangue/pull/34): show an explicit Stop
  action in busy popups.
- [#35](https://github.com/L-K-M/Bellelangue/pull/35): bound and scroll long
  desktop translations, separate errors from notes, and reset copy feedback.

- [#10](https://github.com/L-K-M/Bellelangue/pull/10): join wrapped lines in captured text, using Tesseract's word positions.
- [#12](https://github.com/L-K-M/Bellelangue/pull/12): keep sentences whole around abbreviations and dates.
- [#15](https://github.com/L-K-M/Bellelangue/pull/15): stop Tesseract and the engine when the worker is killed.
- [#16](https://github.com/L-K-M/Bellelangue/pull/16): accept chat replies with reasoning, extra text or `null` notes.
- [#17](https://github.com/L-K-M/Bellelangue/pull/17): fewer false alarms in the secret filter.
- [#19](https://github.com/L-K-M/Bellelangue/pull/19): remove invisible formatting instead of refusing the text.
- [#27](https://github.com/L-K-M/Bellelangue/pull/27): run the tests on pull requests.
- [#29](https://github.com/L-K-M/Bellelangue/pull/29): keep the popup in place, dimmed, while it translates again.
- [#30](https://github.com/L-K-M/Bellelangue/pull/30): popup language list with type-ahead.
- [#31](https://github.com/L-K-M/Bellelangue/pull/31): swap languages and translate again at once in the window.
- [#32](https://github.com/L-K-M/Bellelangue/pull/32): open the popup's original in the window to correct it.
- [#33](https://github.com/L-K-M/Bellelangue/pull/33): remove language packs in Settings.
- [#37](https://github.com/L-K-M/Bellelangue/pull/37): lighter type for long translations, growing text field, character count.
- [#20](https://github.com/L-K-M/Bellelangue/pull/20): show a live 4,000-character
  counter, Clear and Swap in the desktop composer, distinguish errors from notes,
  offer Settings recovery, report loading state, and update copy/speech
  accessibility names.
- [#26](https://github.com/L-K-M/Bellelangue/pull/26): make the popup language
  picker searchable, keep keyboard focus on visible controls, add a check mark
  for the current language, add popup Swap for an existing translation, and
  quiet the button hierarchy.
- [#36](https://github.com/L-K-M/Bellelangue/pull/36): expand first-run offline
  packs, clarify immediate downloads versus Save, simplify offline provider
  copy, and guard delayed OCR and extension-status callbacks after disposal.
- [#38](https://github.com/L-K-M/Bellelangue/pull/38): write the offline runtime
  stamp atomically and make Python-venv, pip and import setup cancellable with
  phase progress.
- [#21](https://github.com/L-K-M/Bellelangue/pull/21): collapse keyboard
  shortcuts into an expander and keep the desktop translation above the fold.
- [#23](https://github.com/L-K-M/Bellelangue/pull/23): render desktop translations
  as readable body text and distinguish notes from provider errors.
- [#25](https://github.com/L-K-M/Bellelangue/pull/25): raise the desktop minimum
  width to avoid Adwaita overflow, reset copy feedback, and name icon-only
  controls.
- [#28](https://github.com/L-K-M/Bellelangue/pull/28): keep offline language
  packs visible with every provider and explain immediate downloads.
- [#39](https://github.com/L-K-M/Bellelangue/pull/39): use GNOME Shell theme
  classes for the popup, improve long-text typography, focus a named control,
  and reset copy feedback.
- [#41](https://github.com/L-K-M/Bellelangue/pull/41): skip the word-frequency
  subprocess for offline sentences outside its one-to-eight-word range.
- [#45](https://github.com/L-K-M/Bellelangue/pull/45): add a pinned search field,
  live language filtering, Enter selection, and Escape back-navigation to the
  Shell picker.
- [#14](https://github.com/L-K-M/Bellelangue/pull/14): require complete offline
  model/config/vocabulary files and repair partial packs with staged rollback.
- [#18](https://github.com/L-K-M/Bellelangue/pull/18): make the default shortcut
  modifier order match the documentation in wide and narrow GTK layouts.
- [#24](https://github.com/L-K-M/Bellelangue/pull/24): swap directions in the
  window and popup using an explicit or detected source language.
- [#40](https://github.com/L-K-M/Bellelangue/pull/40): add a native main menu,
  About dialog, scrolling shortcut reference, and Ctrl+Q.
- [#22](https://github.com/L-K-M/Bellelangue/pull/22): run offline runtime
  setup in cancellable phases, terminate the active child on Cancel, and write
  the readiness stamp only after every phase succeeds.
- [#43](https://github.com/L-K-M/Bellelangue/pull/43): add a live language
  filter, reduced-motion-aware busy icon, distinct error callout, and popup
  placement bound to the invocation monitor.
- [#49](https://github.com/L-K-M/Bellelangue/pull/49): give the desktop
  translator explicit composition hierarchy, swap, contextual Settings
  recovery, accessible copy/speech feedback, Escape cancel/close, extension
  status text, and a working `python3 -m bellelangue.desktop` entry point.
- [#51](https://github.com/L-K-M/Bellelangue/pull/51): run Python compilation
  and the unit tests on pull requests and `main` pushes. This duplicates #27;
  keep the more complete workflow.
- [#44](https://github.com/L-K-M/Bellelangue/pull/44): follow the desktop's light
  style in the popup, set long translations in regular weight and mark errors
  with a warning icon.
- [#47](https://github.com/L-K-M/Bellelangue/pull/47): stop the secret filter
  from rejecting long URLs, commit hashes, UUIDs, timestamps and long words.
- [#53](https://github.com/L-K-M/Bellelangue/pull/53): read screen captures in
  both polarities with confidence scoring, try sparse segmentation as a
  fallback and report doubtful readings.
- [#55](https://github.com/L-K-M/Bellelangue/pull/55): show names for 90 further
  Tesseract language packs in Settings.
- [#42](https://github.com/L-K-M/Bellelangue/pull/42): show the GNOME
  shortcut setup explanation whenever the Enable control is visible.
- [#46](https://github.com/L-K-M/Bellelangue/pull/46): stamp offline packs,
  offer verified updates, and preserve the previous pack across cancellation
  or interrupted replacement.
- [#48](https://github.com/L-K-M/Bellelangue/pull/48): serialize offline
  runtime preparation and pack installation with an interprocess lock.
- [#50](https://github.com/L-K-M/Bellelangue/pull/50): preserve an unsaved
  typed API key while correcting its endpoint; provider changes still clear it.
- [#52](https://github.com/L-K-M/Bellelangue/pull/52): show a live desktop
  input counter, warn near 4,000 characters, and disable translation over it.
- [#54](https://github.com/L-K-M/Bellelangue/pull/54): show a labeled Cancel
  action in busy popups and align the busy header.
- [#56](https://github.com/L-K-M/Bellelangue/pull/56): restore copy labels and
  icons in the desktop window and popup two seconds after use.

The nine pull requests of the GLM-5.4 review:

- [#58](https://github.com/L-K-M/Bellelangue/pull/58): rebuild the offline engine when the Python it was built with
  is gone or another version, count packs as installed while the engine is
  broken, and offer Repair offline engine in Settings.
- [#59](https://github.com/L-K-M/Bellelangue/pull/59): name the action for a failed translation (Open Settings, Try
  again or none) in a new `errors.py` and an `action` key of the worker; show
  it in popup and window; errors in the window get the error colour.
- [#60](https://github.com/L-K-M/Bellelangue/pull/60): read two or three columns of prose in a capture one after the
  other, from Tesseract's word boxes; rows that are table cells or labels stay
  whole.
- [#61](https://github.com/L-K-M/Bellelangue/pull/61): join the hard line breaks of a wrapped selection before
  translation; the original is returned as selected.
- [#63](https://github.com/L-K-M/Bellelangue/pull/63): show the shortcuts that are in force, follow changes while the
  window is open, say "Not set" for a removed binding, and spell them out in
  the README's order on narrow windows.
- [#65](https://github.com/L-K-M/Bellelangue/pull/65): refuse a translation from a language into itself before any
  request, with a neutral wording for a chosen pair.
- [#66](https://github.com/L-K-M/Bellelangue/pull/66): open the window as large as it was last closed (`window.json`).
- [#67](https://github.com/L-K-M/Bellelangue/pull/67): check the free space before the engine and before a pack
  download, and delete the leftovers of a cut-off download after a day.
- [#68](https://github.com/L-K-M/Bellelangue/pull/68): say "via English" in popup and window when an offline
  translation went through a pivot.

The three pull requests of the crux-alpha-free review:

- [#62](https://github.com/L-K-M/Bellelangue/pull/62): add the in-repository
  headless GNOME Shell/GTK smoke harness (`tests/gnome`): a locked, bounded
  runner, a fake launcher and assertion-bearing Shell and desktop drivers.
- [#64](https://github.com/L-K-M/Bellelangue/pull/64): send DeepL regional
  target codes (`en → EN-US`, `pt → PT-PT`) instead of deprecated bare target
  codes; source codes stay bare.
- [#69](https://github.com/L-K-M/Bellelangue/pull/69): classify provider HTTP
  failures (401/403, 402, 429, 5xx and other statuses) and include a bounded
  1–120 second `Retry-After` hint only for throttling/outages, without ever
  exposing response bodies or untrusted header text.

The three pull requests from the mimo-2-6-flash-free review:

- [#72](https://github.com/L-K-M/Bellelangue/pull/72): keep the popup request
  (and a captured image) on launcher failures and the 120 s timeout so Try again
  appears, remember the last language list, and render a text state without one
  as a static pair instead of crashing.
- [#73](https://github.com/L-K-M/Bellelangue/pull/73): keep the visible desktop
  translation when Settings are saved, by suppressing the input-driven reset
  while `configure` runs and refreshing only config-dependent parts.
- [#75](https://github.com/L-K-M/Bellelangue/pull/75): return the provider
  display name from the worker and show it as a quiet caption in the popup, so
  the user can see whether the text stayed on the device.

The pull requests from the nemotron-3-5-super-free review:

- [#57](https://github.com/L-K-M/Bellelangue/pull/57): batch offline translation
  segments across lines in `inference.run` within the eight-item batch budget,
  preserving blank lines, line order and segment order.
- [#70](https://github.com/L-K-M/Bellelangue/pull/70): keep the single most
  likely `langdetect` language (normalizing `no` -> `nb` and `zh-cn`/`zh-tw` ->
  `zh`) and name unsupported detected languages (`"This looks like
  <Language>..."`) instead of the generic unidentified-language error.
- [#71](https://github.com/L-K-M/Bellelangue/pull/71): look up `org.gnome.shell`
  via `Gio.SettingsSchemaSource.get_default().lookup` before `Gio.Settings.new`
  in `preferences.extension_status` (avoiding a Flatpak abort) and guard empty
  `GetExtensionInfo` replies during reload polling.
- [#74](https://github.com/L-K-M/Bellelangue/pull/74): add the 120-second
  translation timeout to the desktop window and validate parsed worker JSON
  (`parse_worker_state`) so malformed payloads or unknown `detected` codes never
  crash `display()`.
- [#76](https://github.com/L-K-M/Bellelangue/pull/76): distinguish socket
  timeouts (`TimeoutError`) in `model.send`, use an area-specific >4,000-char
  OCR message in `worker.process`, and send `bellelangue.__version__` in the
  Argos `User-Agent`.
- [#77](https://github.com/L-K-M/Bellelangue/pull/77): mark the current model in
  `ModelPicker` with a check icon and tooltip, generation-scope async catalog
  loads with `dispose()` guarding post-close callbacks, and debounce search
  filtering by 90 ms with Enter selection before or after the timer fires.

Some of these touch the same lines: #10 and #15, #17 and #19, #29 and #30,
#30 and #32, and #31 with #32 and #37. #20 overlaps #31, #35 and #37; #26
overlaps #30 and #31; and #38 overlaps #8. In each case keep the more complete
implementation and preserve tests or accessibility details from both sides.
In `ocr.recognize` from #10, also pass `run=process.run` from #15.

The seven pull requests from the 4.1-Flash review add overlaps to resolve
deliberately: #21, #23 and #25 all touch `desktop.py` and overlap #20, #31,
#35 and #37; #28 overlaps #36; #41 overlaps the offline-detection note below;
and #39 and #45 both touch the popup and overlap each other as well as #26,
#29, #30 and #32. Keep the more complete behaviour, preserve the explicit
accessible names and focus handling, and retain tests from each branch.

Additional overlaps: #14 belongs with #33 and the pack-installation locking
work; #18 and #40 touch `desktop.py` and overlap the desktop composer PRs;
#24 overlaps #20, #26 and #31. Preserve #14's vocabulary checks and rollback,
#18's rendered label order, #24's unresolved-detection guard, and #40's native
actions and narrow-dialog tests when choosing the more complete implementations.

The four follow-ups from the latest pass add more overlaps: #22 with #8 and
#38; #43 with #26, #29, #30, #32, #39 and #45; #49 with #20, #21, #23, #24,
#25, #31, #35, #37 and #40; and #51 with #27. Preserve #43's invocation-monitor
anchor and complete language filtering, #49's module worker command and
accessible copied/stop states, and #22's mocked cancellation tests when
choosing the stronger implementation.

The four pull requests from the MiniMax-M4 review add these overlaps: #44
changes the popup's colours, long-text typography and error row, so it overlaps
#39 and probably #26 and #43; #47 overlaps #17, since both reduce false alarms
in the secret filter (keep the stricter token rule, the Luhn check and the
tests from both); #53 overlaps #10 and #15 in `ocr.py` and `worker.py` and
answers the OCR polarity item under Performance; #55 touches only
`languages.py` and its test.

The seven swe-2-1 follow-ups add another overlap set. #42 overlaps #49's
extension-status work; #46 belongs with #14, #33 and the pack-version section
below; #48 belongs with #14, #22, #33, #38 and #46. #52 is a narrower
character-counter implementation than #20 and #37; whichever implementation is
chosen should retain live warning and over-limit disabling. #54 duplicates #34's busy Stop action,
while #56 duplicates copy-reset parts of #13, #35 and #39. #50 is mostly
independent but must be preserved through any Settings rewrites. Prefer the
more complete implementation in each cluster, while retaining #46's version
migration tests, #48's lock contention test, #52's rendered counter layout,
#54's explicit activation probe and #56's independent original/translation
timer handling.

The GLM-5.4 pull requests overlap as follows. #59 contains #58, #65 contains
#59 and #68 contains #65: merge them in that order or squash the chain. #59
overlaps #20, #23, #35, #43 and #49 on error recovery; #60 overlaps #10, #15
and #53 in `ocr.recognize`; #61 shares `worker.process` with #15; #63 overlaps
#18, #21, #40 and #49 on the shortcut rows; #66 shares the start of
`Window.__init__` with the desktop PRs and its minimum width with #25; #67
shares `offline.install` with #14, #22, #38, #46 and #48; #68 shares the
language row of the popup with #24, #26 and #31 and `translate_offline` with
#14 and #46. Whichever implementation is chosen, carry over `stale_runtime()`
and the file-based `installed()` of #58, `errors.py` and the `action` key of
#59, `layout.py` and the `tessedit_create_tsv=1` parameter of #60,
`extension_settings()` of #63, `monitor_size()` of #66 and the space check of
#67.

The crux-alpha-free pull requests have these overlaps: #62 is purely additive
test infrastructure and should remain beside whichever desktop/popup branches
win; its result-file protocol is also a useful pattern for later GTK tests.
#64 is the narrow bare-target-code subset of the provider-capability item
below; keep its `EN-US`/`PT-PT` defaults unless the wider work deliberately
changes them. #69 overlaps #59 only in the error-handling area: #69 owns the
HTTP message text and `Retry-After` parser, while #59 owns contextual recovery
actions. Preserve both when reconciling the desktop and popup PRs.

The mimo-2-6-flash-free pull requests overlap the popup and desktop clusters:
#72 shares the popup state handling of #29, #34, #43, #54 and #59 (keep its
request-preserving timeout/failure states and `retryImage` when reconciling);
#73 shares `desktop.py` `configure`/`changed` with #7, #20, #25, #31, #35, #37,
#49, #52, #56 and #59 (keep the visible result across Save); #75 adds an
`engine` key to the worker result and a caption under the popup answer, so
preserve it beside #59's `action` key, #68's “via English” note and the popup
theme classes of #39/#44. #29 and #43 already choose the monitor under the
invocation anchor, and #53 already retries sparse OCR with `--psm 11`, so those
two gaps need no separate work.

The nemotron-3-5-super-free pull requests overlap as follows. #57 is self-contained in `inference.run` and its tests. #70 overlaps #41 and #65 in `offline.py` (keep #70's unsupported-language wording and alias normalization beside #41's word-count gate and #65's same-language check; do not reintroduce a >=10% offline override, which caused more wrong-language translations on real `langdetect`). #71 touches `preferences.extension_status` and overlaps #49/#42 on extension-status handling (keep `_enable_extension_in_shell_settings`'s schema lookup and empty-`info` poll guards). #74 overlaps the desktop PRs (#7, #20, #35, #49, #59, #66, #73) in `desktop.py` (preserve `TRANSLATION_TIMEOUT_SECONDS`, `_timed_out`, and `parse_worker_state` across desktop rewrites). #76 touches `model.send` (`TimeoutError`), `offline.install` (`__version__` User-Agent), and `worker.process` (OCR >4,000-char wording, leaving `worker.main(image)` compatible with `data/bellelangue`): coordinate with #69 on `model.send` and with #59/#61/#67 on `offline.py`/`worker.py`. #77 overlaps #36 and #50 in `preferences.py`/`model_picker.py` (keep `_ModelList`/`_ModelItem` current-model marking, generation-scoped loads, `dispose()`, and 90 ms search debouncing with Enter selection before or after the timer fires).

## Correctness and recovery

### Provider-specific language capabilities

`bellelangue/config.py` validates against the common 37-language list for every
provider. DeepL supports only a subset and has regional targets such as
`EN-US`, `EN-GB` and `PT-BR`; LibreTranslate servers advertise their own
capabilities. Settings can therefore accept a direction that must fail remotely.

#64 settles the bare DeepL target-code part: English targets now send `EN-US`
and Portuguese targets send `PT-PT` (the variants the deprecated bare codes
historically implied), while source codes stay bare. What remains is the
supported-language subset mapping and an optional user choice of regional
variant rather than a hidden default.

Extend the provider capability mapping with those remaining DeepL source and
target variants. Preserve a valid saved choice when switching providers and
fall back to a supported default with an explanation when it is not valid. For
LibreTranslate, support optional capability discovery without requiring network
access to render Settings. Test every provider's offered codes against request
serialization and rejection of unsupported codes before saving.

### Preserve OCR language priority and missing choices

Saving unrelated settings rebuilds OCR choices from installed codes in sorted
order. Test a temporarily missing pack and a saved `fra+eng` priority. Preserve
priority and missing choices across unrelated saves, with a visible way to
remove unavailable codes. Decide how to show priority before changing selection
behavior.

### Package smoke checks should exercise the staged app

The DEB/RPM checks import `bellelangue.desktop` from the repository. They do not
prove that `scripts/install` staged a complete, importable application under
the package prefix. The RPM build also imports GTK/libadwaita Python modules in
`%check` without declaring the corresponding build requirements.

Add staged-tree import and launcher smoke tests, then verify clean build
dependencies in Fedora and Ubuntu build environments. Keep fixtures local and
avoid contacting real providers.

### Language detection outside the five offline languages

Implemented in #70 (`offline.py`, unit tests, and real `langdetect` probe in
the Ubuntu 26.04 container). `offline.detect()` uses
`langdetect.detect_langs()` with `DetectorFactory.seed = 0`, keeps the single
most likely language (normalizing `no` -> `nb` and `zh-cn`/`zh-tw` -> `zh`), and
`translate_offline()` names supported non-offline detections (`"This looks like
<Language>, which isn’t supported by your offline packs. Choose a source
language or change providers."`) while keeping the generic error for
unidentified or unlisted codes. (An earlier >=10% offline-override rule was
dropped after testing on real `langdetect` showed it misclassified `"Interdit de
fumer"` as German and caused net more wrong-language translations.) What
remains: reconcile with #41 (word-count gate) and #65 (same-language guard), and
test with real Argos packs + the optional `wordfreq` runtime on a live popup.
See #1 for ambiguous words.

### The empty-selection errors still name the documented shortcut

#63 shows the bindings that are in force in the window, follows changes and
says "Not set". The errors "Select text or press Super + Alt + Shift + T to
capture an area." in `worker.py` and in `extension.js` still name the
documented shortcut. Read the binding there too, or leave the shortcut out of
the sentence and point at the window. A Flatpak cannot see the schema of the
host extension and keeps the documented defaults; whether GNOME Settings lists
the shortcut of an extension was not checked, so the README also gives the
`gsettings` command.

### Formalize the worker command-line contract

`data/bellelangue` safely validates arguments, while `bellelangue.worker.main`
takes the boolean `image` flag from the launcher (`worker.main(sys.argv[1] ==
"--area")`). Define the helper's argument contract only if `worker.main` becomes
a supported CLI directly, without breaking `data/bellelangue`'s call signature.
This is low priority unless the helper becomes a supported CLI.

### Provider failures: implemented, live verification still missing

#69 implements this with curated 401/403, 402, 429, 5xx and other-status
messages for both translation and model discovery. `Retry-After` is accepted
only as a 1–120 second decimal delta and only shown for 429/503; response
bodies, arbitrary header text, credentials and endpoints never reach the
message. Unit tests cover every class and two loopback fixtures exercise the
real response/header path. No live provider was contacted, so a real 401,
429 or 5xx with an account remains a verification step, not an implementation
gap. The contextual recovery buttons are #59's responsibility, and #76 adds the
distinct `TimeoutError` message in `model.send` for hung models/servers.

### Mark the current model, generation-scope loads, and debounce catalog search

Implemented in #77 (`model_picker.py`, `preferences.py`, `tests/test_model_picker.py`,
and real GTK 4 headless container verification):

- `_ModelList` (`Gio.ListModel`) and `_ModelItem` (`GObject.Object`) carry
  `(name, current)`, render a check icon (`object-select-symbolic`) and
  `"<name> (current model)"` tooltip on the active model, float it first without
  duplicates, keep the typed Model ID intact when refresh fails or returns an
  empty catalog, and show explicit loading, empty-catalog, no-match and error
  states beside Refresh.
- Catalog requests are generation-scoped (`_request_id`), `closed()` always
  restores Refresh sensitivity, reopening while a request winds down shows
  `"Loading models…"` instead of stacking loads, and `dispose()` (called from
  `Preferences` `"closed"`) turns late idle callbacks into safe no-ops.
- Search filtering is debounced by 90 ms (`SEARCH_DEBOUNCE_MS = 90`) on
  `Gtk.SearchEntry`'s `"changed"` signal (not `"search-changed"`, which has
  GTK's own 150 ms delay), selects the match on Enter whether pressed before or
  after the 90 ms timer fires, and cancels pending timers on close,
  invalidation and disposal.

What remains:

- If cancelling model discovery must interrupt an in-flight blocking socket
  rather than discarding its result, move the HTTP request into an owned
  subprocess instead of a daemon thread.
- Reconcile #77 with #36 and #50 in `preferences.py`, and visually check popover
  row spacing in a real HiDPI/high-contrast session.

### Coordinate offline pack installation across app instances

Settings disables its page during a download, but two Bellelangue processes
can still prepare the runtime or download the same pack concurrently. The
final staging-directory rename can collide. Cancellation also cannot
interrupt runtime creation, pip, checksum verification or extraction.

Serialize installation per Bellelangue data directory with a lock that can be
cancelled while waiting. Recheck for an installed pack after acquiring the
lock, publish atomically without replacing a valid pack, and check
cancellation between preparation phases. Test concurrent installers,
cancellation during preparation and failed extraction. Keep partial models
invisible and preserve a working existing installation.

#48 implements the first half of this with a non-blocking `flock` around the
runtime and pack mutations, rejecting the second operation before network or
disk work. It does not queue or wait cancellably, and it was written
independently of #46's update-aware replacement. Merge those two deliberately:
acquire one lock around the whole update, recheck state inside it, preserve the
previous valid pack, and keep the cancellation-phase work from #22/#38.

### Version offline packs for verified updates

`PAIRS` contains versions and digests, but installations store no pack version,
so a valid older pack cannot be distinguished from the currently pinned one.
#14 repairs incomplete packs but does not solve updates. Persist the version and
digest only after atomic activation, offer Update when the pin changes, and
keep the old valid pack on download or activation failure. Coordinate this with
the installation lock and #33 removal. Test upgrade, cancellation, corrupt
metadata and two app instances.

#46 implements the version marker, migration baseline, Settings Update action,
backup replacement and deterministic synthetic tests. Before choosing it,
reconcile its replacement strategy with #14's completeness checks and #48's
interprocess lock, then verify one real pack update and one interrupted update
on a supported Linux system.

### Flatpak: the Shell settings schema may be missing

Implemented in #71 (`_enable_extension_in_shell_settings()` looks up
`org.gnome.shell` via `Gio.SettingsSchemaSource.get_default().lookup(..., True)`
before calling `Gio.Settings.new()`, and `extension_status()` also guards empty
`GetExtensionInfo` dicts during reload polling; verified with unit tests and
real PyGObject `Gio.SettingsSchemaSource` in the Ubuntu 26.04 container). What
remains: verify inside a real Flatpak sandbox on `org.gnome.Platform//50`
without the host extension installed, and reconcile with #42/#49.

### Flatpak: check that `secret-tool` exists in the runtime

`keys.py` runs `/usr/bin/secret-tool`; whether the binary is present in the
GNOME Platform runtime was not verified. If it is missing, saved keys fail in
the Flatpak. Check with `flatpak run --command=sh ch.lkmc.Bellelangue -c 'ls -l
/usr/bin/secret-tool'`. If it is absent, either add it to the manifest or switch
to `libsecret` through GObject Introspection, which would also let Settings
show a proper keyring state.

### The Enable button can appear without explanation

When the Shell does not know the extension, `extension_status(False)` returns
"Sign out and back in so GNOME can load the Bellelangue extension." as its
message, but `check_shell()` writes the description only when Enable was
clicked. The first run then shows a bare button (reproduced in the headless
container: `visible True`, `description ''`). Write `problem or message` into
the description. #49 adds extension status text; make sure this case is covered.

#42 implements exactly this first-run status change and #49 includes related
status text in a larger desktop rewrite. Verify the missing-extension state in
a real login after either lands, because the container harness normally enables
the extension during setup.

## Popup and desktop interaction

### Popup typography and narrow layouts

Keep the warm dark sheet and prominent answer. The translation header places
two language buttons, Settings and Close in one non-wrapping row. At large text
sizes measure the longest language pair with Settings and the speech controls
on a narrow work area. If clipped, let the pair wrap above actions and keep
focus order aligned. Compare high contrast, RTL and 200% scaling with long
translations. Verify at 320–408 px sheet widths as well as the normal layout.

### Offer a direction before requesting an unavailable route

Choosing an offline target can currently start work only to report a missing
pack after detection. Compute the required direct or two-hop route first and
offer the named packs and total download size. For a pivot route, state that
the intermediate English step can lose meaning. Keep this separate from
saving default languages and do not download without an explicit action.

A companion Swap languages action should be disabled while the source is
automatic or the reverse route is unavailable. Preserve the original, result
scroll position and focus on success or failure.

### Keep the desktop window in sync with external settings changes

The worker reloads `settings.json` for every request, but the open desktop
window updates its provider label and language menus only after its own
Settings Save. A second app instance or an external edit can leave the UI
describing a different provider from the one used for translation.

Watch the config file with `Gio.FileMonitor`, reload after writes settle, and
avoid replacing an in-progress edit. Test two windows, failed saves and a
temporarily invalid file. The worker should continue to fail safely rather
than sending text using partially updated settings.

### Make recovery actions contextual

#59 implements this with an `action` key in the result of the worker:
`errors.SettingsError` (provider, key, consent, missing pack, broken engine, a
recognition language, HTTP 401/403, text that may hold a secret) opens
Settings, `errors.ChoiceError` (another language or text is needed, also for a
language chosen equal to the target, #65) offers no button, and anything else
is worth Try again. The window gives errors the error colour and the matching
button. The input always stays visible on failure.

What remains:

- The same-language error after automatic detection carries no `detected`
  code, so the popup cannot show what was found in its language button or
  offer a swap. Return the detected code with that error and show it.
- Avoid turning every provider failure into a red banner in the window: only
  the message is coloured today, which is intended; keep it that way when
  #20, #23, #35, #43 and #49 are reconciled with #59.
- Test the three paths (Settings, retry, none) in a real session with missing
  packs, refused consent, a local server that is down, malformed model output
  and a failed retry. They were driven in the headless Shell with prepared
  states only.
- Launcher-level failures and the 120 s timeout now keep the request (and the
  capture image) in #72, so Try again is offered for them too, and a first
  request that failed before any language list renders a static pair instead of
  crashing. Keep that when reconciling with #29's dimmed state and #34/#54's
  stop controls.

### Where focus goes after a desktop translation

`display()` calls `self.input.grab_focus()` after every answer. That suits
typing the next phrase immediately, but a keyboard user who wants to copy the
result must Tab through the composer controls first, while the popup returns
focus to the control that initiated the change. #31 changes the desktop to
`(menu or self.input).grab_focus()`.

Decide deliberately: either keep input focus for fast retyping and make the
result actions reachable in one step (an explicit accelerator for Copy
translation), or return focus to the Translate button so Tab reaches the result
next. Test the whole path with the keyboard only, including errors and Listen.

### Select the popup answer for partial copy

The popup's original, translation and note are `St.Label`s, so only the main
Copy translation action can take text; copying one sentence means opening the
window or retyping. Make the translated label selectable (`clutter_text.editable`
and reactive) and let the arrow keys move the caret while it has focus instead
of `moveFocus` stealing them; keep Ctrl+C copying the full translation when
focus is elsewhere, and keep #75's engine caption outside the selectable label.
Test arrow keys, Tab order, Ctrl+C precedence, the search field, pick states and
Escape. This must land after #26/#30/#43/#45 settle the picker focus model.

### Small remains of #15, #29 and #37

- The keyring lookup (up to 45 s) still outlives a cancelled worker. Settings
  uses `keys.keyring` from threads, so only the worker may pass `process.run`.
- After a change of language, the popup focuses its sheet again. Return to the
  language button, and keep the original expanded if it was. Ctrl + C must go on
  working from there.
- The count in the window includes spaces at both ends, which the worker
  removes, and a very large paste is still measured on each change.

### Recent language directions

Type-ahead in the popup's language list is in #30. A small Recent group for
directions used in the current session could save more steps. Keep it in the
Shell's memory only and measure whether it helps before making it permanent.

### Visible stop and honest speech state

Slow remote or OCR work currently relies on Escape for cancellation. Expose a
visible Stop action that restores the previous result or original input without
implying success. For speech, distinguish starting, playing and voice
unavailable; eSpeak process success is not proof that audible output reached
the user. Do not add pulsing badges or decorative telemetry.

### OCR correction before sending

After recognition, allow correcting the original in the popup before
translation, especially when a remote provider is selected. OCR failures
currently discard the image/text context.

Provide “Edit recognised text” with the original prefilled and a clear statement
that only edited text will be sent. Keep the image in memory only. Test empty
recognition, over-limit text, cancellation, remote consent and a failed
translation after editing.

#32 covers correcting a word after the first translation, in the window. What
remains is editing before anything is sent, for remote providers.

### Label OCR originals and keep useful copy actions

For OCR results, consider a quiet “Recognised text” heading and preserve line
breaks when expanded. Do not add it to ordinary selections. Model dictionary
and idiom notes are selectable in the desktop window but not separately
copyable in the popup; add a note-copy action only if real use shows the main
Copy translation action is insufficient.

For long originals from any source, make the icon-only expansion toggle
discoverable with More/Less text or a tooltip while preserving focus and scroll.
The Shell speech failure state also needs an inline explanation and recovery,
not only a “Voice unavailable” button. Copy accessibility work is already open
in #13, #20 and #26; do not duplicate it.

### Copy action shortcuts without stealing text editing

The popup supports Ctrl+C for its translation, but copying the original or
starting speech still requires pointer movement or repeated Tab presses. Add
explicit shortcuts for Copy original and Listen, and document them with the
existing shortcut table. Leave Ctrl+C alone when focus is inside the language
search or another editable field, and keep normal TextView copy behavior in the
desktop window. Test the shortcuts in the popup, search entry and empty/error
states. #26 and #45 keep Ctrl+C local to the search field; the explicit
original-copy and listen shortcuts remain future work.

### Phrase rehearsal

Prototype a keyboard-accessible “Try from memory” action in the desktop result
menu that conceals the answer and lets Listen replay the original. Reveal in
place, keep focus, clear on edits and never retain history or resend text.
Validate demand before adding permanent controls.

### Add optional, explicitly private conveniences

- **Session-only recent directions:** reduce repeated visual hunting in the
  37-language list without persisting text or cross-session history. A search
  field is open in #26 and #45; after it lands, consider a session-only recent
  group while keeping arrows, Enter, Escape and focus restoration intact.
- **Offline readiness summary:** show whether the current direction is ready,
  which runtime and packs are installed, and what is missing. Distinguish
  installed from usable; avoid a permanent green status badge.
- **Result announcements:** use a polite live region for completion without
  reading private translation text unless requested. Verify with Orca.
- **Shortcut help:** link to GNOME's own keyboard settings rather than
  building a competing binding editor.
- **Opt-in history:** only consider this as a separate privacy decision. Keep
  the current no-history default, with explicit retention, delete-all and
  secret filtering if it is ever implemented.
- **Drop a text file on the window:** translate the contents of a dropped
  plain-text or Markdown file, capped by the existing 4,000-character limit,
  with the file name shown as a quiet hint and nothing written to disk. Treat
  it as a new input surface: check consent, the over-limit state and the
  OCR-free path first.
- **Live offline translation while typing:** with a warm helper (see Offline
  model loading), a short debounce could translate offline text as it is typed.
  Keep it offline-only (no hidden provider cost or consent change), cancel on
  edit, and never let it replace an explicit request.

### A second language instead of an error

Selecting English text with English as the target gives "Detected English.
Choose a different source or target language." Most people switch between two
languages, so add an optional setting "If the text is already in that language,
translate into …". Offline, apply it after `detect` and before `route`. DeepL,
LibreTranslate and chat models report the language only with the reply, so send
a second request if the detected language equals the target. Count that as part
of the same consent and show the new target in the popup.

### Capture the same area again

For subtitles, games and slides: a third shortcut that captures the last
rectangle again without drawing it. Keep the rectangle in the Shell's memory,
forget it when the monitors change, and let the popup open beside the area.

### Translate in place

After a capture, offer to cover each recognised paragraph with its translation
at the same position. #10 already reads the position of every line. Start with
one paragraph per label, the popup's colours, and Esc to remove all of them.

### Word by word

Click a word in the popup's original to see its meaning in the target language.
With chat models the existing note for single words does this. Offline, translate
the word alone and label the result as a guess.

### A short entrance for the popup

It appears and disappears at once. A fade with 4 px of movement over 120 ms
would match GNOME's own popups. `actor.ease` respects the setting for reduced
motion. Keep key presses working from the first frame.

### Translate the translator

No text in the popup, window or store entry can be translated. Use gettext in
Python and `initTranslations` in the extension, one domain for both, and install
the files in `scripts/install`. Worker errors are made in Python, so the popup
gets them translated. Start with the five offline languages. Language names can
come from iso-codes.

### Store page and window details

- Add screenshots to `data/ch.lkmc.Bellelangue.metainfo.xml`. GNOME Software
  shows none now. `docs/selection.png` and `docs/capture.png` can be used from a
  tagged address.
- Add a plain statement of when text leaves the device to the native About
  dialog from #40. Keep it read-only and native; do not turn it into a
  marketing page.
- The README shortcut table mixes popup shortcuts (Esc, Ctrl+C) and window
  shortcuts (Ctrl+Enter, Ctrl+,) without naming the surface; say which is which.

### Keep delight subordinate to the translation

Prefer a brief Copied acknowledgement to permanent label mutation, a compact
pronunciation card for single words, and a one-click missing-direction setup
flow. Do not add celebratory animation, decorative telemetry or marketing
copy to routine translation work.

### Additional findings from the swe-2-1 review

These items were not already covered above. They are smaller than the active
PR clusters but should be shovel-ready once those clusters settle.

- **Runtime installation deadlines.** Creating the venv, installing wheels and
  validating imports each have a fixed 180-second subprocess ceiling. Slow
  connections can therefore fail work that would eventually succeed. Use
  visible phases, a more generous overall deadline and retry/resume guidance;
  test a throttled fixture rather than only mocking success.
- **Classify OCR failures without leaking data.** Tesseract exits currently
  collapse into one message. Precheck traineddata availability and input format,
  then distinguish missing language data, unsupported combinations and invalid
  images; do not echo stderr or image-derived paths. Add synthetic fixtures for
  each recovery path.
- **OCR preprocessing beyond polarity.** #53 covers polarity/confidence, but
  contrast normalization, sharpening small text and choosing segmentation for
  lines versus paragraphs remain unmeasured. Evaluate dark-mode editor text,
  light documents, low contrast, small type and mixed UI captures before adding
  another pass; preserve image limits and in-memory handling.
- **Stranded saved keys.** Keys are scoped by provider and endpoint, but the UI
  only exposes the current destination. Add a small saved-keys manager or an
  explicit retention warning when leaving a keyed endpoint. Never display the
  secret itself; test provider, endpoint and custom-host transitions.
- **Portable executable discovery.** `/usr/bin/espeak-ng` and the launcher's
  `/usr/bin/python3` are Fedora/Ubuntu assumptions. Use `PATH` lookup where the
  execution context permits it and keep Flatpak host boundaries explicit. The
  separate `secret-tool` runtime question remains above.
- **Structured worker progress.** The one-shot JSON protocol cannot distinguish
  OCR, detection, model loading and provider network time. Version the protocol
  and add bounded progress events without weakening stdin/stdout pipe behavior
  or response validation. Keep cancellation compatible with #15.
- **Responsive desktop language row.** The source dropdown, direction control
  and target dropdown remain horizontal at narrow widths. Use the existing
  breakpoint to stack or compact them and test 320 px, 460 px, wide layouts and
  long language names together with whichever Swap implementation lands.
- **Explicit directional focus geometry.** The popup's nearest-center focus
  scoring depends on incidental x positions and a 2 px same-row threshold; Down
  from the target language can reach the copy-original icon instead of the
  primary action. After the picker PRs settle, replace or validate this against
  an explicit order/geometry model and drive every arrow direction in wrapped,
  search and error states.
- **Adaptive popup width.** Keep the compact sheet for short answers but let it
  grow within a bounded range (roughly 380–560 px) for long language names and
  translations, constrained by the invocation monitor's work area. Verify RTL,
  200% scaling and narrow displays rather than choosing width from CSS alone.
- **Streaming chat translations.** Complete-response waiting makes long remote
  translations feel slow. Consider streaming a temporary plaintext view while
  validating the final structured response, or a two-phase plain/structured
  protocol. Treat this as a protocol design task, not a cosmetic progress bar.
- **Safe provider test action.** Settings cannot verify key/model/endpoint
  until a real translation. Add an explicit test that sends a tiny harmless
  phrase only after consent and classifies authentication, missing model,
  quota, network and endpoint failures without exposing response bodies or
  secrets. Coordinate with the sanitized provider-error work above.
- **Offline single-word glosses.** A licensed, small local dictionary could add
  part of speech, gender/plural and one example for the five offline languages.
  Keep the popup a translator, label uncertain data, and audit license and
  installed size before committing data files.
- **Mixed-language selections.** Detect sentence boundaries and offer an
  explicit “translate the French sentences” choice rather than silently
  changing the meaning of the whole selection. Prototype only after measuring
  detector accuracy on mixed paragraphs.
- **Shortcut conflict guidance.** If Shell cannot grab a configured keybinding,
  name the failed shortcut and show precise troubleshooting or copyable
  `gsettings` guidance. Test with a deliberately conflicting binding; do not
  claim conflict detection that Shell cannot actually report.
- **Speech preferences.** Add rate, voice where available, and a Preview action
  in Settings rather than the fast translation path. Verify real audio output
  and keep process cancellation independent from translation cancellation.
- **Capture magnifier.** While drawing an OCR rectangle, magnify the pixels
  around the pointer for small text. Keep it transient, respect reduced motion
  and test fractional scaling.
- **Optional transliteration.** For scripts the user may not read, offer a
  transliteration beneath the translation without replacing the native-script
  answer. Use provider data where available and label offline transliteration
  as approximate.
- **Copy original plus translation.** Add a secondary action for support chats
  that copies two clearly labeled short lines. Do not make it the default Copy
  action or include OCR images/history.
- **Carry the enamel identity into the native window.** Do not paste the ornate
  icon into the UI. Reuse only its restrained deep-red accent, warm neutrals
  and brass focus/selection consistently, and consider simplified small icon
  variants. Validate against Adwaita light/dark and high-contrast themes.
- **Session-only restore.** If real use shows accidental popup loss is common,
  consider an explicitly explained in-memory restore of the current result,
  never written to disk and cleared on lock/logout. This is a privacy decision,
  not a hidden history feature.

## Findings from the GLM-5.4 review

Made on v0.1.2 with the real popup and window in a headless Shell 50.1, the
real French → English pack and Tesseract on rendered captures. What they led
to is in #58 to #68 above.

### Columns that are staggered defeat Tesseract before word boxes exist

#60 puts prose columns back into reading order from Tesseract's word boxes.
That works while the lines of both columns share a baseline, the common
layout. When the right column starts half a line lower, block mode mixes the
lines itself and returns fragments such as `q } . P` and `Taulen Hund inahe
dem`: #60 restores the order, not the words.

Cut the columns in the image before recognition. Binarise the prepared
greyscale page with Otsu's threshold and take `ink.getprojection()`: a run of
empty columns at least 0.8 line heights wide that crosses a whole block of
lines is a gutter, and rows that cross it, such as a heading, are blocks of
their own. Recognise each piece on its own and join pieces with an empty line.
Keep rows whole when a piece is narrower than about 18 characters: table
cells, the names of a chat log, a column of bullets. This costs one Tesseract
run per piece and only when a gutter exists. Measure on real two-column pages,
forms and split views first.

### Small wrong messages

Implemented in #76 (unit tests pass):

- Oversized OCR captures (>4,000 characters) now raise `"That area contains too
  much text. Capture an area with at most 4,000 characters."` while ordinary
  selections keep `"Select up to 4,000 characters."`.
- Socket timeouts (`TimeoutError`) in `model.send()` now raise `"Translation
  timed out waiting for the provider. Try less text or a smaller model."` (and
  `"Loading the model list timed out. Check the server and try again."` during
  discovery) instead of `"Couldn’t reach the provider..."`.
- `offline.install()` now sends `f"Bellelangue/{__version__} (...)"` in its
  `User-Agent` header instead of hardcoded `Bellelangue/0.1`.

What remains: reconcile #76 with #69 (`model.send`), #59/#61 (`worker.py`) and
#67 (`offline.py`), and verify live timeout / OCR / Argos requests.

### The desktop window has no timeout

Implemented in #74 (`TRANSLATION_TIMEOUT_SECONDS = 120`, `GLib.timeout_add_seconds`
cancelled in `stop()`, stale-process guard, plus `parse_worker_state()` to reject
non-dict JSON, non-string fields or unknown `detected` language codes; verified
with unit tests and real GTK 4 + headless GNOME Shell 50.1 container tests
against a hanging worker subprocess and a loopback HTTP server that accepts POST
and never responds). What remains: preserve `TRANSLATION_TIMEOUT_SECONDS`,
`_timed_out()`, and `parse_worker_state()` when reconciling desktop PRs (#7,
#20, #35, #49, #59, #66, #73), and test a real 120-second hang on desktop.

### Popup margins mix scaled and unscaled pixels

`_draw()` keeps the sheet `10 * scale` from the top and bottom of the work
area but a plain `10` from the left and right, so a 2× display shows 5 px at
the sides and 10 px above and below. Multiply the horizontal margins too. The
headless monitor cannot be scaled, so this needs a real HiDPI session.

## Performance

### Offline multi-line performance

Implemented in #57 (`inference.run` collects `(line_index, segment)` across all
lines and translates in batches of up to eight segments while preserving blank
lines, line order, and segment order; verified with mocked unit tests). What
remains before merging: benchmark 100 subtitle lines on real Argos packs
(including pivot passes) to compare translation output and peak memory against
origin/main.

### Offline model loading

Measured on an Apple silicon Mac with the real German → English pack and a warm
disk cache, for one short text: word-list detection 0.09 s, `langdetect`
0.15 s, engine start with translation 0.17 s. Two of three run for a short
selection, so process starts are most of the wait. Repeat this on Linux.

Each popup request starts a new process and reloads SentencePiece plus one or
two CTranslate2 models. Pivot routes pay this twice. A bounded, idle-expiring
local worker could reuse models, but introduces memory, cancellation and
update-invalidation concerns.

First measure cold detection, model load and inference separately on real packs.
If a worker is justified, cap its memory and lifetime, invalidate it after pack
updates, and verify that closing the popup releases its models.

### Short-text detection latency

Before #41, `offline.detect()` started the private Python runtime and imported
`wordfreq` for every selection of up to 128 characters, with a five-second
timeout. #41 limits that subprocess to one-to-eight-word selections, where the
frequency margin can actually decide; longer sentences go straight to the
in-process detector before the engine starts. The remaining single-word and
short-phrase path can still dominate the look-up.

Measure cold detection before changing the architecture. A small in-memory
cache for identical short strings is lower risk than a persistent worker, but
must have no disk persistence and must not become a translation-history
feature. Revisit detection after the offline multi-line batching measurement.

Correction: the worker is spawned per request (`data/bellelangue` →
`worker.main`) and exits after one answer, so an in-memory cache inside the
worker process never sees a second identical string. A cache only helps in a
long-lived helper (the same decision as model loading) or in the Shell/desktop
process, which does not run detection today. One combined detection and
translation engine process (measured below) is the more direct saving for
one-to-eight-word text.

Measured on 2026-01-02 through the real worker with the real French → English
pack, warm, on an Apple silicon Mac: 50 ms worker start, 205 ms for a short
selection with the source given, 300 ms with detection; of these the `--detect`
subprocess takes 105 ms and the engine subprocess 145 ms, the model itself
almost nothing. Running the short detection and the translation in one engine
process would save about 100 ms of the 300 on the common offline path. #41
removes the subprocess for everything longer than eight words; the saving is
left for one to eight words.

### OCR language discovery

Each capture runs `tesseract --list-langs` before recognition, and Settings runs
it once when opened. This is minor compared with OCR itself. Avoid caching
across package installation or updates without an explicit refresh path.

### OCR polarity and preprocessing cost

Implemented in #53: the capture and its inversion are read with Tesseract's TSV
output and the reading with the higher confidence-weighted word count wins. A
reading with a mean word confidence of 80 or more is accepted after one run, so
a clean capture costs the same as before; sparse segmentation is tried only
when block segmentation finds no confident word in either polarity. On
Tesseract 5.5.0 a word on a striped background changed from `ti` to `Word`, and
a doubtful reading now says so. What remains is upscaling: every small image is
still doubled, which costs time on noisy input.

The original note, kept for the measurements it asks for:

`worker.read_image()` chooses inversion from the mean brightness of the whole
capture. Mixed light/dark captures can therefore invert text into its
background. Upscaling every small image also increases work on noisy input.

Benchmark polarity detection and selective OCR retries on synthetic light,
dark and mixed captures. Compare accuracy and runtime before adding another
pass; never run multiple full-image OCR passes unconditionally. Preserve the
existing image limits and in-memory handling.

Upscaling was measured on 2026-01-02 and a size-dependent enlargement was
written and then dropped. The line height of the binarised page
(`ink.getprojection()`, median run of marked rows) was right within two pixels
for text of 11 to 34 px. Enlarging to about 28 px gave ×3 for 11 px text, ×2 up
to 27 px and nothing from 28 px, under an 8 megapixel ceiling. On an unloaded
container Tesseract 5.5.0 read the same text in the same 60 to 180 ms at every
size; only a three-line list gained, one artefact fewer at ×3. A line without
descenders measures a fifth shorter and gets one step more than it needs. The
1 to 5 s first runs seen under load did not depend on the size. Leave the
doubling until real captures show a gain; the only case that was never worse
is no enlargement from 28 px, which costs two lines.

### Theme work needs high-contrast and real-Shell verification

A simple replacement of the popup's fixed colors with St theme color names
was prototyped but not shipped. The available headless Shell kept rendering
the popup in a dark palette even when its panel and requested GTK theme were
light, so the experiment did not prove an improvement. #39 takes the stricter
route of reusing GNOME Shell's own popup, sheet and button classes. It rendered
light and dark popup surfaces and system-accent focus in the headless Shell;
the surrounding panel remained dark. A real GNOME session still needs to
compare #39 with the warm-dark alternative in high contrast, at 200% text
scaling, and with RTL text before selecting one direction. Do not infer theme
correctness from a successful CSS parse or from GTK alone.

Independent measurements of the current fixed dark palette found a lowest
primary-button contrast of 5.68:1 and original-text contrast of 9.89:1. Basic
dark-mode contrast is therefore strong; these numbers say nothing about light,
high-contrast or user-theme appearance.

One more measurement for this choice: in headless Shell 50.1 with
`org.gnome.desktop.interface` `color-scheme` set to `prefer-light`, the Shell's
own notification banner turns light while the popup stays dark, so the mismatch
is visible without a real session. `St.Theme` exposes no `theme_stylesheet` in
that Shell, so #44 reads `color-scheme` directly, which is the rule the Shell
uses for its own surfaces. #44's light palette was checked by calculation only
(white on `#973756` 6.2:1, `#8a5a00` on `#fcfcfc` 5.9:1, `#a51d2d` on
`#fcfcfc` 7.0:1, `#ffb4a1` on `#28272b` 8.3:1) and still needs the real-session
comparison described above.

## Verification still needed

- Render the changed Settings dialog and drive its scrollbar, focus traversal
  and lower OCR rows in a real GTK 4/libadwaita session.
- Drive the popup in a real Shell at normal and narrow widths, in light/dark and
  high contrast, at 200% text scaling and with long/RTL translations.
- Inject missing-launcher and speech failures in Shell and verify no JavaScript
  exceptions or stuck modal grabs.
- Benchmark offline detection, model load, inference and multi-line batching on
  real packs; no performance claim should come from mocks.
- Build RPM, DEB and Flatpak artifacts in their supported Linux environments and
  smoke-test the staged installations. The audit Mac has no GTK/GNOME Shell and
  no RPM, DEB or Flatpak build toolchain.
- Finish the residual PR checks: #24 at 380px, #40 with physical Ctrl+Q, Orca
  and external links, and #14 with full real-pack inference and Settings repair
  on supported distributions.

### Keep a headless smoke harness in the repository

#62 implements the base harness in `tests/gnome`: a reproducible Ubuntu 26.04
image, a locked and resource-bounded runner, a deterministic fake launcher,
and assertion-bearing Shell and GTK drivers. The Shell driver covers result
rendering, Enter/Ctrl+C copy, the target-language picker and a keyboard choice
that asserts `target: "de"`, error plus Try again, and Escape. The GTK driver
covers the first-run banner, composer state, result rendering, the
extension-status control, provider switching and invalid-Save validation.
Both pass through the committed runner in about 15 seconds in the shared
image. The remaining extensions from the original request are 320 px and
search/no-match coverage, composited-frame assertions, and the area-selector
drag (which the GLM notes below show cannot be driven by virtual pointer
events). Keep fixtures synthetic and local and keep the lock/limits.

What the GLM-5.4 harness met, so that the next one does not have to find it:

- The drag of GNOME 50's area selector (`SelectArea`, an `St.PanAction`) does
  not start from pointer events of a `Clutter.VirtualInputDevice`, so the
  shortcut → drag part of a capture cannot be driven. Call the same
  `Shell.Screenshot().screenshot_area(x, y, w, h, stream)` the extension calls
  and pipe the PNG into `bellelangue --area`; from the Shell,
  `GLib.file_set_contents(path, bytes.toArray())` writes it.
- A GTK app launched during a run keeps the application ID, and later starts of
  the real `desktop.main()` are forwarded to it. Drive the window by
  constructing `desktop.Window` in the process.
- Do not point the app at another `XDG_CONFIG_HOME`: the session's dconf
  service keeps its database under the real one and the app then never sees a
  `gsettings set`. Move `config.PATH` instead.
- In PyGObject on Python 3.14, `widget.selected = 1` stores a plain attribute
  and leaves the widget alone; call `set_selected()`.
- GTK 4.22 has no `Gdk.Display.get_monitor()` and no
  `Gdk.Monitor.get_workarea()`, and `Gdk.Monitor.get_geometry()` returns a
  `Gdk.Rectangle`. `Gtk.accelerator_parse()` returns three values there and
  two on older GTK.
- The libadwaita of the Ubuntu 26.04 image ignores `color-scheme`; force a
  style with `Adw.StyleManager.set_color_scheme()` for dark renders.
- A screenshot can show the frame before the last change. Take two, a step
  apart, before judging a change.
- In PyGObject, `GLib.timeout_add_seconds(interval, callback, *args)` takes the
  interval first and the callable second (not `(priority, interval, lambda)`).
- In GTK 4, `Gtk.StringObject` is a boxed type without a Python `__dict__` for
  arbitrary attributes; use a small `GObject.Object` item + `Gio.ListModel`
  subclass when rows need extra state (such as current-model marking in #77).
- `Gtk.SearchEntry` emits `"search-changed"` only after its own 150 ms delay
  and may skip programmatic edits before mapping; connect to `"changed"` when
  layering a custom debounce timer (#77).

The crux-alpha-free harness (#62) also established these details:

- Shell's `Eval` D-Bus reply is `(bs)`, not `(s)`, for `Gio` callers; JS
  `recursiveUnpack()` hides the difference. Python callers must use the right
  reply type.
- PyGObject on this image rejects the three-argument
  `GLib.timeout_add(PRIORITY, ms, callback)` form; use the interval-first
  two-argument form.
- Never wait for a worker with `GLib.usleep` inside a GTK callback: it blocks
  the main loop, delays `communicate_async` completion and makes a healthy
  request look hung. Poll with a timeout callback instead.
- Keyboard activation through the popup's `focus.emit('clicked', 1)` works in
  Shell 50's GJS, including the extra argument. Enter on the focused Copy
  button was verified against the real clipboard.
- `org.gnome.Shell.Extensions.EnableExtension` returns an out boolean, so the
  shared `.unpack()[0]` helper is valid; the installed-but-disabled path
  (state 6 → enable → state 1) was exercised successfully.
- In the language picker the choice buttons' accessible names are the bare
  language names ("German"), not the header buttons' "Translate into German".

### Headless verification performed on 2027-01-02

- The 54 baseline tests pass on the Mac and in the Ubuntu 26.04 GNOME image.
- The desktop branch passes 57 tests in that image, including three new GTK
  tests. A 558×552 render with a long synthetic translation shows the result
  scrollbar and keeps Translate plus Copy/Listen below it.
- The Shell extension loads and its language list renders in the headless
  session. The busy Stop control renders, but automated activation through
  Shell's eval API was not reliable; physical activation remains unverified.
- No full Argos pack download or inference run, paid provider, audio device,
  Orca session, native RPM, DEB or Flatpak installation was used. No device was
  installed or modified.
- PR #20 rendered the empty and translated desktop states at 558 px and 320 px,
  and exercised the 4,000/4,001-character boundary, Clear, Swap, error recovery
  and copy feedback in the headless container.
- PR #26 loaded the real extension, filtered the language picker, verified
  Down/Up focus movement, Enter selection, Escape, search-field Ctrl+C and copy
  accessibility names, and captured the translation and picker at 408 px.
- PR #36 rendered the first-run Settings dialog and verified that delayed OCR
  and extension-status callbacks do nothing after their owners close.
- PR #38 added three runtime tests, bringing that branch to 57 passing tests;
  one test cancels a real long-running child process, and another verifies that
  cancellation never writes the runtime readiness stamp.
- PRs #21, #23 and #25 rendered the desktop window at 558×552 and 340×420 in
  light and dark themes, including populated, error and narrow states; #25
  exercised copy-feedback reset and eliminated the Adwaita width warning.
- PR #28 rendered Settings with offline and remote providers and confirmed the
  Offline language packs section remains reachable in both.
- PR #39 rendered normal, long, error, language-list and copy states in light
  and dark Shell themes, verified light-theme system accent and named focus,
  and reset copy confirmation after 1.8 seconds.
- PR #41 added a regression test for the one-to-eight-word detector boundary;
  PR #45 drove the real extension search entry through a virtual keyboard,
  verified live filtering, Enter selection and Escape back-navigation, and
  confirmed Ctrl+C remains local to the search field.
- PR #14 passed 58 tests with synthetic repair/rollback fixtures. A bounded
  65,536-byte range request confirmed the required model, config and JSON
  vocabulary paths in the public French→English ZIP central directory; no full
  pack was installed.
- PR #18 passed 54 tests and rendered the documented Super + Alt modifier order
  at the default GTK width and at 380px.
- PR #24 passed 58 tests. Headless Shell verified swap visibility and an
  `en → fr` request; GTK verified the same request and a default-width render.
  Its 380px render remained blocked by the shared Docker queue. The broader
  smoke test logged only the excluded, pre-existing PR #3 Ctrl+C exception.
- PR #40 passed 54 tests and rendered the menu, icon-bearing About dialog and
  shortcut reference through their real actions. All menu labels/actions were
  inspected, and every shortcut row was reachable at 380px. Physical Ctrl+Q,
  Orca and external links remain unchecked.
- PR #22 passed 58 tests on the Mac. Mocked processes covered phase progress,
  successful setup, termination on cancellation, failure without a stamp and a
  timeout; no live PyPI/Argos transfer or GTK Cancel click was run.
- PR #43 loaded the real extension in headless GNOME Shell 50.1 and verified
  the translation, long-text, error, busy (reduced-motion and animated), picker,
  filtered, Enter-selection, Down-selection, no-match and Escape states. The
  current language was scrolled into view and the search field remained pinned.
  The container exposed one virtual monitor, so physical multi-monitor
  placement was not tested.
- PR #49 rendered empty, translated, error, Settings and 320 px narrow desktop
  states in GTK 4.22/libadwaita 1.9. It verified the `en → fr` swap state,
  Ctrl+W, Escape cancellation and close, and module entry through the fallback
  worker. A forced dark render was blocked because this headless container has
  no colour-scheme portal; real audio, providers and packs were not used.
- PR #51 ran the exact Python compile and 54-test commands locally and parsed
  the workflow YAML. GitHub Actions could not run from the PR because the
  workflow is not yet present on the base branch.
- The MiniMax-M4 review found that `Shell.Screenshot().screenshot()` returns a
  real 1600x1000 frame in the headless Shell when awaited as a promise; the
  synchronous call returns an empty stream. The real GTK window also maps on
  the headless Wayland display and can be captured the same way at 558x552.
  Both were used for PR #44 (dark and light popup, long, error, corner
  placement, live style switch), PR #53 (Tesseract 5.5.0 on rendered captures,
  64 tests in the container) and PR #55.
- The same review checked the popup's `* scale` arithmetic against Shell 50's
  own `screenshot.js` and `dash.js`: stage coordinates and actor sizes are in
  device pixels, so the arithmetic is correct. Setting `scale_factor = 2` on a
  1600x1000 virtual monitor does not change the monitor size and makes
  everything look twice as large; do not use it to judge HiDPI layouts.
- In Shell 50.1 `St.Spinner` and `ui/spinner.js` do not exist, and
  `St.DrawingArea` has no `repaint` property (use `queue_repaint()`).
- PR #42 passed 54 tests, compiled the Python package and drove the GTK app
  plus Shell popup in the disposable GNOME container. The exact missing-
  extension first-login state remains unverified because the harness enables
  the extension during setup.
- PR #46 passed 59 tests, including deterministic current/outdated/missing
  version, replacement, cancellation and interrupted-replacement fixtures. It
  did not download a real 66–151 MB Argos pack or render the changed Settings
  row in GTK.
- PR #48 passed 55 tests, including kernel file-lock contention proving that
  downloads and runtime subprocesses are not started and that the lock can be
  reacquired. It did not run two real concurrent GUI downloads.
- PR #50 instantiated the real Preferences dialog in headless GTK: editing the
  endpoint preserved a typed secret and switching providers cleared it. No real
  provider account or key submission was used.
- PR #52 probed hidden/normal/warning/error counter states and Translate
  sensitivity at 1, 3,599, 3,600, 4,000 and 4,001 characters, then rendered
  the desktop window in GNOME and fixed counter wrapping. Screen-reader
  announcement behavior was not verified.
- PR #54 rendered the busy Shell popup, verified labeled Cancel and Close
  controls, activated Cancel through Shell eval and confirmed closure. It did
  not cancel a real large OCR/model workload.
- PR #56 verified immediate and restored copy feedback after 2.3 seconds in
  both the real GTK window and the real Shell popup. Rapid copy/redraw
  permutations on a physical multi-monitor desktop remain untested.

- PR #62 ran its committed Shell and GTK drivers through the shared lock in
  about 15 seconds; both passed and the 54 baseline unit tests were unchanged.
  The Shell driver verified Enter-copy against the real clipboard, the picker
  highlight and a keyboard choice that sent `target: "de"`, error plus Try
  again, and Escape. Captures during the review showed an unclipped 408×223
  result and 408×280 picker. A separate throwaway driver also verified valid
  offline Save, OCR persistence and the all-OCR-languages-off warning. A fresh
  image build, real packs/providers, audio, Orca, HiDPI and package installs
  were not used.
- PR #64 passed 55 unit tests and checked DeepL's current reference and client
  behavior for the source-versus-target code rules. No live DeepL request or
  key was used.
- PR #69 passed 62 unit tests, including real loopback 429/401 responses for
  `Retry-After` and body-free error wording. No live provider, rate limit or
  outage was contacted.
- PR #72 drove the real extension in the headless Shell with a stub launcher:
  a normal translation and Ctrl+C, a worker-style error with Try again, a 1 s
  timeout on a first request (no language list: static pair, no crash) and after
  a successful response (language buttons kept), a successful retry in every
  case, an injected `retryImage` state, and Escape. The 54 baseline tests were
  unchanged. The real 120 s timeout, a real area drag and multi-monitor layout
  were not tested.
- PR #73 added three GTK tests in `tests/test_desktop_window.py` (skipped
  without GTK or a display): 57 tests pass in the container image, and on the
  Mac 3 are skipped; a popup smoke check passed. A full Settings dialog Save
  click and rendering were not exercised.
- PR #75 checked the caption in the headless popup with a stub response: the
  translation and "Offline language packs" render below the original; 55 unit
  tests pass. Real providers, real offline inference and light or
  high-contrast rendering were not tested.
- PR #57 passed 60 mocked unit tests on macOS (including 6 new multi-line
  batching tests in `tests/test_offline.py`). Real Argos Translate packs,
  100-line subtitle benchmarking and peak memory on pivot passes were not
  measured.
- PR #70 passed 61 unit tests on macOS and in the Ubuntu 26.04 container, plus
  real `langdetect` probes confirming `"Interdit de fumer"` detects `nl` and
  refuses as `"This looks like Dutch..."`, `"No smoking"` names Lithuanian, and
  Dutch/Danish/Japanese/Russian phrases name their unsupported language without
  overriding the top language. Full offline translation with downloaded Argos
  packs and `wordfreq` was not tested.
- PR #71 passed 62 unit tests on macOS and in the Ubuntu 26.04 container (8 new
  `tests/test_preferences.py` tests) and verified real PyGObject
  `Gio.SettingsSchemaSource.get_default().lookup("org.gnome.shell", True)`,
  missing-schema lookup returning `None`, and `_enable_extension_in_shell_settings()`.
  An actual Flatpak sandbox on `org.gnome.Platform//50` without the host
  extension was not tested.
- PR #74 passed 61 unit tests on macOS and in the headless GNOME Shell 50.1
  Wayland container (7 new `tests/test_desktop.py` tests), plus an end-to-end
  GTK 4 / libadwaita run verifying a hanging worker subprocess triggers the
  desktop timeout and restores controls, manual Stop clears the timer, a real
  loopback hanging HTTP server finishes cleanly within the desktop timeout, and
  malformed worker JSON / unknown `detected` codes pass through `completed()`
  and `display()` without error. A full 120-second live remote hang was not
  tested.
- PR #76 passed 57 unit tests on macOS and in the Ubuntu 26.04 container (3 new
  tests covering `TimeoutError` vs `ConnectionRefusedError` for
  translation/discovery, oversized OCR vs selection error messages, and
  `bellelangue.__version__` in the Argos User-Agent), and verified the staged
  real `data/bellelangue` launcher with empty `XDG_CONFIG_HOME` and
  `XDG_DATA_HOME` piping `{"text":"Bonjour","source":"fr"}` to `--selection`
  and printing valid JSON. Live remote timeouts, >4,000-character Tesseract
  captures and real Argos downloads were not tested.
- PR #77 passed 58 unit tests on macOS and in the headless GNOME Shell 50.1
  Wayland container (including `tests/test_model_picker.py`), plus real GTK 4 /
  libadwaita tests verifying `_ModelList`/`_ModelItem` over 4,096 entries,
  check-icon/tooltip binding via `setup_item`/`bind_item`, 90 ms `GLib.timeout_add`
  debounce coalescing rapid edits, Enter selection both before and **after** the
  90 ms debounce timer has fired, close cancelling pending timers, and
  `Preferences` dialog `picker.dispose()` guarding late callbacks. Live
  remote/local model-catalog HTTP requests and HiDPI visual popover inspection
  were not tested.

- The GLM-5.4 pull requests (#58, #59, #60, #61, #63, #65 to #68) ran their
  unit tests on the Mac and in this image. Popup and window states were driven
  and captured; the real worker ran with the real French → English pack for
  #58, #61 and #68; Tesseract 5.5.0 read 19 rendered captures for #60. The drag
  of the area selector, real HiDPI and multi-monitor sessions, Flatpak and
  network providers remain unchecked.

## Additional notes from the crux-alpha-free review

No feature gap survived this pass beyond the items already listed above; the
visual polish areas are covered by the open popup/desktop PRs. Two small
behaviours are worth verifying after those PRs settle rather than fixing in
isolation:

- The desktop composer enables Translate for whitespace-only input because it
  checks character count, then the worker rejects it. If #20/#52 do not already
  cover this, base sensitivity on the stripped length.
- The Settings gear and Ctrl+, silently do nothing while a translation is
  pending. If #49 keeps that guard, explain it or let Settings open without
  disturbing the request.

Investigated and confirmed **not** bugs, to avoid re-investigation:
`scripts/update-version` is only the spec/AppStream half of the external
`lkm-release` flow, which owns Python and README versions; `http://localhost`
is intentionally rejected in favour of 127.0.0.1; the worker's 65,536-byte
text cap still exceeds the worst-case escaped JSON for 4,000 characters and
its 32 MiB image cap matches the extension; `offline.unpack` is protected by
both an exact-name allow-list and the pinned whole-archive checksum; and the
release/signing scripts already verify the pinned key and signed indexes; the
popup's `_listen` switch kills the previous eSpeak process through
`_stopProcess` and stale callbacks bail out on `task !== this._task`, so there
is no overlapping-audio bug; and `Adw.ApplicationWindow.get_visible_dialog()`
exists since libadwaita 1.5, so the desktop guard is safe.

## Smaller items from the MiniMax-M4 review

- **Shortcuts cannot be rebound in a UI.** The extension has no `prefs.js`, so
  `gnome-extensions prefs` shows nothing and GNOME Settings does not list
  extension bindings. Either add a minimal `prefs.js` with the two keys or
  document the `gsettings` commands in the README. Showing the real shortcuts
  in the window, described above, is the other half of this.
- **Offline engine wheels are not pinned.** Packs are checksum-pinned, but
  `prepare_runtime()` installs three PyPI packages by version only. Use
  `--require-hashes` with a lock file.
- **`inference.run()` always uses four CTranslate2 threads.** Use
  `min(8, os.cpu_count() or 1)` after measuring on a small machine.
- **New Tesseract packs still show their code.** #55 names 90 packs; generate
  the table from iso-codes at build time if it needs to keep growing.
