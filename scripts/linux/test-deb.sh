#!/bin/sh
# Install the .deb in a clean Ubuntu or Debian (as root, in a container) and try it:
#
#   scripts/linux/test-deb.sh path/to/guakaro_VERSION_all.deb [with-guake]
#
# With "with-guake" it installs the guake package of the distribution first, to check that the two
# coexist. It runs the simulations of scripts/ on a virtual display, with harmless commands.
set -eu
deb=$(readlink -f "${1:?usage: test-deb.sh FILE.deb [with-guake]}")
root=$(cd "$(dirname "$0")/../.." && pwd)
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -y -qq xvfb dbus-x11 procps coreutils >/dev/null
if [ "${2:-}" = with-guake ]; then
    apt-get install -y -qq guake >/dev/null
fi
apt-get install -y -qq "$deb" >/dev/null

echo "== guakaro --version"
guakaro --version 2>&1 | grep -E "Guake Terminal|VTE:" | head -2
test -x /usr/bin/guakaro-toggle
if [ "${2:-}" = with-guake ]; then
    echo "== guake (the one of the distribution) still works"
    guake --version 2>&1 | grep -m1 "Guake Terminal"
    # The images of containers leave out locales and manuals, so "missing" files are not ours
    if dpkg -V guake | grep -v "^missing"; then echo "FILES OF GUAKE CHANGED"; exit 1; fi
    echo "files of guake intact"
fi

echo "== simulations with the installed package"
work=$(mktemp -d)
mkdir -p "$work/home/.kube" "$work/config" "$work/data"
printf 'current-context: local-dev\n' > "$work/home/.kube/config"
cd "$work"
export SIM="$work" PYTHONPATH=/usr/lib/guakaro
for script in simulate_context.py simulate_running.py; do
    echo "-- $script"
    xvfb-run -a -s "-screen 0 1600x900x24" dbus-run-session -- python3 "$root/scripts/$script" 2>&1 \
        | grep -E "^(PASS|FAIL|RESULTADO)|Traceback|Error" | tee "$work/$script.out"
    grep -q "RESULTADO: todo bien" "$work/$script.out"
done
echo "== uninstall"
apt-get remove -y -qq guakaro >/dev/null
test ! -e /usr/bin/guakaro && test ! -e /usr/lib/guakaro/guake
if [ "${2:-}" = with-guake ]; then guake --version 2>&1 | grep -m1 "Guake Terminal"; fi
echo "DEB OK"
