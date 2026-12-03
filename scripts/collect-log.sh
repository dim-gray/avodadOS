#!/usr/bin/env bash
# Copies the shell log out of the installed test disk image and prints it.
# usage: scripts/collect-log.sh OUTDIR   (OUTDIR contains disk.qcow2)
set -uo pipefail
OUT=$1
[ -f "$OUT/disk.qcow2" ] || { echo "no disk image"; exit 0; }
qemu-img convert -O raw "$OUT/disk.qcow2" "$OUT/disk.raw"
off=$(sfdisk -J "$OUT/disk.raw" 2>/dev/null | python3 -I -c "
import sys,json
d=json.load(sys.stdin)['partitiontable']
print(d['partitions'][0]['start']*512)" 2>/dev/null || echo 1048576)
echo "partition offset: $off"
mdir -i "$OUT/disk.raw@@$off" ::/ 2>&1 | head -n 12
for p in ::/ReactOS/avocados/shell.log; do
    mcopy -n -i "$OUT/disk.raw@@$off" "$p" "$OUT/shell.log" 2>&1 && { echo "== shell.log"; cat "$OUT/shell.log"; }
done
echo "== avocados folder"
mdir -i "$OUT/disk.raw@@$off" ::/ReactOS/avocados 2>&1 | head -n 20
echo "== files copied under avocados: $(mdir -/ -b -i "$OUT/disk.raw@@$off" ::/ReactOS/avocados 2>/dev/null | wc -l)"
mdir -/ -b -i "$OUT/disk.raw@@$off" ::/ReactOS/avocados 2>/dev/null | head -n 40
echo "== Firefox / VLC / LibreOffice / Python present?"
for d in Firefox VLC LibreOffice Python34; do mdir -i "$OUT/disk.raw@@$off" "::/ReactOS/avocados/apps/$d" >/dev/null 2>&1 && echo "$d: yes" || echo "$d: no"; done
echo "== registry: Winlogon Shell"
if mcopy -n -i "$OUT/disk.raw@@$off" ::/ReactOS/system32/config/software "$OUT/software.hive" 2>/dev/null; then
    hivexget "$OUT/software.hive" 'Microsoft\Windows NT\CurrentVersion\Winlogon' Shell 2>&1 | head -n 3
    hivexget "$OUT/software.hive" 'Microsoft\Windows NT\CurrentVersion\Winlogon' Userinit 2>&1 | head -n 3
else
    echo "software hive not found"
fi
echo "== system32 avocados-shell.exe / root explorer.exe"
mdir -i "$OUT/disk.raw@@$off" ::/ReactOS/system32/avocados-shell.exe 2>&1 | tail -n 3
mdir -i "$OUT/disk.raw@@$off" ::/ReactOS/explorer.exe ::/ReactOS/avexplorer.exe 2>&1 | tail -n 5
rm -f "$OUT/disk.raw"
