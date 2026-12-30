#!/bin/sh
# Build a Guakaro.app which runs an installed copy of Guakaro. It is not self-contained.
#
# By default it runs this working copy, with the virtual environment created by "make macos-dev".
# The Homebrew formula sets these variables to run the installed one instead:
#
#   GUAKARO_PYTHON   Python interpreter which can import guake
#   GUAKARO_APP      Path of the resulting app
#   GUAKARO_VERSION  Version of the app
#   GUAKARO_BIN_DIR  Directory with the Homebrew commands
#
# LSArchitecturePriority is required because the executable is a script, which macOS would
# otherwise try to run with Rosetta.
set -eu

root=$(cd "$(dirname "$0")/../.." && pwd)
python=${GUAKARO_PYTHON:-"$root/.venv/bin/python"}
app=${GUAKARO_APP:-"$root/build/Guakaro.app"}
version=${GUAKARO_VERSION:-$("$python" -c 'from guake import guake_version; print(guake_version())')}
bin_dir=${GUAKARO_BIN_DIR:-"$(brew --prefix)/bin"}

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
export PATH="$bin_dir:\$PATH"
exec "$python" -I -m guake.main "\$@"
EOF
chmod +x "$app/Contents/MacOS/guakaro"

icon="$root/scripts/macos/icons/guakaro.png"
iconset=$(mktemp -d)/guakaro.iconset
mkdir "$iconset"
for size in 16 32 128 256 512; do
    double=$((size * 2))
    sips -z $size $size "$icon" --out "$iconset/icon_${size}x${size}.png" > /dev/null
    sips -z $double $double "$icon" --out "$iconset/icon_${size}x${size}@2x.png" > /dev/null
done
iconutil -c icns "$iconset" -o "$app/Contents/Resources/guakaro.icns"
rm -rf "$(dirname "$iconset")"

codesign --sign - --force "$app" 2> /dev/null

echo "$app"
