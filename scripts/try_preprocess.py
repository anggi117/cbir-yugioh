"""Uji coba deteksi + rektifikasi pada foto sampel; simpan overlay ke data/out/."""
from pathlib import Path

import cv2
import numpy as np

from cbir.config import DATA
from cbir.preprocess import crop_artwork, find_card_quads, warp_card

OUT = DATA / "out"


def main(paths) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for p in paths:
        img = cv2.imread(str(p))
        quads = find_card_quads(img)
        vis = img.copy()
        print(p.name, img.shape[:2], "kandidat:", len(quads))
        for i, q in enumerate(quads[:8]):
            col = [(0, 255, 0), (0, 200, 255), (255, 0, 255), (255, 255, 0)][i % 4]
            cv2.polylines(vis, [q.pts.astype(np.int32)], True, col, 3)
            print(f"  #{i} score={q.score:.2f} area={q.area_frac:.2f} ratio={q.ratio:.3f}")
        cv2.imwrite(str(OUT / f"{p.stem}_detect.png"), vis)
        for i, q in enumerate(quads[:4]):
            card = warp_card(img, q.pts)
            cv2.imwrite(str(OUT / f"{p.stem}_card{i}.png"), card)
            cv2.imwrite(str(OUT / f"{p.stem}_art{i}.png"), crop_artwork(card))


if __name__ == "__main__":
    main(sorted(Path("data/samples").glob("*.webp")))
