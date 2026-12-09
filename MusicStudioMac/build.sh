#!/bin/sh
set -eu
ROOT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
APP_DIR="$ROOT_DIR/build/Music Studio BLE.app"
mkdir -p "$APP_DIR/Contents/MacOS" "$ROOT_DIR/build/module-cache"
cp "$ROOT_DIR/Info.plist" "$APP_DIR/Contents/Info.plist"
xcrun --sdk macosx swiftc -module-cache-path "$ROOT_DIR/build/module-cache" -target arm64-apple-macosx13.0 -O -parse-as-library "$ROOT_DIR"/Sources/*.swift -o "$APP_DIR/Contents/MacOS/MusicStudioMac"
codesign --force --sign - "$APP_DIR"
printf 'Built: %s\n' "$APP_DIR"
