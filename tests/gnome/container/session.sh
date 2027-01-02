#!/bin/bash
# Starts a headless GNOME Shell, runs the selected drivers, and exits with
# non-zero status if any driver failed. Driver names arrive in $DRIVERS.
set -uo pipefail

DRIVERS=${DRIVERS:-"smoke desktop"}
MONITOR_SPEC=${MONITOR_SPEC:-1600x1000}

if [[ ! -f /check/disable-ext ]]; then
  gsettings set org.gnome.shell enabled-extensions "['bellelangue@lkmc.ch']"
fi
gsettings set org.gnome.shell welcome-dialog-last-shown-version 99.0 || true
gsettings set org.gnome.desktop.interface enable-animations false || true

gnome-shell --headless --wayland --no-x11 --unsafe-mode \
  --wayland-display=wayland-test --virtual-monitor "$MONITOR_SPEC" \
  >/tmp/shell.log 2>&1 &
SHELL_PID=$!

for _ in $(seq 300); do
  [ -S "$XDG_RUNTIME_DIR/wayland-test" ] && break
  sleep 0.1
done
for _ in $(seq 100); do
  gdbus call --session -d org.gnome.Shell -o /org/gnome/Shell \
    -m org.gnome.Shell.Eval '1' >/dev/null 2>&1 && break
  sleep 0.2
done
sleep 1

for name in $DRIVERS; do
  echo "== driver: $name =="
  rm -f "/tmp/result-$name"
  case "$name" in
    smoke)
      timeout 90 gjs -m /check/drivers/smoke.js >"/tmp/drv-$name.log" 2>&1
      rc=$?
      ;;
    desktop)
      timeout 90 python3 /check/drivers/desktop_smoke.py >"/tmp/drv-$name.log" 2>&1
      rc=$?
      ;;
    *)
      echo "unknown driver: $name"
      rc=2
      ;;
  esac
  cat "/tmp/drv-$name.log"
  echo "$rc" >"/tmp/rc-$name"
done

echo "== Shell JavaScript errors (if any) =="
# The logind dbusmock prints a Python TypeError into the Shell log on every
# start; it is harness noise, not extension JavaScript. Only surface JS/GJS
# failures and frames from this extension.
grep -nE "JS ERROR|Gjs-Critical|bellelangue@lkmc\.ch/extension\.js" /tmp/shell.log \
  | cut -c1-300 | head -30 || true

# Give Shell a moment to flush, then make sure it is gone.
kill "$SHELL_PID" 2>/dev/null || true
for _ in $(seq 30); do
  kill -0 "$SHELL_PID" 2>/dev/null || break
  sleep 0.1
done
kill -9 "$SHELL_PID" 2>/dev/null || true

failed=0
for name in $DRIVERS; do
  rc=$(cat "/tmp/rc-$name" 2>/dev/null || echo 1)
  result=$(cat "/tmp/result-$name" 2>/dev/null || echo "fail: no result file (driver crashed, rc=$rc)")
  if [[ "$rc" == 0 && "$result" == "pass" ]]; then
    echo "PASS $name"
  else
    echo "FAIL $name (rc=$rc): $result"
    failed=1
  fi
done
exit "$failed"
