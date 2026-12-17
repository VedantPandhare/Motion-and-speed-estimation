# Motion and Speed Estimation for Snake Boat Races

Estimating boat speed, stroke rate and crew synchronisation in rowing/paddling races **from race video alone**, starting with Kerala's snake boat races (Vallam Kali / Chundan Vallam) and extending to other races worldwide.

> **Status (2026-12-17): Data collection.** No model code yet. **Start with the roadmap below**: it is the only to-do list.

---

## 🗺️ Data collection roadmap

**Where things live**
- **Google Drive** (account piyushxdev): one folder, [**Boat speed project - race videos and data**](https://drive.google.com/drive/folders/1663-cv98vy-bJcpSSvYoTO2bGObKmaOq). **Data only**: videos, image datasets, paper PDFs.
- **This repo**: everything else. Scripts in [`data/scripts/`](data/scripts/), source lists in [`data/VIDEO_SOURCES.md`](data/VIDEO_SOURCES.md) and [`data/source_index/`](data/source_index/), license lists in [`data/manifests/`](data/manifests/), race times in [`data/RACE_FACTS.md`](data/RACE_FACTS.md).

### ✅ Step 0: Done

| What | Where |
|---|---|
| 5 labelled boat image datasets (~7,400 images): dragon boats, rowing boats, boat detection, kayaks, vessel segmentation. All CC BY 4.0 or Public Domain | Drive `05 Datasets` (big ones split into chunk zips: unzip all chunks of a dataset into **one** folder) |
| 2 papers: canoe sprint speed/stroke rate (arXiv 2602.22941), rowing eights speed (Young 2021) | Drive `06 Papers` |
| Source research: 135 free-to-download sources and 81 needing permission, with links and licenses | [`data/VIDEO_SOURCES.md`](data/VIDEO_SOURCES.md) |
| Download scripts written | [`data/scripts/`](data/scripts/) |
| Official NTBR finish times 2024–2026 and course lengths | [`data/RACE_FACTS.md`](data/RACE_FACTS.md) |
| Footage request emailed to the NTBR Society and Kerala Tourism (Dec 17) | waiting for reply |
| Searched Kaggle and Hugging Face: nothing usable | – |

### 👤 Step 1: Download the free videos (you, on your laptop)

Claude can't do this: Wikimedia blocks cloud servers (error 429). It must run on your computer.

- [ ] **Kerala snake boat videos** (17 videos, ~1.4 GB, all CC BY-SA 4.0). Easiest: open each `page` link in [`data/manifests/commons_manifest_kerala_videos.csv`](data/manifests/commons_manifest_kerala_videos.csv), click **Download** on the Commons page. Or in PowerShell:
  ```powershell
  powershell -ExecutionPolicy Bypass -File .\data\scripts\download_kerala_videos.ps1 -Contact "your email"
  ```
  (saves to `Desktop\Boat race videos\...`; re-run if it stops)
- [ ] **Upload** the videos to Drive `01 Snake boat races (Kerala)` by drag and drop on drive.google.com.
- [ ] **Rowing, canoe/kayak, dragon boat videos** (Commons, Pexels, archive.org; ~100 sources). First put your email in the `UA = ...` line (line 54) of [`data/scripts/fetch_free_boat_data_v3.py`](data/scripts/fetch_free_boat_data_v3.py), then:
  ```
  python data/scripts/fetch_free_boat_data_v3.py --out "C:\Users\<you>\Desktop\Boat race videos" --dry-run   # check list
  python data/scripts/fetch_free_boat_data_v3.py --out "C:\Users\<you>\Desktop\Boat race videos"
  ```
  Upload each category into Drive `02 Rowing`, `03 Canoe sprint and kayak`, `04 Dragon boat`. The script writes license lists into `00 Index and tools`: put those in `data/manifests/` in this repo (not on Drive).
- [ ] **2 missing papers**: ARrow EuroVis 2023 and Hildebrand ISBS (links in `VIDEO_SOURCES.md` → Papers). Download in the browser, upload to Drive `06 Papers`.

### 📩 Step 2: Get permission for YouTube / TV footage (you)

The full race broadcasts (best footage for speed) are on YouTube and TV sites. **Never download them without written permission.** All 81 are listed in [`data/VIDEO_SOURCES.md`](data/VIDEO_SOURCES.md) Part B with a *Who to ask* column.

- [ ] Follow up the Dec 17 emails: **Nehru Trophy Boat Race Society** (nehrutrophy.nic.in) and **Director of Tourism, Kerala**. Ask for raw race footage of NTBR 2024–2026 heats and finals.
- [ ] Email the **TV channels** that posted the NTBR full broadcasts on YouTube (43 Kerala sources).
- [ ] Optional: World Rowing / ICF / Olympics for rowing and canoe sprint footage (33 sources).
- [ ] Optional: ask the canoe sprint paper authors (Ziegler et al., IAT Leipzig) for their video + GPS data.
- [ ] When someone says yes: write it in the *Permission* column of `VIDEO_SOURCES.md`, then download and upload to Drive.

### 📏 Step 3: Ground-truth numbers (you)

Needed to check if the model's speeds are right. Fill [`data/project_tracker.xlsx`](data/project_tracker.xlsx) and [`data/RACE_FACTS.md`](data/RACE_FACTS.md).

- [ ] Finish time of every race/heat you have video of.
- [ ] Exact course length per venue (ask NTBR Society; CBL venues from Kerala Tourism).
- [ ] Length of each snake boat seen in the videos.
- [ ] For each video: fixed camera or not, camera cuts, visible shore landmarks, fps (sheet *Video Catalog*).

### 🎥 Step 4: Film your own footage (you, at the next race)

The most useful data of all.

- [ ] Tripod on the bank at fixed spots with landmarks in view (posts, pavilions, buildings).
- [ ] Phone at **60 fps or more**, no zooming during a pass, no cuts.
- [ ] Note place, time and which heat/boats are in each clip.
- [ ] If possible, a GPS logger on one boat for true speed.

### 🔜 After data collection

Annotate bow/stern passes and stroke counts → fine-tune boat detector → speed and stroke-rate pipeline (see sections 3 and 6).

### Rules
- Download only free licenses (CC BY, CC BY-SA, CC0, Public Domain, Pexels/Mixkit). Credit the author for CC BY / CC BY-SA.
- No YouTube or TV downloads without permission.
- Drive = data only. Everything else goes in this repo.

---

## 1. Motivation

- On-boat GPS / IMU sensors are rarely available for every boat, are logistically hard to fit on 100+ paddler snake boats, and do not exist for historical races.
- Race video *is* widely available, so a video-only pipeline could analyse past and present races at no cost to teams.
- A 2026 study on canoe sprint (Ziegler et al., [arXiv:2602.22941](https://arxiv.org/abs/2602.22941)) reconstructed velocity and stroke rate from panned and zoomed shore video with ~1.1% velocity error (MAPE) vs GPS. It relied on the **regular buoy grid** of canoe sprint courses to estimate homographies.
- Snake boat races have **no buoy grid**, **much larger crews** (~80–120 paddlers in a 30–40 m boat), and footage that **pans, zooms and cuts** heavily. No system exists for them yet. This project aims to be the first.

## 2. Goals

1. **Boat speed**: per-boat speed over the race, from video.
2. **Stroke rate**: strokes per minute for each boat.
3. **Crew synchronisation**: how in-phase the paddlers are along the length of the boat.
4. **Validation**: compare against official finish times and course lengths (average speed), plus hand-timed landmark passes.
5. **Generalisation**: extend later to other races (dragon boat, rowing, canoe sprint).

### Non-goals (for now)
- Real-time / live broadcast overlays.
- Footage from a moving camera (drone or chase boat). Supported later, if at all.

### Anti-goals
- A system that matches the average speed but gives wrong speeds during the race (errors that cancel out). Results within a race must be validated too, not only the average.

## 3. Proposed approach

### 3.1 Boat detection & tracking
- Detector: YOLO (v8 or newer), fine-tuned on snake boat frames. Bootstrap from public boat / dragon boat / rowing datasets (see spreadsheet, *Related Work & Datasets* sheet).
- Tracker: ByteTrack / BoT-SORT for consistent boat IDs across frames.
- Detect **bow and stern** (keypoints or a segmentation mask) as well as the box.

### 3.2 Speed: primary method, "boat as its own ruler"
- A snake boat's length `L` is known (measure or obtain per boat).
- For a camera that **pans/zooms but does not move**, the line of sight to any fixed shore object (post, pavilion, tree, building) is a fixed line in the world.
- Time from the bow crossing that line to the stern crossing it = `Δt`. Then **`v = L / Δt`**, regardless of pan, zoom or viewing angle.
- Any fixed object on the shore works as a timing gate, so no buoys are needed.
- Camera motion is estimated from shore features (optical flow / feature matching on background), so landmarks can be followed as the camera pans.

### 3.3 Speed: secondary method, homography
- Where enough known course points are visible (start/finish lines, marker posts, known shore features), estimate a homography image → course plane and track boat position directly.
- Used to fill gaps between landmark gates and to cross-check method 3.2.

### 3.4 Fusion
- Each speed reading carries a **confidence** (gate geometry, detection quality, visibility of bow and stern).
- Readings are combined into a speed-vs-distance profile per boat (e.g. a smoothing / Kalman filter), then compared with the official average speed.

### 3.5 Stroke rate & synchronisation
- **Primary:** the rhythm of paddle motion along the hull, measured in sections (bow → stern) using optical flow / periodicity analysis. Robust when paddlers are only a few pixels tall.
  - Stroke rate = dominant frequency.
  - Synchronisation = phase spread across sections (and its variation over time).
- **Secondary:** pose estimation (e.g. RTMPose / ViTPose / YOLO-pose) on wrists and arms, used only on **close-up shots** where individual paddlers are resolvable.

### 3.6 Validation
| Check | What it validates |
|---|---|
| Official finish time + course length → average speed | Whole-race average |
| Hand-timed bow/stern passes at landmarks (annotation tool) | Speed during the race |
| Manual stroke counting over 10–20 s windows | Stroke rate |
| GPS logger on a boat (if it can be arranged for even one race) | Ground truth (best possible) |

## 4. Known challenges
- Heavy **pan/zoom and camera cuts** in broadcast footage, so long stretches from a single camera are rare.
- **No regular buoys**: few known points on the course.
- **Very large crews**: tiny, overlapping paddlers; pose estimation is unreliable at broadcast distance.
- **Splashes, crowds, other boats** cause occlusion.
- **Variable frame rate / compression** in online footage: timing accuracy depends on the true fps.
- Boat lengths differ between boats, so `L` must be known for each boat.

## 5. Data

See the **[Data collection roadmap](#️-data-collection-roadmap)** at the top. Details: [`data/DRIVE_FOLDER.md`](data/DRIVE_FOLDER.md) (what is in Drive), [`data/VIDEO_SOURCES.md`](data/VIDEO_SOURCES.md) (all sources), [`data/project_tracker.xlsx`](data/project_tracker.xlsx) (video catalog, race results, milestones). [`data/download_datasets.py`](data/download_datasets.py) re-downloads Roboflow datasets into `data/external/` (git-ignored) if you set `ROBOFLOW_API_KEY`.

**Most useful footage for speed:** a camera fixed in one spot on the bank (pans and zooms are fine), no cuts, a race with a published time, and fixed landmarks visible on the shore.

## 6. Project status

| # | Milestone | Status |
|---|---|---|
| 0 | Problem definition & approach | ✅ Done |
| 1 | Literature & dataset survey; public boat datasets downloaded (in Drive) | ✅ Done |
| 2 | Free race videos downloaded to Drive (roadmap step 1) | 🟡 Waiting on manual download |
| 3 | Official results / course lengths / boat lengths collected | 🟡 In progress |
| 4 | Annotation protocol (bow/stern, landmark gates, stroke counts) | ⬜ Not started |
| 5 | Boat detector fine-tuned on snake boats | ⬜ Not started |
| 6 | Camera-motion estimation + landmark gate timing | ⬜ Not started |
| 7 | Speed estimation (boat-length method) + validation | ⬜ Not started |
| 8 | Homography method + fusion | ⬜ Not started |
| 9 | Stroke rate & synchronisation | ⬜ Not started |
| 10 | Generalise to other race types | ⬜ Not started |
| 11 | Write-up / paper | ⬜ Not started |

**Next actions:** see the [Data collection roadmap](#️-data-collection-roadmap).

## 7. Planned tech stack
Python · PyTorch · Ultralytics YOLO · ByteTrack/BoT-SORT · OpenCV (optical flow, feature matching, homography) · MMPose/RTMPose or YOLO-pose · NumPy/SciPy (signal processing) · pandas.

## 8. References
- Ziegler et al. (2026). *Velocity and stroke rate reconstruction of canoe sprint team boats based on panned and zoomed video recordings.* [arXiv:2602.22941](https://arxiv.org/abs/2602.22941)
- Woinoski & Bajić. *Swimmer Stroke Rate Estimation From Overhead Race Video.* [arXiv:2104.12056](https://arxiv.org/abs/2104.12056)
- SwimTrack challenge. [CEUR-WS Vol-3583, paper 38](https://ceur-ws.org/Vol-3583/paper38.pdf)
- Video-based stroke synchronisation in crew kayaking: [PMC7739771](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC7739771/)
- [Nehru Trophy Boat Race (Wikipedia)](https://en.wikipedia.org/wiki/Nehru_Trophy_Boat_Race) · [Champions Boat League (Wikipedia)](https://en.wikipedia.org/wiki/Champions_Boat_League)

## License
See [LICENSE](LICENSE).
