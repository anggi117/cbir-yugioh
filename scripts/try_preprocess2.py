"""Deteksi + penyempurnaan model pada semua sampel; simpan overlay dan lembar kontak."""
from pathlib import Path

import cv2
import numpy as np

from cbir.config import DATA
from cbir.preprocess import detect_and_rectify

OUT = DATA / "out2"
OUT.mkdir(parents=True, exist_ok=True)
tiles = []
for p in sorted(Path("data/samples").glob("*.webp")):
    img = cv2.imread(str(p))
    res = detect_and_rectify(img)
    vis = img.copy()
    print(p.name, "->", [(round(r["score"], 2), tuple(round(x, 2) for x in r["scale"])) for r in res[:4]])
    for i, r in enumerate(res[:4]):
        cv2.polylines(vis, [r["quad"].astype(np.int32)], True, (0, 255, 0) if i == 0 else (0, 200, 255), 3)
    cv2.imwrite(str(OUT / f"{p.stem}_detect.png"), vis)
    if res:
        best = res[0]
        cv2.imwrite(str(OUT / f"{p.stem}_card.png"), best["card"])
        card = best["card"].copy()
        x, y, w, h = (0.1187, 0.1816, 0.7638, 0.5241)
        H, W = card.shape[:2]
        cv2.rectangle(card, (int(x * W), int(y * H)), (int((x + w) * W), int((y + h) * H)), (0, 0, 255), 2)
        tiles.append(cv2.resize(card, (295, 430)))
if tiles:
    cols = 5
    while len(tiles) % cols:
        tiles.append(np.zeros_like(tiles[0]))
    rows = [np.hstack(tiles[i:i + cols]) for i in range(0, len(tiles), cols)]
    cv2.imwrite(str(OUT / "contact_sheet.png"), np.vstack(rows))
