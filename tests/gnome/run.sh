#!/usr/bin/env bash
# Run Bellelangue's headless GNOME Shell / GTK smoke drivers in the
# bellelangue-check:local container. Files are piped in because the Docker
# VM often cannot see the host checkout directly.
#
# Usage: tests/gnome/run.sh [all|smoke|desktop]
#
# Environment:
#   BELLELANGUE_GNOME_IMAGE    image to use (default bellelangue-check:local)
#   BELLELANGUE_DOCKER_BIN     docker binary (default docker)
#   BELLELANGUE_DOCKER_CONTEXT optional docker context (e.g. colima)
#   BELLELANGUE_GNOME_LOCK     lock file serializing shared Docker machines
#   MONITOR_SPEC               virtual monitor size (default 1600x1000)
#
# The whole container run is bounded by the drivers' own timeouts (about two
# minutes). On a machine with lockf(1) the run is serialized through the
# lock file; set BELLELANGUE_GNOME_LOCK to the shared lock path.
set -euo pipefail

HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
REPO=$(cd "$HERE/../.." && pwd)
SELECTOR=${1:-all}
case "$SELECTOR" in
  all) DRIVERS="smoke desktop" ;;
  smoke) DRIVERS="smoke" ;;
  desktop) DRIVERS="desktop" ;;
  *) echo "unknown driver set: $SELECTOR (expected all, smoke or desktop)" >&2; exit 2 ;;
esac

LOCK=${BELLELANGUE_GNOME_LOCK:-${TMPDIR:-/tmp}/bellelangue-gnome.lock}
if [ -z "${BELLELANGUE_LOCK_HELD:-}" ] && command -v lockf >/dev/null 2>&1; then
  exec lockf -k "$LOCK" env BELLELANGUE_LOCK_HELD=1 \
    BELLELANGUE_GNOME_LOCK="$LOCK" "$0" "$SELECTOR"
fi

IMAGE=${BELLELANGUE_GNOME_IMAGE:-bellelangue-check:local}
DOCKER_BIN=${BELLELANGUE_DOCKER_BIN:-docker}
MONITOR_SPEC=${MONITOR_SPEC:-1600x1000}
CONTEXT_ARGS=()
if [ -n "${BELLELANGUE_DOCKER_CONTEXT:-}" ]; then
  CONTEXT_ARGS=(--context "$BELLELANGUE_DOCKER_CONTEXT")
fi

STAGE=$(mktemp -d "${TMPDIR:-/tmp}/bellelangue-gnome.XXXXXX")
trap 'rm -rf "$STAGE"' EXIT
mkdir -p "$STAGE/ref" "$STAGE/check"

tar -C "$REPO" \
  --exclude=./.git --exclude=./.gnomecheck --exclude=./tmp.md \
  --exclude=./dist --exclude='__pycache__' --exclude='*.pyc' \
  --exclude=./.venv --exclude=./.pytest_cache \
  -cf - . | tar -C "$STAGE/ref" -xf -

cp "$HERE/container/inside.sh" "$HERE/container/session.sh" \
   "$HERE/container/fake-bellelangue.py" "$STAGE/check/"
cp -R "$HERE/drivers" "$STAGE/check/drivers"
chmod +x "$STAGE/check/inside.sh" "$STAGE/check/session.sh"
chmod a+rX "$STAGE"

CONTAINER_SETUP='
set -e
tar -x -C / --no-same-owner 2>/dev/null || true
mkdir -p /run/dbus
dbus-daemon --system --fork 2>/dev/null || true
python3 -m dbusmock --system --template logind >/dev/null 2>&1 &
for _ in $(seq 100); do
  busctl --system status org.freedesktop.login1 >/dev/null 2>&1 && break
  sleep 0.1
done
h=/home/tester
e=$h/.local/share/gnome-shell/extensions/bellelangue@lkmc.ch
mkdir -p "$e" "$h/.local/bin"
cp -r /ref/extension/. "$e"
glib-compile-schemas --strict "$e/schemas"
cp /check/fake-bellelangue.py "$h/.local/bin/bellelangue"
chmod 755 "$h/.local/bin/bellelangue"
chown -R tester:tester "$h" /ref /check
exec setpriv --reuid tester --regid tester --init-groups bash /check/inside.sh
'

echo "Running Bellelangue GNOME smoke ($DRIVERS) in $IMAGE ..."
COPYFILE_DISABLE=1 tar -c --no-xattrs -C "$STAGE" ref check \
  | "$DOCKER_BIN" ${CONTEXT_ARGS[@]+"${CONTEXT_ARGS[@]}"} run --rm -i \
      --name "bellelangue-gnome-$$" \
      --memory 1500m --cpus 2 \
      -e DRIVERS="$DRIVERS" \
      -e MONITOR_SPEC="$MONITOR_SPEC" \
      "$IMAGE" bash -c "$CONTAINER_SETUP"
