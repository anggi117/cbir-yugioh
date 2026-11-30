"""Re-ranking Top-50 dengan SIFT + RANSAC (verifikasi geometris) di atas pencarian DINOv2-S.

Skor akhir:
  dino     : urutan DINOv2 saja
  geo      : jumlah inlier RANSAC (kemiripan DINOv2 sebagai pemutus seri)
  combined : sim + 0.5 * min(inlier, 60) / 60
"""
import time

import cv2
import numpy as np
import pandas as pd
from statsmodels.stats.proportion import proportion_confint

from cbir.config import DATA
from cbir.features import Extractor, region_of
from cbir.preprocess import rectify_candidates_v2
from cbir.rerank import describe, gallery_desc, inliers
from cbir.retrieval import Index

SPEC = ("dinov2s", "art", "")
K = 50

def rank(order, truth):
    for r, h in enumerate(order, 1):
        if h.passcode in truth:
            return r
    return K + 1


def main():
    labels = pd.read_csv(DATA / "samples" / "labels.csv", dtype=str, keep_default_na=False)
    ext, index = Extractor(SPEC[0]), Index(*SPEC)
    rows, t_geo = [], []
    for f, grp in labels.groupby("file", sort=False):
        img = cv2.imread(str(DATA / "samples" / f))
        cands = rectify_candidates_v2(img)
        truth = {int(x) for x in grp.passcode}
        meta = grp.iloc[0]
        if not cands:
            rows.append(dict(file=f, group=meta.group, diff=meta.art_in_gallery == "beda", dino=999, geo=999, combined=999))
            continue
        variants = [(ci, fl) for ci in range(len(cands)) for fl in (0, 1)]
        cards = [cv2.rotate(cands[ci]["card"], cv2.ROTATE_180) if fl else cands[ci]["card"] for ci, fl in variants]
        feats = ext([region_of(c, "art") for c in cards])
        best = max(range(len(variants)), key=lambda i: index.search(feats[i], k=1)[0][0].score)
        hits, _ = index.search(feats[best], k=K)
        t0 = time.perf_counter()
        qd = describe(region_of(cards[best], "art"))
        inl = [inliers(qd, gallery_desc(h.image_id)) for h in hits]
        t_geo.append(time.perf_counter() - t0)
        sim = np.array([h.score for h in hits])
        inl = np.array(inl)
        order = {
            "dino": list(range(len(hits))),
            "geo": sorted(range(len(hits)), key=lambda i: (-inl[i], -sim[i])),
            "combined": sorted(range(len(hits)), key=lambda i: -(sim[i] + 0.5 * min(inl[i], 60) / 60)),
        }
        rows.append(dict(file=f, group=meta.group, diff=meta.art_in_gallery == "beda",
                         **{k: rank([hits[i] for i in o], truth) for k, o in order.items()},
                         max_inl=int(inl.max()), inl_true=int(max([inl[i] for i, h in enumerate(hits) if h.passcode in truth] or [0]))))
    df = pd.DataFrame(rows)
    df.to_csv(DATA / "out" / "eval_rerank.csv", index=False)
    for name, sub in (("satu-kartu (tanpa kartu beda-artwork)", df[(df.group == "single") & ~df["diff"]]),
                      ("multi-kartu", df[df.group == "multi"])):
        print(f"\n== {name}: {len(sub)} foto ==")
        for m in ("dino", "geo", "combined"):
            k1, k5, n = int((sub[m] == 1).sum()), int((sub[m] <= 5).sum()), len(sub)
            lo, hi = proportion_confint(k1, n, method="wilson")
            print(f"  {m:9s} Top-1 {k1}/{n}={k1/n:.0%} [CI {lo:.0%}-{hi:.0%}]   Top-5 {k5}/{n}={k5/n:.0%}")
    s = df[(df.group == "single") & ~df["diff"]]
    print("\nper foto yang tidak peringkat-1 di salah satu metode:")
    print(s[(s[["dino", "geo", "combined"]] > 1).any(axis=1)][["file", "dino", "geo", "combined", "inl_true", "max_inl"]]
          .assign(file=lambda x: x.file.str.slice(0, 40)).to_string(index=False))
    print(f"\nwaktu SIFT+RANSAC per foto: rata-rata {np.mean(t_geo):.1f}s, maks {np.max(t_geo):.1f}s")


if __name__ == "__main__":
    main()
