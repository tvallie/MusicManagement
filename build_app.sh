#!/bin/bash
set -e
PROJ="$(cd "$(dirname "$0")" && pwd)"
APP="$PROJ/MusicReorganizer.app"
MACOS="$APP/Contents/MacOS"

mkdir -p "$MACOS"

cat > "$MACOS/MusicReorganizer" << LAUNCHER
#!/bin/bash
exec "$PROJ/.venv/bin/python3" "$PROJ/main.py"
LAUNCHER

chmod +x "$MACOS/MusicReorganizer"

cat > "$APP/Contents/Info.plist" << PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>CFBundleExecutable</key>
    <string>MusicReorganizer</string>
    <key>CFBundleIdentifier</key>
    <string>com.local.MusicReorganizer</string>
    <key>CFBundleName</key>
    <string>Music Reorganizer</string>
    <key>CFBundlePackageType</key>
    <string>APPL</string>
    <key>CFBundleShortVersionString</key>
    <string>1.0</string>
    <key>LSMinimumSystemVersion</key>
    <string>10.15</string>
    <key>NSHighResolutionCapable</key>
    <true/>
</dict>
</plist>
PLIST

# Clear macOS quarantine so the app can be double-clicked without Gatekeeper blocking it
xattr -cr "$APP"

echo "Built $APP"
