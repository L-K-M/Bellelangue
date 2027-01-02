#!/bin/bash
# Runs as the ordinary tester user inside the container.
set -uo pipefail
export HOME=/home/tester
export XDG_RUNTIME_DIR=/tmp/run-tester
export XDG_CURRENT_DESKTOP=GNOME
export XDG_SESSION_TYPE=wayland
export WAYLAND_DISPLAY=wayland-test
export LIBGL_ALWAYS_SOFTWARE=1
export GSK_RENDERER=cairo
export GTK_A11Y=none
export LANG=C.UTF-8
export PYTHONPATH=/ref
export PYTHONUNBUFFERED=1
mkdir -p -m 700 "$XDG_RUNTIME_DIR"
cd /tmp
exec dbus-run-session -- bash /check/session.sh
