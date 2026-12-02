#!/usr/bin/env bash
# Remasters the ReactOS install ISO so that the real ReactOS installer also copies the avocados
# desktop and apps (build/tree) and makes the avocados shell the default shell.
# usage: scripts/build-iso.sh [output.iso]
# Set AVOCADOS_UNATTEND=1 to also add an unattended-install file (CI test builds only: it would
# wipe the first disk, so the downloadable ISO never ships it).
set -euo pipefail
cd "$(dirname "$0")/.."

ISO_IN=$(ls cache/reactos/*.iso | head -n1)
OUT=${1:-dist/avocados.iso}
mkdir -p "$(dirname "$OUT")" build/iso

x() { xorriso -osirrox on -indev "$ISO_IN" -extract "$1" "$2" >/dev/null 2>&1; }
rm -f build/iso/*
x /reactos/reactos.cab build/iso/reactos.orig.cab
x /reactos/reactos.inf build/iso/reactos.orig.inf
x /reactos/registry.inf build/iso/registry.orig.inf

python3 -I tools/make-payload.py --cab build/iso/reactos.orig.cab --inf build/iso/reactos.orig.inf \
    --tree build/tree --out-cab build/iso/reactos.cab --out-inf build/iso/reactos.inf
python3 -I tools/patch-registry.py build/iso/registry.orig.inf build/iso/registry.inf

ARGS=(-indev "$ISO_IN" -outdev "$OUT" -boot_image any replay -joliet on
      -map build/iso/reactos.cab /reactos/reactos.cab
      -map build/iso/reactos.inf /reactos/reactos.inf
      -map build/iso/registry.inf /reactos/registry.inf)
if [ "${AVOCADOS_UNATTEND:-0}" = "1" ]; then
    ARGS+=(-map kit/unattend-ci.inf /reactos/unattend.inf)
fi

rm -f "$OUT"
xorriso "${ARGS[@]}" -commit
ls -lh "$OUT"
