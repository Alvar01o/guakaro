#!/bin/sh
# Build a development Guakaro.app which runs this working copy.
#
# It is not self-contained: it needs the virtual environment created by "make macos-dev".
#
# LSArchitecturePriority is required because the executable is a script, which macOS would
# otherwise try to run with Rosetta.
set -eu

root=$(cd "$(dirname "$0")/../.." && pwd)
python="$root/.venv/bin/python"
app="$root/build/Guakaro.app"
version=$("$python" -c 'from guake import guake_version; print(guake_version())')

rm -rf "$app"
mkdir -p "$app/Contents/MacOS" "$app/Contents/Resources"

cat > "$app/Contents/Info.plist" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>CFBundleName</key><string>Guakaro</string>
    <key>CFBundleIdentifier</key><string>io.github.alvar01o.guakaro</string>
    <key>CFBundleExecutable</key><string>guakaro</string>
    <key>CFBundleIconFile</key><string>guakaro</string>
    <key>CFBundlePackageType</key><string>APPL</string>
    <key>CFBundleShortVersionString</key><string>$version</string>
    <key>CFBundleVersion</key><string>$version</string>
    <key>LSUIElement</key><true/>
    <key>LSArchitecturePriority</key><array><string>$(uname -m)</string></array>
</dict>
</plist>
EOF

cat > "$app/Contents/MacOS/guakaro" <<EOF
#!/bin/sh
export PATH="$(brew --prefix)/bin:\$PATH"
exec "$python" -m guake.main "\$@"
EOF
chmod +x "$app/Contents/MacOS/guakaro"

iconset=$(mktemp -d)/guakaro.iconset
mkdir "$iconset"
for size in 16 32 128 256; do
    sips -z $size $size "$root/guake/data/pixmaps/guake.png" \
        --out "$iconset/icon_${size}x${size}.png" > /dev/null
done
iconutil -c icns "$iconset" -o "$app/Contents/Resources/guakaro.icns"
rm -rf "$(dirname "$iconset")"

codesign --sign - --force "$app" 2> /dev/null

echo "$app"
