# Bellelangue follow-up ideas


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
