#!/usr/bin/env python3
"""
Boat speed project: download freely licensed race footage, images, datasets and papers.

What it downloads (only sources whose license or terms allow download and reuse):
  1. Wikimedia Commons videos and images of Kerala snake boat races (Vallam Kali),
     plus videos of rowing, canoe/kayak and dragon boat racing. Every Commons file is
     under a free license; the exact license and author of each file are saved in
     commons_manifest.csv so you can credit them (CC BY / CC BY-SA require attribution).
  2. Roboflow Universe datasets (dragon boats, rowing boats, kayaks, vessels), only if
     you set ROBOFLOW_API_KEY (a free Roboflow account gives you one). Check each
     dataset's license on its page before publishing anything trained on it.
  3. Pexels stock clips of snake boat, rowing, kayak/canoe and dragon boat races
     (Pexels License: free to download and modify, no attribution needed). If the
     direct download is refused, set PEXELS_API_KEY (free at pexels.com/api) and rerun.
  4. Open-access papers (PDF) on boat speed / stroke rate from video.
  5. (v3) 49 more named Commons videos (18 Nehru Trophy / Kerala snake boat clips,
     14 dragon boat, 15 rowing, 2 canoe) plus fresh Commons searches at run time.
  6. (v3) 16 archive.org race videos under Creative Commons or public domain
     (dragon boat, rowing, canoe). Many are NC (non-commercial, fine for research)
     or ND (don't share edited copies). Licenses are re-checked before each download.
  7. (v3) 2 Mixkit rowing clips under the Mixkit Free License.
None of steps 1, 3, 5, 6, 7 needs an API key. The Pexels step uses the direct
download link; PEXELS_API_KEY is only a fallback if Pexels refuses it.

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
  --no-pexels / --no-archive / --no-mixkit   skip that source
  --dry-run              only write the manifests, download nothing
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

PEXELS_VIDEOS = [
    ("34685250", "exciting-snake-boat-race-on-kerala-river", "01 Snake boat races (Kerala)"),
    ("34685187", "exciting-traditional-boat-race-under-bridge", "01 Snake boat races (Kerala)"),
    ("34685286", "traditional-boat-race-on-tranquil-river", "01 Snake boat races (Kerala)"),
    ("34685154", "exciting-boat-race-preparation-in-tropical-setting", "01 Snake boat races (Kerala)"),
    ("14451014", "dragon-boat-race", "04 Dragon boat"),
    ("27309656", "a-group-of-people-in-a-boat-racing-down-the-water", "04 Dragon boat"),
    ("32379558", "scenic-dragon-boat-race-on-serene-lake", "04 Dragon boat"),
    ("32577285", "dragon-boat-team-paddling-across-scenic-lake", "04 Dragon boat"),
    ("29097331", "colorful-dragon-boat-festival-on-serene-lake", "04 Dragon boat"),
    ("38107178", "dragon-boat-racing-on-serene-river", "04 Dragon boat"),
    ("7163090", "aerial-footage-of-group-of-people-paddling-a-boat", "04 Dragon boat"),
    ("29906690", "aerial-view-of-rowing-teams-on-sunny-river", "02 Rowing"),
    ("15865909", "drone-footage-of-rowing-teams-competing-on-a-lake", "02 Rowing"),
    ("33996099", "aerial-view-of-rowing-teams-in-a-race", "02 Rowing"),
    ("38350393", "aerial-view-of-rowing-boats-on-river", "02 Rowing"),
    ("38359807", "aerial-view-of-bridge-and-rowers-on-river", "02 Rowing"),
    ("14378406", "aerial-view-of-a-group-of-rowers-on-a-river", "02 Rowing"),
    ("40930555", "aerial-view-of-rowers-on-a-scenic-river", "02 Rowing"),
    ("38335185", "aerial-view-of-rowing-teams-on-tranquil-river", "02 Rowing"),
    ("31764601", "aerial-view-of-rowing-boats-on-tranquil-river", "02 Rowing"),
    ("34089523", "aerial-view-of-rowing-on-tennessee-river", "02 Rowing"),
    ("38359402", "aerial-view-of-rowing-competition-on-sunny-lake", "02 Rowing"),
    ("10797445", "above-view-of-rowing-people", "02 Rowing"),
    ("12370894", "people-rowing-on-river", "02 Rowing"),
    ("32751726", "team-rowing-practice-on-calm-lake", "02 Rowing"),
    ("14378405", "people-watching-rowing-competition-from-bridge", "02 Rowing"),
    ("14378411", "athletes-on-boats", "02 Rowing"),
    ("3987660", "women-rowing-a-boat-in-a-competition", "02 Rowing"),
    ("34709626", "team-rowing-on-urban-river-in-summer", "02 Rowing"),
    ("32577165", "team-rowing-on-scenic-lake-with-homes-in-background", "02 Rowing"),
    ("11496492", "canoeing-competition-on-river", "03 Canoe sprint and kayak"),
    ("41405024", "aerial-view-of-kayak-event-at-scenic-river", "03 Canoe sprint and kayak"),
    ("32234546", "competitive-kayaking-race-on-scenic-lake", "03 Canoe sprint and kayak"),
    ("32234547", "competitive-kayaking-race-on-scenic-lake", "03 Canoe sprint and kayak"),
    ("32234622", "dynamic-kayaking-race-on-serene-lake", "03 Canoe sprint and kayak"),
    ("32237625", "competitive-kayaking-race-action-shot-scenic", "03 Canoe sprint and kayak"),
    ("32248843", "kayakers-competing-in-cross-channel-race", "03 Canoe sprint and kayak"),
    ("32259567", "competitive-kayaking-race-on-open-water", "03 Canoe sprint and kayak"),
    ("32239324", "kayaker-navigating-racing-course-on-open-lake", "03 Canoe sprint and kayak"),
    ("32267846", "exciting-kayak-race-on-scenic-lake", "03 Canoe sprint and kayak"),
    ("32237795", "canoe-race-on-serene-lake-under-cloudy-skies", "03 Canoe sprint and kayak"),
    ("32234479", "competitive-kayaker-navigating-outdoor-course", "03 Canoe sprint and kayak"),
    ("32234481", "exciting-kayak-race-on-open-waters", "03 Canoe sprint and kayak"),
    ("32234480", "kayaking-race-on-open-water-in-springtime", "03 Canoe sprint and kayak"),
    ("32234578", "competitive-kayaking-race-on-serene-lake", "03 Canoe sprint and kayak"),
    ("38359915", "aerial-view-of-kayakers-paddling-in-formation", "03 Canoe sprint and kayak"),
    ("32277994", "exciting-competitive-kayaking-race-on-open-water", "03 Canoe sprint and kayak"),
    ("32260226", "dynamic-canoe-racing-on-a-lake-shoreline", "03 Canoe sprint and kayak"),
    ("32106643", "vibrant-canoeing-sport-on-a-cloudy-beach-day", "03 Canoe sprint and kayak"),
]


COMMONS_FILES = [
    ('Snakeboatrowing.webm', '01 Snake boat races (Kerala)/Commons videos'),
    ('Chundan Heats Nehru Trophy.webm', '01 Snake boat races (Kerala)/Commons videos'),
    ('NehruTrophy24Heats3Chundan.webm', '01 Snake boat races (Kerala)/Commons videos'),
    ('70th Nehru trophy Snake Boat Race.webm', '01 Snake boat races (Kerala)/Commons videos'),
    ('70th Nehru Trophy Boat Race Heats.webm', '01 Snake boat races (Kerala)/Commons videos'),
    ('Nehrutrophy24heats5.webm', '01 Snake boat races (Kerala)/Commons videos'),
    ('NTBR26 -Heats4.webm', '01 Snake boat races (Kerala)/Commons videos'),
    ('NTBR26-Snakeboat Heats3.webm', '01 Snake boat races (Kerala)/Commons videos'),
    ('Nehrutrophyboatrace25.webm', '01 Snake boat races (Kerala)/Commons videos'),
    ('NehruTrophyVeppuAGradeFinal25.webm', '01 Snake boat races (Kerala)/Commons videos'),
    ('NehruTrophyBoatRaceIruttukuthiAGradeFinal2025.webm', '01 Snake boat races (Kerala)/Commons videos'),
    ('Veppvallamntbr24.webm', '01 Snake boat races (Kerala)/Commons videos'),
    ('Punnamada Nehru Trophy Boat Race.webm', '01 Snake boat races (Kerala)/Commons videos'),
    ('PunnamadaStartingpointBridge.webm', '01 Snake boat races (Kerala)/Commons videos'),
    ('Pre-Race View from Kayalkurishadi -NTBR.webm', '01 Snake boat races (Kerala)/Commons videos'),
    ('ചുരുളൻ വള്ളം.webm', '01 Snake boat races (Kerala)/Commons videos'),
    ('Nehru Trophy Boat Race - നെഹ്\u200cറു ട്രോഫി വള്ളംകളി - Wiki Loves Onam 2024.webm', '01 Snake boat races (Kerala)/Commons videos'),
    ('Sree Narayana Jayanthi Boat Race - ശ്രീനാരായണജയന്തി വള്ളംകളി - Wiki Loves Onam 2024.webm', '01 Snake boat races (Kerala)/Commons videos'),
    ('Dragon boat races in Sha Tin (20250531125421).webm', '04 Dragon boat/Commons videos'),
    ('Dragon boat races in Sha Tin (20250531113609).webm', '04 Dragon boat/Commons videos'),
    ('Dragon boat races in Sha Tin (20250531115749).webm', '04 Dragon boat/Commons videos'),
    ('Dragon boat race in Australia.webm', '04 Dragon boat/Commons videos'),
    ('香港仔 第一線龍舟賽 航拍 2018.webm', '04 Dragon boat/Commons videos'),
    ('大澳龍舟遊涌2012.webm', '04 Dragon boat/Commons videos'),
    ('新北市2016年6月11日龍舟總冠軍賽新北市議長盃第六屆龍舟錦標賽空拍攝影.webm', '04 Dragon boat/Commons videos'),
    ('第十二屆華府龍舟賽.webm', '04 Dragon boat/Commons videos'),
    ('Hückeswagen - Drachenboot-Festival 2015 v 01 ies.webm', '04 Dragon boat/Commons videos'),
    ('Hückeswagen - Drachenboot-Festival 2015 v 02 ies.webm', '04 Dragon boat/Commons videos'),
    ('Northern Nevada International Dragon Boat Festival 2018.webm', '04 Dragon boat/Commons videos'),
    ('Manning River Dragon Boat Regatta.webm', '04 Dragon boat/Commons videos'),
    ('Dragon boat training session at sunrise on a cloudy morning.webm', '04 Dragon boat/Commons videos'),
    ('Boat Race in Bangladesh at Kaliganga River.ogv', '04 Dragon boat/Commons videos'),
    ('Rowing boat racing 8-man + cox.webm', '02 Rowing/Commons videos'),
    ("ROWING Women's Single Sculls Final - 28th Summer Universiade 2015 Gwangju.webm", '02 Rowing/Commons videos'),
    ("2011 Men's 8+ World Championships Start.webm", '02 Rowing/Commons videos'),
    ('Rowing competition on the Manning River.webm', '02 Rowing/Commons videos'),
    ('Bumps race Oxford 1999.ogv', '02 Rowing/Commons videos'),
    ('Gig-Rowing-Tom-Corser-2005.ogv', '02 Rowing/Commons videos'),
    ('Rowing-Crew-Coordination-Dynamics-at-Increasing-Stroke-Rates-pone.0133527.s002.ogv', '02 Rowing/Commons videos'),
    ('Rowing-Crew-Coordination-Dynamics-at-Increasing-Stroke-Rates-pone.0133527.s003.ogv', '02 Rowing/Commons videos'),
    ('Varsity op de Bosbaan Weeknummer 38-20 - Open Beelden - 57032.ogv', '02 Rowing/Commons videos'),
    ('Europese kampioenschappen roeien op de amstel-507680.ogv', '02 Rowing/Commons videos'),
    ('Roeiwedstrijden hollandia-524009.ogv', '02 Rowing/Commons videos'),
    ('THE HEAD OF THE RIVER-PGM4011565.webm', '02 Rowing/Commons videos'),
    ('NATIONALE ROEIKAMPIOENSCHAPPEN-PGM4011580.webm', '02 Rowing/Commons videos'),
    ('VARSITY 1939-PGM4011571.webm', '02 Rowing/Commons videos'),
    ('Roeiwedstrijd varsity.webm', '02 Rowing/Commons videos'),
    ('2005 AuSable River Canoe Marathon Finish.ogv', '03 Canoe sprint and kayak/Commons videos'),
    ('Mens Solo Beach sprint Final Genoa 2014.webm', '03 Canoe sprint and kayak/Commons videos'),
]

# Searches run on Commons at download time, to catch files added after this script was written.
# (query, folder, words a title must contain, at least one)
COMMONS_SEARCHES = [
    ("nehru trophy OR vallam OR chundan OR snakeboat OR NTBR OR punnamada", "01 Snake boat races (Kerala)/Commons videos",
     ("nehru", "vallam", "chundan", "snake", "ntbr", "punnamada", "veppu", "iruttukuthi", "boat race", "\u0d35\u0d33\u0d4d\u0d33")),
    ("dragon boat OR drachenboot OR \u9f8d\u821f", "04 Dragon boat/Commons videos", ("dragon", "drachenboot", "\u9f8d\u821f")),
    ("rowing regatta OR roeiwedstrijd OR roeien OR sculls", "02 Rowing/Commons videos", ("rowing", "regatta", "roei", "scull", "varsity", "head of the river")),
    ("canoe sprint OR kayak race OR kanu regatta OR kano", "03 Canoe sprint and kayak/Commons videos", ("canoe", "kayak", "kanu", "kano")),
]

# archive.org items checked Dec 17 2026 (license as the uploader set it). The script re-reads each
# item's license at download time and skips it if it is no longer Creative Commons or public domain.
# NC = non-commercial only (fine for research), ND = don't share edited copies.
ARCHIVE_ITEMS = [
    ("DragonBoatRacing", "04 Dragon boat/archive.org videos"),
    ("AlphaVideoDragonBoatRacingVideo", "04 Dragon boat/archive.org videos"),
    ("AlanZimmermanWilsonHighSchool2004DragonBoatFinals", "04 Dragon boat/archive.org videos"),
    ("PurpleMotes-2008WashingtonDCDragonBoatFestival876", "04 Dragon boat/archive.org videos"),
    ("gemdragonboatfestival2006", "04 Dragon boat/archive.org videos"),
    ("dragon-boat-races-83", "04 Dragon boat/archive.org videos"),
    ("Dragon-boatFestivalInAnurbanVillageOfGuangzhou", "04 Dragon boat/archive.org videos"),
    ("Flickr-8897423634", "04 Dragon boat/archive.org videos"),
    ("tannerherriottOCUHeadoftheOklahomaCentennialRegatta", "02 Rowing/archive.org videos"),
    ("mihsregatta2021", "02 Rowing/archive.org videos"),
    ("OaklandW1950", "02 Rowing/archive.org videos"),
    ("loc-film-00564553-boat-race", "02 Rowing/archive.org videos"),
    ("Yewenyi-GeelongRegatta2005332", "02 Rowing/archive.org videos"),
    ("WillCrowSLOUGHREGATTA2007", "03 Canoe sprint and kayak/archive.org videos"),
    ("WillCrowCOLUMBIASLOUGHREGATTA2007", "03 Canoe sprint and kayak/archive.org videos"),
]
ARCHIVE_SEARCH = ("saarbrucken kanu regatta 1933", "03 Canoe sprint and kayak/archive.org videos")

# Mixkit clips under the Mixkit Free License (free for any use, no attribution needed).
# Other Mixkit rowing clips (49045, 49046, 49047, 13931) are under the Restricted License
# (personal use only), so they are not downloaded here.
MIXKIT_FREE = [
    (40742, "people-rowing-in-a-city-river", "02 Rowing/Mixkit videos"),
    (40728, "rowing-under-a-large-bridge", "02 Rowing/Mixkit videos"),
]
VIDEO_PICK = (".mp4", ".webm", ".ogv", ".mkv", ".mov", ".avi", ".mpeg", ".mpg")


PAPERS = [
    ("arXiv_2602.22941_canoe_sprint_velocity_and_stroke_rate_from_video.pdf", "https://arxiv.org/pdf/2602.22941"),
    ("Young_2021_rowing_eights_speed_from_video_Univ_Reading.pdf", "https://ojhavk.github.io/data/Student_Projects/UG/2020_21_Rob_Young.pdf"),
    ("ARrow_EuroVis_2023_stroke_rate_from_pose.pdf", "https://diglib7.eg.org/bitstream/handle/10.2312/evs20231046/073-077.pdf"),
]


def get_json(params, tries=4):
    params = dict(params, format="json", formatversion="2")
    url = API + "?" + urllib.parse.urlencode(params)
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)
        except Exception as e:  # network hiccup or rate limit
            wait = 5 * (i + 1)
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


def download(url, path, max_bytes=None):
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
    man = os.path.join(args.out, "00 Index and tools", "commons_manifest.csv")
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


def pexels_file_url(vid, key):
    """With a free Pexels API key, ask the API for the best file up to 1920 px wide."""
    req = urllib.request.Request("https://api.pexels.com/videos/videos/" + vid,
                                 headers={"Authorization": key, "User-Agent": UA})
    with urllib.request.urlopen(req, timeout=60) as r:
        data = json.loads(r.read().decode("utf-8"))
    files = [f for f in data.get("video_files", []) if (f.get("width") or 0) <= 1920]
    files.sort(key=lambda f: f.get("width") or 0, reverse=True)
    return (files[0]["link"] if files else None), data.get("user", {}).get("name", "")


def do_pexels(args):
    key = os.environ.get("PEXELS_API_KEY", "").strip()
    man = os.path.join(args.out, "00 Index and tools", "pexels_manifest.csv")
    os.makedirs(os.path.dirname(man), exist_ok=True)
    with open(man, "w", newline="", encoding="utf-8") as mf:
        w = csv.writer(mf)
        w.writerow(["id", "page", "saved_as", "author", "license", "status"])
        for vid, slug, folder in PEXELS_VIDEOS:
            page = "https://www.pexels.com/video/%s-%s/" % (slug, vid)
            path = os.path.join(args.out, folder, "Pexels videos", "%s-%s.mp4" % (slug, vid))
            author, status = "", ""
            if args.dry_run:
                status = "dry run"
            else:
                try:
                    if key:
                        url, author = pexels_file_url(vid, key)
                    else:
                        url = "https://www.pexels.com/download/video/%s/" % vid
                    status = download(url, path, args.max_video_mb * 1024 * 1024) if url else "no file"
                except Exception as e:
                    status = "error: %s" % e
                time.sleep(1)
            print(status, slug)
            w.writerow([vid, page, path, author, "Pexels License", status])


def write_manifest(args, name, rows):
    man = os.path.join(args.out, "00 Index and tools", name)
    os.makedirs(os.path.dirname(man), exist_ok=True)
    keys = list(rows[0].keys()) if rows else ["file"]
    with open(man, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)
    print(f"Manifest: {man} ({len(rows)} rows)")


def commons_search(query, limit=100):
    d = get_json({"action": "query", "list": "search", "srnamespace": 6, "srlimit": limit,
                  "srsearch": "filetype:video " + query})
    return [h["title"] for h in d.get("query", {}).get("search", [])]


def do_commons_files(args):
    """Named Commons videos, plus Commons searches run now, saved next to the category downloads."""
    want = [("File:" + n, folder) for n, folder in COMMONS_FILES]
    for query, folder, words in COMMONS_SEARCHES:
        try:
            hits = commons_search(query)
            time.sleep(2)
        except Exception as e:
            print("  Commons search failed:", query, e)
            continue
        hits = [t for t in hits if any(w in t.lower() for w in words)]
        if not folder.startswith(KERALA_PREFIX):
            hits = hits[: args.max_per_category]
        want += [(t, folder) for t in hits]
    seen, rows = set(), []
    want = [(t, f) for t, f in want if not (t in seen or seen.add(t))]
    info = file_info([t for t, _ in want])
    for t, folder in want:
        ii = info.get(t)
        if not ii:
            rows.append({"file": t, "folder": folder, "status": "not found on Commons", "license": "", "author": "", "page": ""})
            continue
        md = ii.get("extmetadata", {})
        lic = strip_html(md.get("LicenseShortName", {}).get("value", ""))
        path = os.path.join(args.out, folder, safe_name(t))
        if not FREE_LICENSE_PAT.search(lic):
            status = "skipped: license unclear (" + lic + ")"
        elif args.dry_run:
            status = "dry run"
        else:
            try:
                status = download(ii["url"], path, args.max_video_mb * 1024 * 1024)
            except Exception as e:
                status = "error: " + str(e)
        print(f"  {status:10} {t}")
        rows.append({"file": t, "folder": folder, "status": status, "license": lic,
                     "author": strip_html(md.get("Artist", {}).get("value", "")),
                     "page": ii.get("descriptionurl", "")})
    write_manifest(args, "commons_named_files_manifest.csv", rows)


ARCHIVE_FREE = re.compile(r"creativecommons\.org/(licenses|publicdomain)/", re.I)


def archive_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode("utf-8"))


def archive_pick(files):
    vids = [f for f in files if f.get("name", "").lower().endswith(VIDEO_PICK)]
    mp4 = [f for f in vids if f["name"].lower().endswith(".mp4")]
    pool = mp4 or vids
    return max(pool, key=lambda f: int(f.get("size") or 0)) if pool else None


def do_archive(args):
    items = list(ARCHIVE_ITEMS)
    q, folder = ARCHIVE_SEARCH
    try:
        url = "https://archive.org/advancedsearch.php?" + urllib.parse.urlencode(
            {"q": q + " AND mediatype:movies", "fl[]": "identifier", "rows": 5, "output": "json"})
        for doc in archive_json(url)["response"]["docs"]:
            items.append((doc["identifier"], folder))
    except Exception as e:
        print("  archive.org search failed:", e)
    rows = []
    for ident, folder in items:
        row = {"item": ident, "folder": folder, "file": "", "license": "", "status": "",
               "page": "https://archive.org/details/" + ident}
        try:
            meta = archive_json("https://archive.org/metadata/" + ident)
            md = meta.get("metadata", {})
            lic = md.get("licenseurl", "")
            if isinstance(lic, list):
                lic = lic[0]
            row["license"] = lic
            f = archive_pick(meta.get("files", []))
            if not ARCHIVE_FREE.search(lic or ""):
                row["status"] = "skipped: no Creative Commons or public domain license"
            elif not f:
                row["status"] = "no video file"
            else:
                row["file"] = f["name"]
                dl = "https://archive.org/download/%s/%s" % (ident, urllib.parse.quote(f["name"]))
                path = os.path.join(args.out, folder, ident + "__" + re.sub(r'[\\/:*?"<>|]', "_", os.path.basename(f["name"])))
                row["status"] = "dry run" if args.dry_run else download(dl, path, args.max_video_mb * 1024 * 1024)
        except Exception as e:
            row["status"] = "error: %s" % e
        print(f"  {row['status'][:30]:30} archive.org {ident}")
        rows.append(row)
        time.sleep(1)
    write_manifest(args, "archive_manifest.csv", rows)


def do_mixkit(args):
    rows = []
    for vid, slug, folder in MIXKIT_FREE:
        url = "https://assets.mixkit.co/videos/%d/%d-720.mp4" % (vid, vid)
        path = os.path.join(args.out, folder, "%s-%d.mp4" % (slug, vid))
        try:
            status = "dry run" if args.dry_run else download(url, path, args.max_video_mb * 1024 * 1024)
        except Exception as e:
            status = "error: %s" % e
        print(f"  {status:10} mixkit {slug}")
        rows.append({"id": vid, "page": "https://mixkit.co/free-stock-video/%s-%d/" % (slug, vid),
                     "saved_as": path, "license": "Mixkit Free License", "status": status})
    write_manifest(args, "mixkit_manifest.csv", rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--max-video-mb", type=int, default=400)
    ap.add_argument("--max-per-category", type=int, default=80)
    ap.add_argument("--no-images", action="store_true")
    ap.add_argument("--no-pexels", action="store_true", help="skip the Pexels stock clips")
    ap.add_argument("--no-archive", action="store_true", help="skip the archive.org videos")
    ap.add_argument("--no-mixkit", action="store_true", help="skip the Mixkit clips")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    try:
        do_commons(args)
    except Exception as e:
        print('Commons step failed, going on:', e)
    try:
        do_commons_files(args)
    except Exception as e:
        print('Commons named-files step failed, going on:', e)
    if not args.no_archive:
        do_archive(args)
    if not args.no_mixkit:
        do_mixkit(args)
    if not args.no_pexels:
        do_pexels(args)
    do_roboflow(args)
    do_papers(args)
    print("Done.")


if __name__ == "__main__":
    main()
