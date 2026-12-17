#!/usr/bin/env python3
"""Repack a YOLO-format dataset zip into self-contained zips under a size cap.
Each chunk keeps image/label pairs together plus the root files (data.yaml, READMEs).
Unzip all chunks into the same folder to get the full dataset back.
usage: chunk_dataset.py SRC_ZIP DST_DIR [cap_mb]"""
import copy, os, sys, zipfile

src, dst = sys.argv[1], sys.argv[2]
cap = (float(sys.argv[3]) if len(sys.argv) > 3 else 6.6) * 1024 * 1024
os.makedirs(dst, exist_ok=True)
stem = os.path.basename(src)[:-4]
z = zipfile.ZipFile(src)
infos = [i for i in z.infolist() if not i.is_dir()]
root = [i for i in infos if "/" not in i.filename]
labels = {os.path.splitext(i.filename.replace("/labels/", "/images/"))[0]: i
          for i in infos if "/labels/" in i.filename}
groups = []
for i in infos:
    if "/images/" in i.filename:
        g = [i]
        lab = labels.pop(os.path.splitext(i.filename)[0], None)
        if lab:
            g.append(lab)
        groups.append(g)
groups += [[l] for l in labels.values()]
base = sum(i.compress_size for i in root) + 4096
chunks, cur, size = [], [], base
for g in groups:
    s = sum(i.compress_size + 200 for i in g)
    if cur and size + s > cap:
        chunks.append(cur); cur, size = [], base
    cur += g; size += s
if cur:
    chunks.append(cur)
n = len(chunks)
for k, ch in enumerate(chunks, 1):
    out = os.path.join(dst, f"{stem} - chunk {k:02d} of {n:02d}.zip")
    with zipfile.ZipFile(out, "w", zipfile.ZIP_STORED) as w:
        for i in root + ch:
            w.writestr(copy.copy(i), z.read(i), compress_type=i.compress_type)
    assert os.path.getsize(out) <= 7 * 1024 * 1024, out
print(stem, n, "chunks")
