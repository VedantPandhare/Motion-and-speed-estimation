# Motion and Speed Estimation for Snake Boat Races

Estimating boat speed, stroke rate and crew synchronisation in rowing/paddling races **from race video alone**, starting with Kerala's snake boat races (Vallam Kali / Chundan Vallam) and extending to other races worldwide.

> **Status (2026-12-17): Planning & data collection. Public boat datasets downloaded.** No code yet. See [Project status](#project-status).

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

**What's left to collect, step by step: [`data/DATA_COLLECTION_CHECKLIST.md`](data/DATA_COLLECTION_CHECKLIST.md).** Every source found so far (free vs. needs permission): [`data/VIDEO_SOURCES.md`](data/VIDEO_SOURCES.md). Downloaded data (videos, datasets, PDFs) lives only in the Google Drive folder *Boat speed project - race videos and data* ([`data/DRIVE_FOLDER.md`](data/DRIVE_FOLDER.md)); scripts, source indexes ([`data/source_index/`](data/source_index/)), race facts ([`data/RACE_FACTS.md`](data/RACE_FACTS.md)) and notes live in git.

All candidate footage, official results and related datasets are tracked in **[`data/project_tracker.xlsx`](data/project_tracker.xlsx)**:

| Sheet | Contents |
|---|---|
| Legend | How to fill in the workbook |
| Video Catalog | One row per candidate video: race, heat, camera type, cuts, landmarks, official time; auto-computes average speed |
| Race Results | Official times and course lengths per race/heat |
| Footage Sources | Where race footage and results come from |
| Related Work & Datasets | Papers and datasets to reuse |
| Milestones | Project plan and status |

### Public datasets (downloaded)

Used to pre-train the boat detector before fine-tuning on snake boat frames. All are CC BY 4.0 from Roboflow Universe, in YOLOv8 format. Images are **not** stored in git; fetch them with:

```bash
export ROBOFLOW_API_KEY=...      # free key from the Roboflow dashboard
python data/download_datasets.py # -> data/external/<name>/
```

| Dataset | Images (train / valid / test) | Classes | Why it matters |
|---|---|---|---|
| [Dragon Boats v44](https://universe.roboflow.com/dragonwork/dragon-boats) | 14,231 (12,439 / 1,200 / 592) | `head`, `tail` | Bow and stern boxes: exactly what the boat-length speed method needs |
| [Rowing Boats v2](https://universe.roboflow.com/william-laverty-kqauo/rowing-boats) | 2,795 (2,445 / 234 / 116) | `Rowing Boat` | General boat detector pre-training |
| [Rowing_by_PH v3](https://universe.roboflow.com/rowing-llkwt/rowing_by_ph) | 137 (132 / 3 / 2) | `Boat`, `Oar` | Oar boxes for stroke-rhythm experiments (small) |

Not available: *OldData* (Boat/Canoe/SUP/Person, 1,432 images) has no exportable version. The canoe sprint paper (Ziegler et al. 2026) has **no public data or code**. Its footage (4K, 25 fps; German Qualifiers 2023, 2023 World Championships Duisburg, 2024 World Cup Poznań) and 54 GPS/gyro tracks were collected with IAT Leipzig and the German Canoe Federation. The authors can be asked directly.

No public snake boat dataset exists, so that has to be built (Video Catalog).

**Most useful footage for speed:** a camera fixed in one spot on the bank (pans and zooms are fine), no cuts, a race with a published time, and fixed landmarks visible on the shore.
**Useful for training only:** handheld or moving-camera clips and close-ups. Good for detector and paddle-motion training, not for speed.

Main footage sources: Kerala Tourism video gallery (Nehru Trophy, Champions Boat League legs, aerial videos), ZEE5 (official Nehru Trophy 2025 highlights), Star Sports (CBL broadcast partner), and footage we film ourselves from fixed positions on the bank (phone, ≥ 60 fps).

## 6. Project status

| # | Milestone | Status |
|---|---|---|
| 0 | Problem definition & approach | ✅ Done |
| 1 | Literature & dataset survey; public boat datasets downloaded | ✅ Done |
| 2 | Video catalogue (target 30–50 candidate videos) | 🟡 In progress |
| 3 | Official results / course lengths / boat lengths collected | 🟡 In progress |
| 4 | Annotation protocol (bow/stern, landmark gates, stroke counts) | ⬜ Not started |
| 5 | Boat detector fine-tuned on snake boats | ⬜ Not started |
| 6 | Camera-motion estimation + landmark gate timing | ⬜ Not started |
| 7 | Speed estimation (boat-length method) + validation | ⬜ Not started |
| 8 | Homography method + fusion | ⬜ Not started |
| 9 | Stroke rate & synchronisation | ⬜ Not started |
| 10 | Generalise to other race types | ⬜ Not started |
| 11 | Write-up / paper | ⬜ Not started |

**Next actions**
1. Fill the Video Catalog to 30–50 entries; prioritise fixed-camera, cut-free race footage with official times.
2. Collect official times, course lengths and boat lengths for each catalogued race.
3. Ask the canoe sprint paper's authors (Leipzig) whether they can share data or code.
4. Baseline: train YOLO on Dragon Boats (head/tail) and test it on snake boat frames.
5. Plan filming from fixed positions on the bank at an upcoming race.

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
