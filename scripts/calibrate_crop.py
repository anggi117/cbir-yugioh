"""Kalibrasi kotak artwork: cocokkan image_url_cropped ke image_url (template matching multi-skala).

Hasil: koordinat relatif (x, y, w, h) terhadap kartu penuh, dirangkum per frame_type.
"""
import json
import sys
from collections import defaultdict

import cv2
import numpy as np

from cbir.config import DATA, IMG_CROPPED, IMG_FULL
from cbir.db import connect

PER_FRAME = int(sys.argv[1]) if len(sys.argv) > 1 else 30


def locate(full: np.ndarray, crop: np.ndarray):
    """Kembalikan (x, y, w, h, skor) relatif pada kartu penuh."""
    H, W = full.shape[:2]
    g_full = cv2.cvtColor(full, cv2.COLOR_BGR2GRAY)
    g_crop = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY)
    # kasar -> halus pada lebar relatif crop terhadap kartu (0.70..0.95)
    best = (-1, None)
    for rel_w in np.arange(0.70, 0.96, 0.02):
        tw = int(round(rel_w * W))
        th = int(round(tw * crop.shape[0] / crop.shape[1]))
        if th >= H or tw >= W:
            continue
        t = cv2.resize(g_crop, (tw, th), interpolation=cv2.INTER_AREA)
        res = cv2.matchTemplate(g_full, t, cv2.TM_CCOEFF_NORMED)
        _, mx, _, loc = cv2.minMaxLoc(res)
        if mx > best[0]:
            best = (mx, (loc[0], loc[1], tw, th))
    lo = best[1][2] / W
    for rel_w in np.arange(lo - 0.02, lo + 0.021, 0.004):
        tw = int(round(rel_w * W))
        th = int(round(tw * crop.shape[0] / crop.shape[1]))
        if th >= H or tw >= W:
            continue
        t = cv2.resize(g_crop, (tw, th), interpolation=cv2.INTER_AREA)
        res = cv2.matchTemplate(g_full, t, cv2.TM_CCOEFF_NORMED)
        _, mx, _, loc = cv2.minMaxLoc(res)
        if mx > best[0]:
            best = (mx, (loc[0], loc[1], tw, th))
    x, y, w, h = best[1]
    return x / W, y / H, w / W, h / H, best[0]


def main() -> None:
    con = connect()
    rows = con.execute(
        "SELECT i.image_id, c.frame_type FROM card_image i JOIN card c USING(passcode) "
        "WHERE c.is_pendulum=0 AND i.artwork_index=0 ORDER BY i.image_id").fetchall()
    by_frame = defaultdict(list)
    for r in rows:
        if (IMG_FULL / f"{r['image_id']}.jpg").exists() and (IMG_CROPPED / f"{r['image_id']}.jpg").exists():
            if len(by_frame[r["frame_type"]]) < PER_FRAME:
                by_frame[r["frame_type"]].append(r["image_id"])
    summary = {}
    for frame, ids in by_frame.items():
        vals = []
        for iid in ids:
            full = cv2.imread(str(IMG_FULL / f"{iid}.jpg"))
            crop = cv2.imread(str(IMG_CROPPED / f"{iid}.jpg"))
            if full is None or crop is None:
                continue
            vals.append(locate(full, crop))
        a = np.array(vals)
        summary[frame] = {
            "n": len(vals),
            "median_xywh": [round(float(v), 4) for v in np.median(a[:, :4], axis=0)],
            "std_xywh": [round(float(v), 4) for v in a[:, :4].std(axis=0)],
            "min_score": round(float(a[:, 4].min()), 3),
            "median_score": round(float(np.median(a[:, 4])), 3),
        }
        print(frame, summary[frame], flush=True)
    (DATA / "crop_calibration.json").write_text(json.dumps(summary, indent=1), encoding="utf8")


if __name__ == "__main__":
    main()
