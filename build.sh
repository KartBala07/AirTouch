#!/bin/bash
# Build a shareable AirTouch.app + AirTouch.dmg + AirTouch.zip (Apple Silicon).
set -euo pipefail
cd "$(dirname "$0")"

# Use the project venv when present, otherwise whatever python is on PATH
# (CI installs requirements.txt into the runner's python).
PY="${PYTHON:-.venv/bin/python}"
if [ ! -x "$PY" ]; then
  PY="$(command -v python3)"
fi

APP="dist/AirTouch.app"
PLIST="$APP/Contents/Info.plist"
VERSION="$("$PY" -c 'from airtouch.version import __version__; print(__version__)')"

echo "== 1/5  icon"
if [ -f art/hand.png ]; then
  "$PY" tools/icon_from_art.py art/hand.png light
else
  "$PY" tools/make_icon.py
fi

echo "== 2/5  PyInstaller (AirTouch $VERSION, this takes a few minutes)"
"$PY" -m PyInstaller --noconfirm --clean --windowed --name AirTouch \
  --icon icon.icns \
  --osx-bundle-identifier com.bala.airtouch \
  --add-data "models/hand_landmarker.task:models" \
  --add-data "stubs/matplotlib:matplotlib" \
  --add-data "$("$PY" -c 'import cv2; print(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")'):cv2/data" \
  --collect-all mediapipe \
  --exclude-module matplotlib \
  --exclude-module tkinter \
  airtouch_main.py

echo "== 3/5  trim the bundle, fix Info.plist, sign"
find "$APP/Contents/Frameworks" -name "__pycache__" -type d -exec rm -rf {} + 2>/dev/null || true
find "$APP/Contents/Frameworks" -name "*.pyi" -delete 2>/dev/null || true

find "$APP/Contents" -path "*/cv2/data/*.xml" ! -name haarcascade_frontalface_default.xml -delete
plist_set() {  # plist_set key type value
  /usr/libexec/PlistBuddy -c "Set :$1 $3" "$PLIST" 2>/dev/null \
    || /usr/libexec/PlistBuddy -c "Add :$1 $2 $3" "$PLIST"
}
plist_set NSCameraUsageDescription string "AirTouch uses the camera to see your hand and fingertip. Video never leaves this Mac."
plist_set NSMicrophoneUsageDescription string "Enable spoken commands such as Clip that. Turn off listening from the AirTouch menu."
plist_set NSSpeechRecognitionUsageDescription string "Recognize short spoken commands for screenshots and Mac controls."
plist_set LSUIElement bool true
plist_set NSHighResolutionCapable bool true
plist_set CFBundleDisplayName string AirTouch
plist_set CFBundleShortVersionString string "$VERSION"
plist_set CFBundleVersion string "$VERSION"
plist_set NSHumanReadableCopyright string "AirTouch beta - MIT licensed"

IDENTITY="AirTouch Signing (local)"
if security find-identity -v -p codesigning 2>/dev/null | grep -q "AirTouch Signing"; then
  echo "== signing with the stable local identity (keeps the Accessibility grant)"
  codesign --force --deep --sign "$IDENTITY" "$APP"
else
  echo "== WARNING: no stable identity; falling back to ad-hoc (the grant resets each build)"
  codesign --force --deep --sign - "$APP"
fi

echo "== 4/5  zip"
rm -f dist/AirTouch.zip
ditto -c -k --sequesterRsrc --keepParent "$APP" dist/AirTouch.zip

echo "== 5/5  DMG"
rm -rf dist/dmg
mkdir -p dist/dmg
cp -R "$APP" dist/dmg/
cp "share/ReadMe first.txt" dist/dmg/
ln -s /Applications dist/dmg/Applications
hdiutil create -volname "AirTouch" -srcfolder dist/dmg -ov -format ULMO dist/AirTouch.dmg >/dev/null

echo
echo "done (AirTouch $VERSION):"
du -sh "$APP" dist/AirTouch.zip dist/AirTouch.dmg
