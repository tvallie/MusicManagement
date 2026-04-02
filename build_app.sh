#!/bin/bash
set -e
cd "$(dirname "$0")"

source .venv/bin/activate

echo "Building Music Reorganizer.app..."
pyinstaller --noconfirm MusicReorganizer.spec 2>&1 | grep -E "(INFO: Building BUNDLE|completed|ERROR|WARNING)" || true

APP="dist/Music Reorganizer.app"

# Find Developer ID or fall back to Apple Development
IDENTITY=$(security find-identity -v -p codesigning 2>/dev/null \
  | grep "Developer ID Application" \
  | head -1 \
  | awk -F'"' '{print $2}')

if [ -z "$IDENTITY" ]; then
  IDENTITY=$(security find-identity -v -p codesigning 2>/dev/null \
    | grep "Apple Development" \
    | head -1 \
    | awk -F'"' '{print $2}')
fi

if [ -z "$IDENTITY" ]; then
  echo "No signing identity found — app may be blocked by Gatekeeper."
else
  echo "Signing with: $IDENTITY"
  codesign --force --deep --sign "$IDENTITY" "$APP"
fi

xattr -cr "$APP"
echo "Done: $APP"
echo "Double-click it in Finder, or: open \"$APP\""
