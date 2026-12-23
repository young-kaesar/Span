#!/usr/bin/env bash
#* Makes dist/Span-x86_64.AppImage out of dist/Span. Needs appimagetool:
#* https://github.com/AppImage/appimagetool/releases
set -euo pipefail
cd "$(dirname "$0")/.."

appdir=build/Span.AppDir
rm -rf "$appdir"
mkdir -p "$appdir/usr/lib"
cp -r dist/Span "$appdir/usr/lib/span"
ln -s usr/lib/span/Span "$appdir/AppRun"
cp installer/span.desktop "$appdir/"
cp static/images/icons/logo.svg "$appdir/span.svg"
ln -s span.svg "$appdir/.DirIcon"

ARCH=x86_64 "${APPIMAGETOOL:-appimagetool}" --no-appstream "$appdir" dist/Span-x86_64.AppImage
