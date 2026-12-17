"""Download the public Roboflow Universe datasets used to pre-train the boat detector.

Usage:
    export ROBOFLOW_API_KEY=...        # free key: Roboflow dashboard > Settings > API Keys
    python data/download_datasets.py            # all datasets
    python data/download_datasets.py dragon-boats

Datasets are saved (YOLOv8 format) to data/external/<name>/ — this folder is git-ignored.
All datasets below are licensed CC BY 4.0 (attribution required).
"""
import json, os, sys, time, urllib.request, zipfile
from pathlib import Path

DATASETS = {
    # name: (workspace/project, version)
    "dragon-boats": ("dragonwork/dragon-boats", 44),       # classes: head, tail (bow/stern)
    "rowing-boats": ("william-laverty-kqauo/rowing-boats", 2),  # class: Rowing Boat
    "rowing-by-ph": ("rowing-llkwt/rowing_by_ph", 3),      # classes: Boat, Oar
}
FORMAT = "yolov8"
OUT = Path(__file__).resolve().parent / "external"


def api(url, key):
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {key}"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.load(r)


def download(name, key):
    project, version = DATASETS[name]
    url = f"https://api.roboflow.com/{project}/{version}/{FORMAT}"
    for _ in range(60):  # Roboflow generates the export on first request
        info = api(url, key)
        link = info.get("export", {}).get("link")
        if link:
            break
        print(f"  {name}: export progress {info.get('progress', 0):.0%}")
        time.sleep(10)
    else:
        raise RuntimeError(f"{name}: export not ready")
    OUT.mkdir(parents=True, exist_ok=True)
    zpath = OUT / f"{name}.zip"
    print(f"  {name}: downloading {info['export'].get('size', 0):.0f} MB ...")
    urllib.request.urlretrieve(link, zpath)
    with zipfile.ZipFile(zpath) as z:
        z.extractall(OUT / name)
    zpath.unlink()
    print(f"  {name}: done -> {OUT / name}")


if __name__ == "__main__":
    key = os.environ.get("ROBOFLOW_API_KEY")
    if not key:
        sys.exit("Set ROBOFLOW_API_KEY first.")
    for n in sys.argv[1:] or DATASETS:
        download(n, key)
