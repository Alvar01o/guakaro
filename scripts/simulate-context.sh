#!/bin/sh
# Try the context bar with invented data and without network: a fake HOME with a kubeconfig, a fake
# AWS profile and a fake ssh, in a private D-Bus session and a network namespace with no network.
# It needs a display. Nothing of the real user is read.
set -eu
repo=$(cd "$(dirname "$0")/.." && pwd)
sim=$(mktemp -d)
trap 'rm -rf "$sim"' EXIT
mkdir -p "$sim/home/.kube" "$sim/config" "$sim/data"
printf 'current-context: local-dev\nusers:\n- name: x\n  user:\n    token: FAKE-TOKEN\n' > "$sim/home/.kube/config"
cd "$sim"
SIM="$sim" PYTHONPATH="$repo" exec unshare -rn dbus-run-session -- \
    "${PYTHON:-python3}" "$repo/scripts/simulate_context.py"
