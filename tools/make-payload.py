#!/usr/bin/env python3
"""Add a folder tree (the avocados desktop and apps) to ReactOS's own installer files.

ReactOS setup copies the files listed in reactos.inf ([Directories] + [SourceFiles]) out of
reactos.cab onto the new system. This script:
  1. unpacks the stock reactos.cab,
  2. adds every file of --tree under <install dir>\\avocados\\ (stored under unique names and
     renamed on copy, because many files share a name),
  3. rebuilds the cab and writes a patched reactos.inf.
So the avocados shell and apps are installed by the real ReactOS installer, in one go.

usage: make-payload.py --cab reactos.cab --inf reactos.inf --tree DIR --out-cab OUT.cab --out-inf OUT.inf
"""
import argparse
import os
import shutil
import struct
import subprocess
import sys
import tempfile

FIRST_DIR_ID = 100
BAD_CHARS = set('";%\r\n')


def cab_compression(path):
    with open(path, "rb") as f:
        h = f.read(64)
    cfolders = struct.unpack_from("<H", h, 26)[0]
    flags = struct.unpack_from("<H", h, 30)[0]
    off = 36 + (4 if flags & 4 else 0)  # header reserve area is not used by ReactOS cabs
    with open(path, "rb") as f:
        f.seek(off)
        fold = f.read(8)
    kind = struct.unpack_from("<H", fold, 6)[0] & 0xF
    return cfolders, {0: "none", 1: "MSZIP", 2: "Quantum", 3: "LZX"}.get(kind, str(kind))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cab", required=True)
    ap.add_argument("--inf", required=True)
    ap.add_argument("--tree", required=True)
    ap.add_argument("--out-cab", required=True)
    ap.add_argument("--out-inf", required=True)
    a = ap.parse_args()

    folders, comp = cab_compression(a.cab)
    print("stock cab: %d folder(s), compression %s" % (folders, comp))

    work = tempfile.mkdtemp(prefix="payload-")
    stage = os.path.join(work, "stage")
    os.makedirs(stage)
    subprocess.run(["cabextract", "-q", "-d", stage, a.cab], check=True)
    stock = sorted(os.listdir(stage))
    print("stock cab files:", len(stock))

    # walk the tree
    dir_ids = {"": None}
    dir_lines = []  # (id, relative path under install dir)
    file_lines = []
    skipped = 0
    total = 0
    next_dir = FIRST_DIR_ID
    next_file = 1

    def dir_id(rel):
        nonlocal next_dir
        if rel in dir_ids:
            return dir_ids[rel]
        parent = os.path.dirname(rel)
        if parent:
            dir_id(parent)
        dir_ids[rel] = next_dir
        dir_lines.append((next_dir, "avocados\\" + rel.replace("/", "\\")))
        next_dir += 1
        return dir_ids[rel]

    # the tree root itself is install dir\avocados
    dir_ids[""] = next_dir
    dir_lines.append((next_dir, "avocados"))
    next_dir += 1

    for root, dirs, files in os.walk(a.tree):
        dirs.sort()
        rel = os.path.relpath(root, a.tree)
        rel = "" if rel == "." else rel.replace(os.sep, "/")
        did = dir_id(rel) if rel else dir_ids[""]
        for name in sorted(files):
            if any(c in BAD_CHARS for c in name) or "," in name:
                print("skipping file with unsupported name:", os.path.join(rel, name))
                skipped += 1
                continue
            src = os.path.join(root, name)
            fid = "av%06d" % next_file
            next_file += 1
            try:
                os.link(src, os.path.join(stage, fid))
            except OSError:
                shutil.copy2(src, os.path.join(stage, fid))
            total += os.path.getsize(src)
            file_lines.append('%s=%d,%s' % (fid, did, name))

    print("avocados files: %d (%.1f MB), directories: %d, skipped: %d"
          % (len(file_lines), total / 1048576.0, len(dir_lines), skipped))
    if len(stock) + len(file_lines) >= 65000:
        sys.exit("too many files for one cabinet")
    if total > 1.7 * 1024 ** 3:
        sys.exit("payload too large for one cabinet folder (%.1f MB)" % (total / 1048576.0))

    # rebuild the cab
    names = stock + ["av%06d" % i for i in range(1, next_file)]
    if os.path.exists(a.out_cab):
        os.remove(a.out_cab)
    help_text = subprocess.run(["gcab", "--help"], capture_output=True, text=True).stdout
    flags = ["--zip"] if "--zip" in help_text else []
    print("gcab flags:", flags or "(none, cab will be uncompressed)")
    subprocess.run(["gcab", "--create"] + flags + [os.path.abspath(a.out_cab)] + names, cwd=stage, check=True)
    print("new cab: %.1f MB" % (os.path.getsize(a.out_cab) / 1048576.0))
    ncf, ncomp = cab_compression(a.out_cab)
    print("new cab: %d folder(s), compression %s" % (ncf, ncomp))

    # patch the inf
    with open(a.inf, "rb") as f:
        text = f.read().decode("latin-1").replace("\r\n", "\n")
    marker = "\n[SourceFiles]"
    idx = text.find(marker)
    if idx < 0:
        sys.exit("reactos.inf has no [SourceFiles] section")
    dir_text = "".join("%d = %s\n" % (i, p) for i, p in dir_lines)
    text = text[:idx] + "\n; avocados directories\n" + dir_text + text[idx:]
    if not text.endswith("\n"):
        text += "\n"
    text += "; avocados files\n" + "\n".join(file_lines) + "\n"
    with open(a.out_inf, "wb") as f:
        f.write(text.replace("\n", "\r\n").encode("latin-1"))
    print("patched inf written:", a.out_inf)
    shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    main()
