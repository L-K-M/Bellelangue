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

## Correctness and recovery

### Worker cancellation must include child processes

The Shell and desktop window terminate the Python worker on Stop or Esc, but
the worker's Tesseract, keyring and offline-inference children are not tied to
its lifetime. A slow offline request can keep using CPU after its popup closes,
until the child's own 75-second timeout.

Use a Linux parent-death signal for worker-owned subprocesses, with a race-safe
parent check. Do not use `preexec_fn` in the multi-threaded Settings process;
design runtime-setup lifetime separately. Test with a slow synthetic child:
terminate the worker and assert that the child exits promptly without affecting
unrelated processes.

### Provider-specific language capabilities

`bellelangue/config.py` validates against the common 37-language list for every
provider. DeepL supports only a subset and has regional targets such as
`EN-US`, `EN-GB` and `PT-BR`; LibreTranslate servers advertise their own
capabilities. Settings can therefore accept a direction that must fail remotely.

Introduce an explicit provider capability mapping, including DeepL source and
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

### Desktop length feedback

A paste over 4,000 currently launches a helper and may hit the 65,536-byte pipe
limit first. Show a quiet remaining count near Translate only near the limit,
with an accessible overage message. Match worker trimming, CRLF and Unicode
counting. Test 3,999 through 4,001 characters, emoji and edits back below the
limit without scanning a huge buffer on each keystroke.

### Package smoke checks should exercise the staged app

The DEB/RPM checks import `bellelangue.desktop` from the repository. They do not
prove that `scripts/install` staged a complete, importable application under
the package prefix. The RPM build also imports GTK/libadwaita Python modules in
`%check` without declaring the corresponding build requirements.

Add staged-tree import and launcher smoke tests, then verify clean build
dependencies in Fedora and Ubuntu build environments. Keep fixtures local and
avoid contacting real providers.

### Formalize the worker command-line contract

`data/bellelangue` safely validates arguments, but `bellelangue.worker.main`
assumes its caller supplies the image flag. Define the helper's argument
contract, return useful usage errors and keep stdin/stdout suitable for pipes.
This is low priority unless the helper becomes a supported CLI.

## Popup and desktop interaction

### Popup typography and narrow layouts

Keep the warm dark sheet and prominent answer. The translation header places
two language buttons, Settings and Close in one non-wrapping row. At large text
sizes measure the longest language pair with Settings and the speech controls
on a narrow work area. If clipped, let the pair wrap above actions and keep
focus order aligned. Compare high contrast, RTL and 200% scaling with long
translations. Verify at 320–408 px sheet widths as well as the normal layout.

### Preserve context while changing languages

Changing source or target replaces the popup with “Translating…” and drops the
previous translation, original expansion, scroll position and focus. This is
honest but feels like lost work on slow providers.

Prototype an inline busy row that dims the previous result and offers Stop.
Never present the old translation as if it belongs to the new target. Restore
focus to the control that initiated the change and keep the original available
for copying. Test success, failure, cancellation and a second language change
while the first request is still running.

### Make recovery actions contextual

Several popup errors already offer Try again or name the missing pack. Desktop
setup errors do not offer a Settings action, and a failed request can leave the
user unsure whether their input is safe.

Keep the original/typed input visible on failure. Offer Settings only for
setup-related errors and Try again only when retrying can help. Avoid turning
every provider failure into a red banner. Test missing packs, invalid consent,
offline providers, malformed model output and a failed retry.

### Search and recent language directions

Thirty-seven language entries are scrollable and arrow-navigable, but repeated
direction changes require a visual hunt. Prototype type-ahead or a search field
that preserves arrow navigation, Escape and focus restoration. A small Recent
group for directions used in the current session could reduce repetition.

Do not persist translation text or a cross-session history. Measure whether the
extra controls improve repeated direction changes before making them permanent.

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

### Label OCR originals and keep useful copy actions

For OCR results, consider a quiet “Recognised text” heading and preserve line
breaks when expanded. Do not add it to ordinary selections. Model dictionary
and idiom notes are selectable in the desktop window but not separately
copyable in the popup; add a note-copy action only if real use shows the main
Copy translation action is insufficient.

### Phrase rehearsal

Prototype a keyboard-accessible “Try from memory” action in the desktop result
menu that conceals the answer and lets Listen replay the original. Reveal in
place, keep focus, clear on edits and never retain history or resend text.
Validate demand before adding permanent controls.

## Performance

### Offline multi-line performance

In `inference.run` each line makes a separate `translate_batch` call. Benchmark
100 subtitle lines against grouping consecutive segments within the existing
eight-item batch budget. Keep line indices, blank lines and long sentence
boundaries through both pivot passes. Compare output and peak memory on real
packs before enabling.

### Offline model loading

Each popup request starts a new process and reloads SentencePiece plus one or
two CTranslate2 models. Pivot routes pay this twice. A bounded, idle-expiring
local worker could reuse models, but introduces memory, cancellation and
update-invalidation concerns.

First measure cold detection, model load and inference separately on real packs.
If a worker is justified, cap its memory and lifetime, invalidate it after pack
updates, and verify that closing the popup releases its models.

### Short-text detection latency

`offline.detect()` starts the private Python runtime and imports `wordfreq` for
every selection of up to 128 characters, with a five-second timeout. This can
dominate the most common single-word and short-phrase use case.

Measure cold detection before changing the architecture. A small in-memory
cache for identical short strings is lower risk than a persistent worker, but
must have no disk persistence and must not become a translation-history
feature. Revisit detection after the offline multi-line batching measurement.

### OCR language discovery

Each capture runs `tesseract --list-langs` before recognition, and Settings runs
it once when opened. This is minor compared with OCR itself. Avoid caching
across package installation or updates without an explicit refresh path.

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


## Offline multi-line performance

In inference.run each line makes a separate translate_batch call. Benchmark 100 subtitle lines against grouping consecutive segments within the existing eight-item batch budget. Keep line indices, blank lines and long sentence boundaries through both pivot passes. Compare output and peak memory on real packs before enabling.

## Desktop length feedback

A paste over 4,000 currently launches a helper and may hit the 65,536-byte pipe limit first. Show a quiet remaining count near Translate only near the limit, with an accessible overage message. Match worker trimming, CRLF and Unicode counting. Test 3,999 through 4,001 characters, emoji and edits back below the limit without scanning a huge buffer on each keystroke.

## Popup typography

Keep the warm dark sheet and prominent answer. At large text sizes measure the longest language pair with Settings and the speech controls on a narrow work area. If clipped, let the pair wrap above actions and keep focus order aligned. Compare high contrast, RTL and 200% scaling with long translations.

## Phrase rehearsal

Prototype a keyboard-accessible “Try from memory” action in the desktop result menu that conceals the answer and lets Listen replay the original. Reveal in place, keep focus, clear on edits and never retain history or resend text. Validate demand before adding permanent controls.

## OCR preferences

Saving unrelated settings rebuilds OCR choices from installed codes in sorted order. Test a temporarily missing pack and a saved fra+eng priority. Preserve priority and missing choices across unrelated saves, with a visible way to remove unavailable codes. Decide how to show priority before changing selection behavior.
