# Google Drive data folder

The downloaded **data only** (videos, image datasets, paper PDFs) lives in Google Drive, account piyushxdev: **"Boat speed project - race videos and data"**. Everything else (scripts, source indexes, race facts, checklists, notes) lives in this repo.

## Layout

| Drive folder | Contents | Status (2026-12-17) |
|---|---|---|
| `01 Snake boat races (Kerala)` | Wikimedia Commons race videos (license and author per video: [`manifests/commons_manifest_kerala_videos.csv`](manifests/commons_manifest_kerala_videos.csv)) | Videos not downloaded yet, see the [roadmap](../README.md#️-data-collection-roadmap) |
| `02 Rowing` | Commons / Pexels / archive.org rowing race videos | Empty |
| `03 Canoe sprint and kayak` | Canoe sprint and kayak race videos | Empty |
| `04 Dragon boat` | Dragon boat race videos | Empty |
| `05 Datasets` | Roboflow datasets, YOLOv8 format | 5 datasets downloaded |
| `06 Papers` | Open-access paper PDFs | 2 papers (split into page ranges) |

### `05 Datasets`

| Dataset | Images | License | Files |
|---|---|---|---|
| dragonwork / dragon-boats v32 | 3,657 | CC BY 4.0 | 31 chunk zips |
| william-laverty-kqauo / rowing-boats v2 | 2,795 | CC BY 4.0 | 15 chunk zips |
| cobras / boat-detection-ltkwt v5 | 747 | Public Domain | 9 chunk zips |
| studies-imjw8 / kayak-detection v1 | 67 | CC BY 4.0 | 1 zip |
| srt-dpanj / vessel-segmentation v2 | 120 | CC BY 4.0 | 1 zip (PNG semantic masks) |

Files uploaded through the Drive connector are capped at ~7 MB, so big datasets were repacked with [`scripts/chunk_dataset.py`](scripts/chunk_dataset.py) into self-contained zips (each has `data.yaml` and whole image/label pairs). **Unzip all chunks of one dataset into the same folder** to rebuild it. Checked: no files missing.

Files you upload yourself (browser or Google Drive for desktop) have no such limit, so videos should go in whole.

## Rule: data only

Drive holds data files only. Scripts, manifests, source indexes and notes go in this repo. When a script writes a manifest into the Drive folder (e.g. `00 Index and tools/commons_manifest.csv`), copy it to [`manifests/`](manifests/), commit, and delete it from Drive.

A second, empty folder layout made by another session ("Boat Race Speed Dataset", with per-category `manifest_*.json` lists) was removed on 2026-12-17; its lists are kept in [`manifests/boat_race_speed_dataset/`](manifests/boat_race_speed_dataset/).

## Not downloaded on purpose

YouTube and other streaming videos (race broadcasts, World Rowing, ICF): their terms don't allow downloading. They are listed in [`VIDEO_SOURCES.md`](VIDEO_SOURCES.md) Part B so you can ask the owners for footage.

## Why cloud sessions can't fill the video folders

Wikimedia Commons answers HTTP 429 (too many requests) to the cloud servers Claude runs on, for the API, the file server and a browser alike. Run the downloads on your own computer: see the [roadmap in the README](../README.md#️-data-collection-roadmap).
