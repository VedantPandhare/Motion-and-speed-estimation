#!/usr/bin/env python3
"""
Boat speed project (v2: waits out Wikimedia rate limits, adds --only/--no-videos): download freely licensed race footage, images, datasets and papers.

What it downloads (only sources whose license or terms allow download and reuse):
  1. Wikimedia Commons videos and images of Kerala snake boat races (Vallam Kali),
     plus videos of rowing, canoe/kayak and dragon boat racing. Every Commons file is
     under a free license; the exact license and author of each file are saved in
     commons_manifest.csv so you can credit them (CC BY / CC BY-SA require attribution).
  2. Roboflow Universe datasets (dragon boats, rowing boats, kayaks, vessels), only if
     you set ROBOFLOW_API_KEY (a free Roboflow account gives you one). Check each
     dataset's license on its page before publishing anything trained on it.
  3. Open-access papers (PDF) on boat speed / stroke rate from video.

It does NOT download YouTube or other streaming videos: their terms don't allow it.
Those are listed in the index sheet in the Drive folder.

Usage (Python 3.9+, no extra packages needed except optional `roboflow`):
  python3 fetch_free_boat_data.py --out "PATH/TO/Boat speed project - race videos and data"

Tip: point --out at the Drive folder inside "Google Drive for desktop" and the files
land straight in your Drive. Otherwise drag the output folders into the Drive folder.

Options:
  --max-video-mb 400     skip single videos bigger than this
  --max-per-category 80  cap on files taken from each non-Kerala video category
  --no-images            skip the snake boat still images
  --dry-run              only write the manifest, download nothing
"""
import argparse
import csv
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
import urllib.error

API = "https://commons.wikimedia.org/w/api.php"
# Wikimedia asks for a descriptive User-Agent. Add your own contact if you like.
UA = "BoatSpeedDatasetCollector/1.0 (personal computer-vision research)"

VIDEO_EXT = (".webm", ".ogv", ".ogg", ".mp4", ".mpg", ".mpeg", ".mov")
IMAGE_EXT = (".jpg", ".jpeg", ".png")
FREE_LICENSE_PAT = re.compile(r"(cc[- ]?by|cc0|public domain|pd[- ]|gfdl|attribution|no restrictions)", re.I)

# (Commons category, local subfolder, take videos, take images, recursion depth)
COMMONS_SEEDS = [
    ("Vallam Kali", "01 Snake boat races (Kerala)/Commons videos", True, False, 2),
    ("Nehru Trophy Boat Race", "01 Snake boat races (Kerala)/Commons videos", True, False, 2),
    ("Chundan Vallam", "01 Snake boat races (Kerala)/Commons videos", True, False, 1),
    ("Vallam Kali", "01 Snake boat races (Kerala)/Commons images", False, True, 2),
    ("Videos of rowing", "02 Rowing/Commons videos", True, False, 2),
    ("Videos of canoeing", "03 Canoe sprint and kayak/Commons videos", True, False, 2),
    ("Videos of kayaking", "03 Canoe sprint and kayak/Commons videos", True, False, 1),
    ("Videos of paddle sports", "03 Canoe sprint and kayak/Commons videos", True, False, 1),
    ("Videos of dragon boat races", "04 Dragon boat/Commons videos", True, False, 2),
    ("Dragon boat races", "04 Dragon boat/Commons videos", True, False, 2),
    ("Videos of boat racing", "02 Rowing/Commons videos (boat racing, mixed)", True, False, 1),
]
KERALA_PREFIX = "01 "

ROBOFLOW_DATASETS = [
    # (workspace, project, preferred version or None for latest, note)
    ("dragonwork", "dragon-boats", 14, "dragon boat race frames, head/tail labels, ~1.3k images"),
    ("william-laverty-kqauo", "rowing-boats", None, "rowing boats, top view, ~1.2k images"),
    ("studies-imjw8", "kayak-detection", 1, "kayaks and buoys, 67 images, CC BY 4.0"),
    ("srt-dpanj", "vessel-segmentation", None, "vessel segmentation incl. rowing boat class, 50 images"),
    ("cobras", "boat-detection-ltkwt", None, "boats incl. rowing boat class, ~300 images"),
]

