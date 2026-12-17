#!/usr/bin/env python3
"""Split videos into playable, lossless (stream-copy) segments under a size cap,
so each part can be uploaded through a connector with a ~7 MB per-file limit.
Files already under the cap are copied as-is.

usage: split_for_drive.py SRC_DIR DST_DIR [cap_mb]
"""
import json, os, shutil, subprocess, sys

src, dst = sys.argv[1], sys.argv[2]
cap = float(sys.argv[3]) if len(sys.argv) > 3 else 6.8
CAP = cap * 1024 * 1024
os.makedirs(dst, exist_ok=True)


def duration(p):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                          "-of", "json", p], capture_output=True, text=True).stdout
    return float(json.loads(out)["format"]["duration"])


for name in sorted(os.listdir(src)):
    p = os.path.join(src, name)
    if not os.path.isfile(p) or name.endswith(".part"):
        continue
    size = os.path.getsize(p)
    if size <= CAP:
        shutil.copy2(p, os.path.join(dst, name))
        print("whole", name)
        continue
    stem, ext = os.path.splitext(name)
    d = duration(p)
    seg = max(1.0, d * (cap * 0.8) / (size / 1048576))
    for attempt in range(6):
        tmp = os.path.join(dst, ".tmp_" + stem)
        shutil.rmtree(tmp, ignore_errors=True)
        os.makedirs(tmp)
        subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-map", "0", "-c", "copy", "-f", "segment",
                        "-segment_time", f"{seg:.2f}", "-reset_timestamps", "1",
                        os.path.join(tmp, f"{stem} - part %03d{ext}")], check=True)
        parts = sorted(os.listdir(tmp))
        biggest = max(os.path.getsize(os.path.join(tmp, f)) for f in parts)
        if biggest <= CAP:
            n = len(parts)
            for f in parts:
                i = int(f.rsplit("part ", 1)[1][:3]) + 1
                os.replace(os.path.join(tmp, f), os.path.join(dst, f"{stem} - part {i:03d} of {n:03d}{ext}"))
            os.rmdir(tmp)
            print(f"split {name}: {n} parts, ~{seg:.1f}s each")
            break
        seg *= 0.6 * CAP / biggest
    else:
        shutil.rmtree(tmp, ignore_errors=True)
        print("FAILED to split under cap:", name)
