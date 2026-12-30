#!/bin/sh
# Create every PNG of the logo from the SVG files in scripts/macos/icons. It needs librsvg.
set -eu

root=$(cd "$(dirname "$0")/../.." && pwd)
icons="$root/scripts/macos/icons"
pixmaps="$root/guake/data/pixmaps"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT

# macOS expects a margin around the icon of an app. Everywhere else it would only make it smaller.
sed 's/viewBox="0 0 1024 1024"/viewBox="92 92 840 840"/' "$icons/guakaro.svg" > "$work/tight.svg"

rsvg-convert -w 1024 -h 1024 "$icons/guakaro.svg" -o "$icons/guakaro.png"
for item in guake:64 guake-48:48 guake-64:64 guake-128:128 guake-notification:48 guake-tray:20; do
    rsvg-convert -w "${item#*:}" -h "${item#*:}" "$work/tight.svg" -o "$pixmaps/${item%:*}.png"
done
cp "$work/tight.svg" "$pixmaps/guake-tray.svg"
rsvg-convert -w 54 -h 54 "$icons/guakaro-menubar.svg" -o "$pixmaps/guakaro-menubar.png"
