"""Evaluasi pada foto sampel berlabel (data/samples/labels.csv).

Mode kueri (semua tanpa penyempurnaan skala):
  raw     : kandidat kontur terbaik, orientasi apa adanya
  orient  : kandidat terbaik, pilih tegak/terbalik(180) dengan skor Top-1 tertinggi
  verified: top-N kandidat x {tegak, terbalik} -> skor Top-1 tertinggi
Pemakaian: python scripts/eval_samples.py dinov2s:art:small ...   (spec = metode:wilayah[:tag])
"""
import sys
import time

import cv2
import numpy as np
import pandas as pd

from cbir.config import DATA
from cbir.features import Extractor, region_of
from cbir.preprocess import _scale_quad, order_corners, rectify_candidates, rectify_candidates_v2, warp_card
from cbir.retrieval import Index

OUT = DATA / "out"
OUT.mkdir(exist_ok=True)
MODES = ("raw", "orient", "verified", "multiscale")
SCALES = (1.0,)


def rank_of(index, vec, passcodes, k=50):
    hits, dt = index.search(vec, k=k)
    for r, h in enumerate(hits, 1):
        if h.passcode in passcodes:
            return r, hits[0].score, dt
    return k + 1, hits[0].score, dt


def main(specs):
    labels = pd.read_csv(DATA / "samples" / "labels.csv", dtype={"set_code": str})
    exts = {s: Extractor(s.split(":")[0]) for s in specs}
    idxs = {s: Index(*s.split(":")) for s in specs}
    rows = []
    for f, grp in labels.groupby("file", sort=False):
        img = cv2.imread(str(DATA / "samples" / f))
        t0 = time.perf_counter()
        cands = (rectify_candidates if "--v1" in sys.argv else rectify_candidates_v2)(img)
        t_pre = time.perf_counter() - t0
        truth = {int(x) for x in grp.passcode}
        meta = grp.iloc[0]
        for spec in specs:
            region = spec.split(":")[1]
            base = dict(file=f, spec=spec, group=meta.group, frame=meta.frame_variant, region=meta.region, t_pre=t_pre)
            if not cands:
                rows += [dict(base, mode=m, rank=999, top1=0, rot=-1, t_search=0) for m in MODES]
                continue
            variants = [(ci, flip, s) for ci in range(len(cands)) for flip in (0, 1) for s in SCALES]
            imgs = []
            for ci, fl, s in variants:
                card = cands[ci]["card"] if s == 1.0 else warp_card(img, _scale_quad(order_corners(cands[ci]["quad"]), s, s))
                imgs.append(region_of(cv2.rotate(card, cv2.ROTATE_180) if fl else card, region))
            feats = exts[spec](imgs)
            per = {v: rank_of(idxs[spec], x, truth) for v, x in zip(variants, feats, strict=True)}
            pick = {"raw": (0, 0, 1.0), "orient": max(((0, fl, 1.0) for fl in (0, 1)), key=lambda v: per[v][1]),
                    "verified": max((v for v in per if v[2] == 1.0), key=lambda v: per[v][1]),
                    "multiscale": max(per, key=lambda v: per[v][1])}
            for m in MODES:
                r, s1, dt = per[pick[m]]
                rows.append(dict(base, mode=m, rank=r, top1=s1, rot=pick[m][1], scale=pick[m][2], t_search=dt))
    df = pd.DataFrame(rows)
    df.to_csv(OUT / "eval_samples.csv", index=False)
    single = df[df.group == "single"]
    g = single.groupby(["spec", "mode"])["rank"]
    summ = pd.DataFrame({"n": g.size(), "top1": g.apply(lambda s: (s == 1).mean()),
                         "top5": g.apply(lambda s: (s <= 5).mean()), "top10": g.apply(lambda s: (s <= 10).mean()),
                         "mrr": g.apply(lambda s: (1 / s.where(s <= 50, np.inf)).mean())}).round(3)
    print(f"\n== satu-kartu ({single.file.nunique()} foto) ==\n" + summ.to_string())
    diff = set(labels[labels.art_in_gallery == "beda"].file)
    ok = single[~single.file.isin(diff)]
    g2 = ok.groupby(["spec", "mode"])["rank"]
    summ2 = pd.DataFrame({"n": g2.size(), "top1": g2.apply(lambda s: (s == 1).mean()),
                          "top5": g2.apply(lambda s: (s <= 5).mean())}).round(3)
    print(f"\n== satu-kartu TANPA kartu beda-artwork-dengan-galeri ({ok.file.nunique()} foto) ==\n" + summ2.to_string())
    per_frame = single.groupby(["spec", "mode", "frame"])["rank"].apply(lambda s: f"{(s == 1).sum()}/{len(s)}")
    print("\n== Top-1 per tipe bingkai (benar/jumlah) ==\n" + per_frame.unstack().to_string())
    multi = df[df.group == "multi"]
    multi_s = multi.groupby(["spec", "mode"])["rank"].apply(lambda s: f"{(s == 1).sum()}/{len(s)}")
    print(f"\n== multi-kartu ({multi.file.nunique()} foto; benar bila salah satu kartu label di Top-1) ==\n"
          + multi_s.unstack().to_string())
    print(f"\nwaktu pelurusan per foto: rata-rata {df.t_pre.mean():.2f}s, maks {df.t_pre.max():.2f}s")


if __name__ == "__main__":
    main([a for a in sys.argv[1:] if not a.startswith("--")] or ["dinov2s:art:small"])