PAPERS = [
    ("arXiv_2602.22941_canoe_sprint_velocity_and_stroke_rate_from_video.pdf", "https://arxiv.org/pdf/2602.22941"),
    ("Young_2021_rowing_eights_speed_from_video_Univ_Reading.pdf", "https://ojhavk.github.io/data/Student_Projects/UG/2020_21_Rob_Young.pdf"),
    ("ARrow_EuroVis_2023_stroke_rate_from_pose.pdf", "https://diglib7.eg.org/bitstream/handle/10.2312/evs20231046/073-077.pdf"),
]


def _wait_for(e, i):
    ra = getattr(e, "headers", None) and e.headers.get("Retry-After")
    try:
        return max(int(ra), 5) + 2
    except (TypeError, ValueError):
        return min(10 * (i + 1), 120)


def get_json(params, tries=12):
    params = dict(params, format="json", formatversion="2")
    url = API + "?" + urllib.parse.urlencode(params)
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            time.sleep(1.5)
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)
        except Exception as e:  # network hiccup or rate limit
            wait = _wait_for(e, i)
            print(f"  retry in {wait}s ({e})", file=sys.stderr)
            time.sleep(wait)
    raise RuntimeError("Commons API not reachable")


def category_members(cat, depth, seen):
    """Yield File: titles in a category, walking subcategories to `depth`."""
    key = cat.lower()
    if key in seen:
        return
    seen.add(key)
    cont = {}
    subcats = []
    while True:
        d = get_json({"action": "query", "list": "categorymembers", "cmtitle": "Category:" + cat,
                      "cmtype": "file|subcat", "cmlimit": "500", **cont})
        for m in d.get("query", {}).get("categorymembers", []):
            if m["ns"] == 6:
                yield m["title"]
            elif m["ns"] == 14:
                subcats.append(m["title"].split(":", 1)[1])
        if "continue" in d:
            cont = {"cmcontinue": d["continue"]["cmcontinue"]}
        else:
            break
    if depth > 0:
        for s in subcats:
            yield from category_members(s, depth - 1, seen)


def file_info(titles):
    out = {}
    for i in range(0, len(titles), 50):
        d = get_json({"action": "query", "titles": "|".join(titles[i:i + 50]), "prop": "imageinfo",
                      "iiprop": "url|size|mime|extmetadata",
                      "iiextmetadatafilter": "LicenseShortName|LicenseUrl|Artist|DateTimeOriginal|ImageDescription"})
        for p in d.get("query", {}).get("pages", []):
            ii = (p.get("imageinfo") or [None])[0]
            if ii:
                out[p["title"]] = ii
        time.sleep(0.5)
    return out


def strip_html(s):
    return re.sub(r"<[^>]+>", "", s or "").strip()


def download(url, path, max_bytes=None, tries=8):
    for i in range(tries):
        try:
            return _download(url, path, max_bytes)
        except urllib.error.HTTPError as e:
            if e.code not in (429, 500, 502, 503, 504) or i == tries - 1:
                raise
            w = _wait_for(e, i)
            print(f"  download retry in {w}s ({e})", file=sys.stderr)
            time.sleep(w)


def _download(url, path, max_bytes=None):
    time.sleep(1)
    if os.path.exists(path) and os.path.getsize(path) > 0:
        return "exists"
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".part"
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=120) as r, open(tmp, "wb") as f:
        n = 0
        while True:
            chunk = r.read(1 << 20)
            if not chunk:
                break
            n += len(chunk)
            if max_bytes and n > max_bytes:
                f.close()
                os.remove(tmp)
                return "too big"
            f.write(chunk)
    os.replace(tmp, path)
    return "ok"


def safe_name(title):
    name = title.split(":", 1)[1]
    return re.sub(r'[\\/:*?"<>|]', "_", name)


