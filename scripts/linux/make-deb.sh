#!/bin/sh
# Build the .deb of Guakaro for Ubuntu and Debian.
#
#   scripts/linux/make-deb.sh VERSION [OUTPUT_FOLDER]
#
# It needs python3-pip, gettext, libglib2.0-bin, make and dpkg-dev (see docs/linux.md). The package
# only has Python code, so the same file installs on every supported release. It does not touch
# anything outside of a temporary folder and OUTPUT_FOLDER (./dist by default).
set -eu

version=${1:?usage: make-deb.sh VERSION [OUTPUT_FOLDER]}
output=${2:-dist}
root=$(cd "$(dirname "$0")/../.." && pwd)
mkdir -p "$output"
output=$(cd "$output" && pwd)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT

# A copy, so that the build does not leave files in the repository
mkdir "$work/src"
(cd "$root" && tar --exclude=.git --exclude=.venv --exclude=dist --exclude=build \
    --exclude='*.egg-info' --exclude=__pycache__ -cf - .) | tar -xf - -C "$work/src"
cd "$work/src"
pkg="$work/pkg"
prefix=/usr
share=$prefix/share/guakaro

make generate-desktop generate-mo compile-glib-schemas-dev >/dev/null

# The paths of an installed package are absolute, like `make install` does
sed -e "s|{{ LOCALE_DIR }}|\"$prefix/share/locale\"|g" \
    -e "s|{{ IMAGE_DIR }}|\"$share/pixmaps\"|g" \
    -e "s|{{ GLADE_DIR }}|\"$share\"|g" \
    -e "s|{{ GUAKE_THEME_DIR }}|\"$share/theme\"|g" \
    -e "s|{{ SCHEMA_DIR }}|\"$share/schemas\"|g" \
    -e "s|{{ LOGIN_DESTOP_PATH }}|\"$share\"|g" \
    -e "s|{{ AUTOSTART_FOLDER }}|\"~/.config/autostart\"|g" \
    guake/paths.py.in > guake/paths.py

make install-schemas install-locale DESTDIR="$pkg" PREFIX="$prefix" >/dev/null
SETUPTOOLS_SCM_PRETEND_VERSION="$version" python3 -m pip install . --root "$pkg" \
    --prefix="$prefix" --no-deps --no-compile --quiet

# The Python package is still called "guake", like the one of Guake. So that the two can be
# installed together, it goes in a folder of its own, and the commands add that folder to the path
lib="$pkg/usr/lib/guakaro"
mkdir -p "$lib"
for site in "$pkg"/usr/lib/python3*/site-packages "$pkg"/usr/lib/python3/dist-packages \
    "$pkg"/usr/local/lib/python3*/dist-packages; do
    [ -d "$site" ] || continue
    cp -a "$site"/. "$lib/"
    rm -rf "$site"
done
rm -rf "$pkg"/usr/lib/python3.* "$pkg/usr/lib/python3" "$pkg/usr/local" "$pkg/usr/bin"
mkdir -p "$pkg/usr/bin"
cat > "$pkg/usr/bin/guakaro" <<'COMMAND'
#!/usr/bin/python3
import sys

sys.path.insert(0, "/usr/lib/guakaro")
from guake.main import exec_main

if __name__ == "__main__":
    sys.exit(exec_main())
COMMAND
cat > "$pkg/usr/bin/guakaro-toggle" <<'COMMAND'
#!/usr/bin/python3
import sys

sys.path.insert(0, "/usr/lib/guakaro")
from guake.guake_toggle import toggle_guake_by_dbus

if __name__ == "__main__":
    sys.exit(toggle_guake_by_dbus())
COMMAND
chmod 0755 "$pkg/usr/bin/guakaro" "$pkg/usr/bin/guakaro-toggle"

install -Dm644 COPYING "$pkg/usr/share/doc/guakaro/copyright"
gzip -9n -c NEWS.rst > "$pkg/usr/share/doc/guakaro/changelog.gz"

mkdir "$pkg/DEBIAN"
size=$(du -sk "$pkg" | cut -f1)
cat > "$pkg/DEBIAN/control" <<CONTROL
Package: guakaro
Version: $version
Section: x11
Priority: optional
Architecture: all
Installed-Size: $size
Maintainer: Alvar01o <noreply@users.noreply.github.com>
Homepage: https://alvar01o.github.io/guakaro/
Depends: python3 (>= 3.8), python3-gi, python3-gi-cairo, python3-cairo, python3-dbus, python3-yaml, gir1.2-gtk-3.0, gir1.2-vte-2.91, gir1.2-keybinder-3.0, gir1.2-notify-0.7, gir1.2-glib-2.0, gir1.2-pango-1.0, libglib2.0-bin, libutempter0, dbus-user-session | dbus-x11
Recommends: gir1.2-wnck-3.0
Description: Drop-down terminal for the desktop, based on Guake
 Guakaro is a Quake-style drop-down terminal: press a key and it slides in
 over what you are doing, press it again and it goes away. It has tabs and
 splits, themes, saved commands, and shows what each terminal is connected to
 (AWS profile, Kubernetes context, git branch, SSH host), with production in
 red.
 .
 It installs next to Guake without touching it: its own command (guakaro),
 settings (~/.config/guakaro) and D-Bus name.
CONTROL

cat > "$pkg/DEBIAN/postinst" <<'POSTINST'
#!/bin/sh
set -e
if [ "$1" = configure ]; then
    glib-compile-schemas /usr/share/guakaro/schemas || true
    update-desktop-database -q /usr/share/applications 2>/dev/null || true
    python3 -m compileall -q /usr/lib/guakaro/guake 2>/dev/null || true
fi
POSTINST
cat > "$pkg/DEBIAN/prerm" <<'PRERM'
#!/bin/sh
set -e
if [ "$1" = remove ] || [ "$1" = upgrade ] || [ "$1" = deconfigure ]; then
    find /usr/lib/guakaro/guake -name __pycache__ -type d -prune -exec rm -rf {} + 2>/dev/null || true
fi
PRERM
chmod 0755 "$pkg/DEBIAN/postinst" "$pkg/DEBIAN/prerm"
chmod -R go-w "$pkg"

file="$output/guakaro_${version}_all.deb"
dpkg-deb --root-owner-group -Zxz --build "$pkg" "$file" >/dev/null
echo "$file"
