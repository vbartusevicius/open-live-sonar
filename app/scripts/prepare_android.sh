#!/usr/bin/env bash
set -euo pipefail

# Generates/syncs the Capacitor Android project from build/app/dist (ADR-0011).
APP_DIR="$(cd "$(dirname "$0")/.." && pwd)"
cd "$APP_DIR"

if [ ! -d android ]; then
  npx cap add android
fi

MANIFEST="android/app/src/main/AndroidManifest.xml"
python3 - "$MANIFEST" <<'PY'
import sys
from pathlib import Path

p = Path(sys.argv[1])
txt = p.read_text(encoding="utf-8")
if 'android:usesCleartextTraffic=' not in txt:
    txt = txt.replace(
        "<application\n",
        '<application\n        android:usesCleartextTraffic="true"\n',
        1,
    )
if 'android:screenOrientation=' not in txt:
    txt = txt.replace(
        'android:name=".MainActivity"\n',
        'android:name=".MainActivity"\n            android:screenOrientation="sensorLandscape"\n',
        1,
    )
for perm in (
    "android.permission.ACCESS_NETWORK_STATE",
    "android.permission.WAKE_LOCK",
):
    tag = f'<uses-permission android:name="{perm}" />'
    if tag not in txt:
        txt = txt.replace("</manifest>", f"    {tag}\n</manifest>", 1)
p.write_text(txt, encoding="utf-8")
PY

npx cap sync android
chmod -R a+rwX android ../build/app node_modules/@capacitor
