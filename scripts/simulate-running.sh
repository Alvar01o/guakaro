#!/bin/sh
# Try the strip of the running command with harmless commands (seq and sleep), in a private D-Bus
# session and a network namespace with no network. It needs a display. Nothing of the user is read.
set -eu
repo=$(cd "$(dirname "$0")/.." && pwd)
sim=$(mktemp -d)
trap 'rm -rf "$sim"' EXIT
mkdir -p "$sim/home" "$sim/config" "$sim/data"
cd "$sim"
SIM="$sim" PYTHONPATH="$repo" exec unshare -rn dbus-run-session -- \
    "${PYTHON:-python3}" "$repo/scripts/simulate_running.py"
