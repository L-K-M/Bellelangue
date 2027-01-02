# Headless GNOME smoke tests

The Python unit tests cannot start GTK or GNOME Shell. This directory runs the
real Shell extension and the real GTK window inside a disposable,
headless [GNOME OS-style] container built from `Dockerfile` (Ubuntu 26.04,
GNOME Shell 50, GTK 4, libadwaita).

It is a **smoke** harness, not a replacement for a real desktop session:
it catches startup-order errors, broken D-Bus/keyboard wiring, focus and
clipboard regressions and Settings dialog crashes without touching a user
machine.

## Run

```sh
# One-time image build (only if bellelangue-check:local is missing):
docker build -t bellelangue-check:local tests/gnome

# Everything:
tests/gnome/run.sh

# Just the Shell popup or just the GTK window:
tests/gnome/run.sh smoke
tests/gnome/run.sh desktop
```

On the shared Mac with the colima Docker context and the shared lock:

```sh
BELLELANGUE_DOCKER_CONTEXT=colima \
BELLELANGUE_GNOME_LOCK=/Volumes/lexar-2tb-2026/Scratch/tmp/bellelangue-gnome.lock \
TMPDIR=/Volumes/lexar-2tb-2026/Scratch/tmp \
  tests/gnome/run.sh
```

`run.sh` pipes the checkout into the container (the Docker VM often cannot
see the host disk), installs the extension into the tester profile, compiles
its schema and puts a deterministic fake `bellelangue` launcher on
`~tester/.local/bin`. The fake returns a fixed translation and records
requests, so no provider, key, pack or network is needed.

Each driver writes `/tmp/result-<name>` (`pass` or `fail: …`). The container
exits non-zero if any driver fails. Runs are deliberately small
(`--memory 1500m --cpus 2`, virtual monitor 1600x1000, software rendering)
and each driver has a 90 s timeout; keep a full run under about two minutes
and serialize shared Docker machines with `BELLELANGUE_GNOME_LOCK`.

## Drivers

- `drivers/smoke.js` — drives the extension over the `org.gnome.Shell.Eval`
  D-Bus API and a virtual keyboard: opens a result, activates Copy with
  Enter and checks the clipboard, opens the target-language picker, checks
  the current-language highlight, chooses German with the keyboard and
  asserts the request carried `target: "de"`, renders an error with Try again,
  then closes with Escape.
- `drivers/desktop_smoke.py` — creates the real `Adw.ApplicationWindow` and
  `Preferences` dialog: first-run banner, composer sensitivity, result
  rendering, the extension-status Enable control, and invalid-Save validation.

## What is deliberately not tested here

Real Argos pack downloads/inference, paid providers, audio output, Orca,
HiDPI/physical monitors, and native package installation. Those still need a
real GNOME session or the package-build CI described in `docs/publishing.md`.

[GNOME OS-style]: https://os.gnome.org/
