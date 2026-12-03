#!/usr/bin/env bash
# Unpacks the downloaded installers on the build machine into build/tree (the avocados folder
# that the ReactOS installer will copy). Nothing is installed or run: Firefox and VLC are archives
# in disguise, LibreOffice and Python are MSI packages.
# usage: scripts/stage-apps.sh [lite]   (lite = shell only, no apps, for quick UI previews)
set -euo pipefail
cd "$(dirname "$0")/.."
MODE=${1:-full}
T=build/tree
rm -rf "$T" build/unpack
mkdir -p "$T/config" "$T/wallpapers" "$T/apps" build/unpack

mkdir -p "$T/_system32"
cp build/avocados-shell.exe "$T/_system32/"
# also install the shell as explorer.exe, the name ReactOS starts by default (the real explorer is kept as avexplorer.exe)
mkdir -p "$T/_root"
cp build/avocados-shell.exe "$T/_root/explorer.exe"
cp kit/apps.ini "$T/config/"
cp kit/devtools.html "$T/"
cp build/wallpapers/*.bmp "$T/wallpapers/"
if [ "${AVOCADOS_TEST:-0}" = "1" ]; then
    if [ "$MODE" = "lite" ]; then cp kit/autotest-lite.ini "$T/config/autotest.ini"
    else cp kit/autotest.ini "$T/config/autotest.ini"; fi
fi

if [ "$MODE" = "lite" ]; then
    # two files with the same name exercise the rename path of the installer's file list
    mkdir -p "$T/zdup1" "$T/zdup2"
    echo "one" > "$T/zdup1/dup.txt"
    echo "two" > "$T/zdup2/dup.txt"
    echo "lite tree ready"; du -sh "$T"; exit 0; fi

# Firefox: the setup exe is a 7z archive; the app is in core/
mkdir -p build/unpack/firefox
7z x -y -obuild/unpack/firefox cache/firefox.exe >/dev/null
mkdir -p "$T/apps/Firefox"
cp -r build/unpack/firefox/core/. "$T/apps/Firefox/"

# VLC: NSIS installer, 7z unpacks it
mkdir -p build/unpack/vlc
7z x -y -obuild/unpack/vlc cache/vlc.exe >/dev/null
rm -rf build/unpack/vlc/'$PLUGINSDIR' build/unpack/vlc/uninstall.exe build/unpack/vlc/'[NSIS].nsi' 2>/dev/null || true
mkdir -p "$T/apps/VLC"
cp -r build/unpack/vlc/. "$T/apps/VLC/"

# LibreOffice and Python: MSI packages
mkdir -p build/unpack/lo build/unpack/py
msiextract -C build/unpack/lo cache/libreoffice.msi >/dev/null
msiextract -C build/unpack/py cache/python.msi >/dev/null

soffice=$(find build/unpack/lo -iname soffice.exe | head -n1)
[ -n "$soffice" ] || { echo "soffice.exe not found in the LibreOffice package" >&2; exit 1; }
lo_root=$(dirname "$(dirname "$soffice")")
mkdir -p "$T/apps/LibreOffice"
cp -r "$lo_root/." "$T/apps/LibreOffice/"

pyexe=$(find build/unpack/py -iname python.exe | head -n1)
[ -n "$pyexe" ] || { echo "python.exe not found in the Python package" >&2; exit 1; }
py_root=$(dirname "$pyexe")
mkdir -p "$T/apps/Python34"
cp -r "$py_root/." "$T/apps/Python34/"
# the Python DLL is installed to the system folder by the real installer; keep it next to python.exe
if [ ! -e "$T/apps/Python34/python34.dll" ]; then
    dll=$(find build/unpack/py -iname python34.dll | head -n1 || true)
    [ -n "$dll" ] && cp "$dll" "$T/apps/Python34/"
fi

rm -rf build/unpack
echo "tree ready:"
du -sh "$T"/apps/* "$T"
find "$T" -type f | wc -l
