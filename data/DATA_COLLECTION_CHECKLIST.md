# Data collection checklist

What still has to be done **by hand on your own computer** to finish collecting data, in priority order (Kerala snake boats first). Tick items off as you go and commit this file.

- Drive folder (account piyushxdev): **"Boat speed project - race videos and data"**
- Full source list with links and licenses: [`VIDEO_SOURCES.md`](VIDEO_SOURCES.md)
- What is in the Drive folder: [`DRIVE_FOLDER.md`](DRIVE_FOLDER.md). Drive holds data only; scripts and notes are in this repo.
- Last updated: 2026-12-17

## Already done (no action needed)

- [x] Roboflow datasets in Drive `05 Datasets`: dragon boats v32 (3,657 images, CC BY 4.0), rowing boats v2 (2,795, CC BY 4.0), boat detection v5 (747, Public Domain), kayak detection v1 (67, CC BY 4.0), vessel segmentation v2 (120, CC BY 4.0). Large ones are split into chunk zips: unzip all chunks of one dataset into **one** folder.
- [x] Papers in Drive `06 Papers`: arXiv 2602.22941 (canoe sprint velocity and stroke rate) and Young 2021 (rowing eights speed), split into page ranges.
- [x] License list of the 17 Kerala Commons videos: Drive `01 Snake boat races (Kerala)/commons_manifest_kerala_videos.csv` (all CC BY-SA 4.0, ~1.4 GB).
- [x] Kaggle searched: no usable race footage or race-time data (only medal tables).
- [x] Hugging Face searched: nothing usable.

## Why the rest is manual

Wikimedia Commons refuses downloads from cloud servers (HTTP 429), so Claude's cloud sessions can't fetch the videos. Your own laptop can. Wikimedia also wants scripts to send **contact info** in the User-Agent: without it you may also get 429 at home.

## 1. Kerala snake boat videos (do first)

- [ ] Run the Kerala downloader in PowerShell (script in this repo: [`scripts/download_kerala_videos.ps1`](scripts/download_kerala_videos.ps1)):
  ```powershell
  powershell -ExecutionPolicy Bypass -File .\data\scripts\download_kerala_videos.ps1 -Contact "your email or GitHub URL"
  ```
  Saves to `Desktop\Boat race videos\01 Snake boat races (Kerala)`. Re-run it if it stops; it skips finished files.
- [ ] If it keeps failing with 429: download by hand. Open each `page` link in [`manifests/commons_manifest_kerala_videos.csv`](manifests/commons_manifest_kerala_videos.csv) and click **Download** on the Commons page.
- [ ] Check all 17 videos play (one of them, *Wiki Loves Onam 2024*, is ~800 MB).
- [ ] Upload them to Drive `01 Snake boat races (Kerala)` (drag and drop on drive.google.com, or save into the Google Drive for desktop folder).
- [ ] Also get the 2 extra Kerala clips listed in `VIDEO_SOURCES.md` but not in the manifest: *PunnamadaStartingpointBridge.webm* and *Sree Narayana Jayanthi Boat Race (Wiki Loves Onam 2024)*.
- [ ] Download the 4 Pexels snake boat stock clips (links in `VIDEO_SOURCES.md`, Pexels License: free, no attribution).
- [ ] Optional: Kerala Commons photos (~490, categories *Vallam Kali* / *Chundan Vallam*) for detector training.

## 2. Other race videos (rowing, canoe, dragon boat)

Use [`scripts/fetch_free_boat_data_v3.py`](scripts/fetch_free_boat_data_v3.py) (the most complete script: Commons, Pexels, archive.org, Mixkit). Older versions are in `scripts/old/`.

- [ ] Open the script and change the `UA = ...` line (line 54) to include your contact, e.g.
  `UA = "BoatSpeedDatasetCollector/1.0 (computer-vision research; contact: YOUR_EMAIL)"`
- [ ] Do a dry run first to see what it will fetch:
  `python data/scripts/fetch_free_boat_data_v3.py --out "<Drive folder>" --dry-run`
- [ ] Run it for real (drop `--dry-run`). It writes license manifests to `00 Index and tools` inside `--out`: copy them into `data/manifests/` in this repo and commit them, then delete them from Drive.
- [ ] Check the counts against `VIDEO_SOURCES.md` Part A: dragon boat 31, rowing 46, canoe/kayak 25 sources.
- [ ] Note: archive.org items marked **ND** must not be shared edited; **NC** is fine for research only.

## 3. Papers still missing

- [ ] ARrow, EuroVis 2023 (stroke rate from pose): diglib.eg.org was down (502). Retry later.
- [ ] Hildebrand et al., ISBS (rowing videogrammetry): link in `VIDEO_SOURCES.md`.
- [ ] Email the canoe sprint paper authors (Ziegler et al., IAT Leipzig) asking for data or code.

## 4. Permission requests (footage you can't download yet)

`VIDEO_SOURCES.md` Part B lists 81 watch-only sources (43 Kerala). The full TV broadcasts are the best footage for speed, so these matter.

- [ ] Follow up on the Dec 17 emails to the **Nehru Trophy Boat Race Society** and the **Director of Tourism, Kerala** (no reply yet).
- [ ] Ask the TV channels that uploaded the NTBR 2024 / 2025 / 2026 full broadcasts on YouTube.
- [ ] Record every answer in the *Permission* column of `VIDEO_SOURCES.md` before using a clip.

## 5. Ground truth for validation

Fill these in `project_tracker.xlsx` (sheets *Race Results* and *Video Catalog*) and [`RACE_FACTS.md`](RACE_FACTS.md).

- [ ] Official finish times for every race/heat you have video of (NTBR 2024, 2025, 2026 heats and finals).
- [ ] Course length for each venue (Punnamada NTBR course, CBL venues).
- [ ] Boat length of each snake boat that appears in the videos (needed for the `v = L / Δt` method).
- [ ] For each downloaded video, add a row to *Video Catalog*: fixed camera or not, cuts, visible shore landmarks, fps.

## 6. Own footage (best data for speed)

- [ ] Pick fixed spots on the bank at the next race with visible landmarks (posts, pavilions, buildings).
- [ ] Film on a tripod, phone at **60 fps or more**, no zoom changes during a pass, no cuts.
- [ ] Note the location, time and which boats/heats are in each clip.
- [ ] If possible, put a GPS logger on one boat for a true ground-truth speed.

## Credits

Every Commons video here is CC BY-SA 4.0: credit the author (listed in the manifests) when you publish anything that shows the footage.