def do_commons(args):
    rows = []
    taken = set()
    for cat, sub, want_vid, want_img, depth in COMMONS_SEEDS:
        if want_img and args.no_images:
            continue
        if args.only and not sub.startswith(args.only):
            continue
        if args.no_videos and want_vid:
            continue
        print(f"Category: {cat} -> {sub}")
        titles = [t for t in category_members(cat, depth, set())
                  if t.lower().endswith(VIDEO_EXT if want_vid else IMAGE_EXT)]
        titles = [t for t in dict.fromkeys(titles) if (t, want_vid) not in taken]
        if not sub.startswith(KERALA_PREFIX):
            titles = titles[: args.max_per_category]
        info = file_info(titles)
        for t in titles:
            ii = info.get(t)
            if not ii:
                continue
            md = ii.get("extmetadata", {})
            lic = strip_html(md.get("LicenseShortName", {}).get("value", ""))
            if not FREE_LICENSE_PAT.search(lic):
                status = "skipped: license unclear (" + lic + ")"
            else:
                path = os.path.join(args.out, sub, safe_name(t))
                if args.dry_run:
                    status = "dry run"
                else:
                    try:
                        status = download(ii["url"], path, args.max_video_mb * 1024 * 1024 if want_vid else None)
                    except Exception as e:
                        status = "error: " + str(e)
            taken.add((t, want_vid))
            rows.append({
                "file": t, "folder": sub, "status": status, "size_mb": round(ii.get("size", 0) / 1e6, 1),
                "mime": ii.get("mime", ""), "license": lic,
                "license_url": md.get("LicenseUrl", {}).get("value", ""),
                "author": strip_html(md.get("Artist", {}).get("value", "")),
                "date": strip_html(md.get("DateTimeOriginal", {}).get("value", "")),
                "page": ii.get("descriptionurl", ""),
            })
            print(f"  {status:10} {t}")
    man = os.path.join(args.out, "00 Index and tools", args.manifest_name)
    os.makedirs(os.path.dirname(man), exist_ok=True)
    with open(man, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()) if rows else ["file"])
        w.writeheader()
        w.writerows(rows)
    print(f"Commons manifest: {man} ({len(rows)} files)")


def do_roboflow(args):
    key = os.environ.get("ROBOFLOW_API_KEY")
    if not key:
        print("ROBOFLOW_API_KEY not set: skipping Roboflow datasets (see index sheet for links).")
        return
    try:
        import roboflow  # pip install roboflow
    except ImportError:
        print("Install the roboflow package first: pip install roboflow")
        return
    rf = roboflow.Roboflow(api_key=key)
    for ws, proj, ver, note in ROBOFLOW_DATASETS:
        try:
            project = rf.workspace(ws).project(proj)
            if ver is None:
                ver = max(int(str(v.version).split("/")[-1]) for v in project.versions())
            loc = os.path.join(args.out, "05 Datasets", f"roboflow_{ws}_{proj}_v{ver}")
            if args.dry_run:
                print("dry run:", loc)
                continue
            project.version(ver).download("yolov8", location=loc)
            print("ok:", loc, "-", note)
        except Exception as e:
            print(f"Roboflow {ws}/{proj} failed: {e}")


def do_papers(args):
    for name, url in PAPERS:
        path = os.path.join(args.out, "06 Papers", name)
        if args.dry_run:
            print("dry run:", path)
            continue
        try:
            print(download(url, path), name)
        except Exception as e:
            print("error", name, e)


def main():
    sys.stdout.reconfigure(line_buffering=True)
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--max-video-mb", type=int, default=400)
    ap.add_argument("--max-per-category", type=int, default=80)
    ap.add_argument("--no-images", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--only", default="")
    ap.add_argument("--no-videos", action="store_true")
    ap.add_argument("--manifest-name", default="commons_manifest.csv")
    ap.add_argument("--commons-only", action="store_true")
    args = ap.parse_args()
    do_commons(args)
    if args.commons_only:
        return
    do_roboflow(args)
    do_papers(args)
    print("Done.")


if __name__ == "__main__":
    main()
