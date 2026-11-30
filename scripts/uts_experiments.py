"""Two small experiments to ground the UTS answers (run from the project root with `uv run python`).

A. Image enhancement before SIFT verification: none vs CLAHE (the one we ship) vs global histogram equalization.
B. Acquisition (digitization) quality: the same photos degraded by low resolution, defocus blur, under-exposure and glare.
Both use the 29 single-card photos whose artwork exists in the gallery (the same set as the 83% result).
"""
import sys
import time

import cv2
import numpy as np
import pandas as pd
from statsmodels.stats.proportion import proportion_confint

from cbir.config import DATA, IMG_FULL
from cbir.features import Extractor, canonical, region_of
from cbir.preprocess import rectify_candidates_v2
from cbir.retrieval import Index

OUT = sys.argv[1]
SPEC = ("dinov2s", "art", "")
K = 50
SIFT = cv2.SIFT_create(nfeatures=1000)
BF = cv2.BFMatcher(cv2.NORM_L2)
CLAHE = cv2.createCLAHE(2.0, (8, 8))


def desc(art_bgr, mode):
    g = cv2.resize(cv2.cvtColor(art_bgr, cv2.COLOR_BGR2GRAY), (400, 400))
    if mode == "clahe":
        g = CLAHE.apply(g)
    elif mode == "heq":
        g = cv2.equalizeHist(g)
    return SIFT.detectAndCompute(g, None)


_gcache = {}


def gdesc(image_id, mode):
    k = (image_id, mode)
    if k not in _gcache:
        _gcache[k] = desc(region_of(canonical(cv2.imread(str(IMG_FULL / f"{image_id}.jpg"))), "art"), mode)
    return _gcache[k]


def inl(q, g):
    (kq, dq), (kg, dg) = q, g
    if dq is None or dg is None or len(kq) < 8 or len(kg) < 8:
        return 0
    good = [m[0] for m in BF.knnMatch(dq, dg, k=2) if len(m) == 2 and m[0].distance < 0.75 * m[1].distance]
    if len(good) < 8:
        return 0
    src = np.float32([kq[m.queryIdx].pt for m in good])
    dst = np.float32([kg[m.trainIdx].pt for m in good])
    _, mask = cv2.findHomography(src, dst, cv2.RANSAC, 6.0)
    return int(mask.sum()) if mask is not None else 0


def rank_of(order_hits, truth):
    for r, h in enumerate(order_hits, 1):
        if h.passcode in truth:
            return r
    return K + 1


def retrieve(img, ext, index):
    """Detection + embedding stage. Returns (card, hits) or None when no card is found."""
    cands = rectify_candidates_v2(img)
    if not cands:
        return None
    variants = [(ci, fl) for ci in range(len(cands)) for fl in (0, 1)]
    cards = [cv2.rotate(cands[ci]["card"], cv2.ROTATE_180) if fl else cands[ci]["card"] for ci, fl in variants]
    feats = ext([region_of(c, "art") for c in cards])
    best = max(range(len(variants)), key=lambda i: index.search(feats[i], k=1)[0][0].score)
    hits, _ = index.search(feats[best], k=K)
    return cards[best], hits


def verify(card, hits, truth, mode):
    qd = desc(region_of(card, "art"), mode)
    n = np.array([inl(qd, gdesc(h.image_id, mode)) for h in hits])
    sim = np.array([h.score for h in hits])
    comb = sorted(range(len(hits)), key=lambda i: -(sim[i] + 0.5 * min(n[i], 60) / 60))
    true_inl = max([n[i] for i, h in enumerate(hits) if h.passcode in truth] or [0])
    return rank_of([hits[i] for i in comb], truth), int(true_inl), int(n.max())


def degrade(img, kind):
    h, w = img.shape[:2]
    m = max(h, w)
    if kind == "lowres":
        s = 300 / m
        return cv2.resize(img, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
    if kind == "blur":
        return cv2.GaussianBlur(img, (0, 0), 0.006 * m)
    if kind == "dark":
        return np.clip(img.astype(np.float32) * 0.35, 0, 255).astype(np.uint8)
    if kind == "glare":
        yy, xx = np.mgrid[0:h, 0:w]
        r = 0.22 * m
        blob = np.exp(-(((xx - w * 0.5) ** 2 + (yy - h * 0.45) ** 2) / (2 * r * r)))[..., None]
        return np.clip(img.astype(np.float32) * (1 - 0.85 * blob) + 255 * 0.85 * blob, 0, 255).astype(np.uint8)
    return img


def wilson(k, n):
    lo, hi = proportion_confint(k, n, method="wilson")
    return f"{k}/{n} = {k / n:.0%} [CI {lo:.0%}-{hi:.0%}]"


def main():
    labels = pd.read_csv(DATA / "samples" / "labels.csv", dtype=str, keep_default_na=False)
    labels = labels[(labels.group == "single") & (labels.art_in_gallery != "beda")]
    ext, index = Extractor(SPEC[0]), Index(*SPEC)
    files = list(labels.groupby("file", sort=False))
    print(f"{len(files)} photos", flush=True)

    # ---- A: enhancement variants on the SIFT stage (detection + embedding computed once per photo)
    cache = {}
    for f, grp in files:
        img = cv2.imread(str(DATA / "samples" / f))
        r = retrieve(img, ext, index)
        cache[f] = (r, {int(x) for x in grp.passcode})
    rows = []
    for mode in ("none", "clahe", "heq"):
        t0 = time.perf_counter()
        for f, (r, truth) in cache.items():
            if r is None:
                rows.append(dict(exp="A", cond=mode, file=f, dino=K + 1, comb=K + 1, true_inl=0, max_inl=0))
                continue
            card, hits = r
            rk, ti, mi = verify(card, hits, truth, mode)
            rows.append(dict(exp="A", cond=mode, file=f, dino=rank_of(hits, truth), comb=rk, true_inl=ti, max_inl=mi))
        print(f"A {mode} done in {time.perf_counter() - t0:.0f}s", flush=True)

    # ---- B: acquisition degradations through the full pipeline (CLAHE as shipped)
    for kind in ("none", "lowres", "blur", "dark", "glare"):
        t0 = time.perf_counter()
        for f, grp in files:
            truth = {int(x) for x in grp.passcode}
            img = degrade(cv2.imread(str(DATA / "samples" / f)), kind)
            r = retrieve(img, ext, index)
            if r is None:
                rows.append(dict(exp="B", cond=kind, file=f, dino=K + 1, comb=K + 1, true_inl=0, max_inl=0, found=0))
                continue
            card, hits = r
            rk, ti, mi = verify(card, hits, truth, "clahe")
            rows.append(dict(exp="B", cond=kind, file=f, dino=rank_of(hits, truth), comb=rk, true_inl=ti, max_inl=mi, found=1))
        print(f"B {kind} done in {time.perf_counter() - t0:.0f}s", flush=True)

    df = pd.DataFrame(rows)
    df.to_csv(OUT, index=False)
    n = len(files)
    print("\n== A. enhancement before SIFT (Top-1 of the final ranking; Top-1 of DINOv2 alone is the same for all) ==")
    for mode in ("none", "clahe", "heq"):
        s = df[(df.exp == "A") & (df.cond == mode)]
        print(f"  {mode:6s} dino {wilson(int((s.dino == 1).sum()), n)} | final {wilson(int((s.comb == 1).sum()), n)} | mean inliers on true match {s.true_inl.mean():.1f}")
    print("\n== B. digitization quality (full pipeline) ==")
    for kind in ("none", "lowres", "blur", "dark", "glare"):
        s = df[(df.exp == "B") & (df.cond == kind)]
        print(f"  {kind:7s} card found {int(s.found.sum())}/{n} | dino {wilson(int((s.dino == 1).sum()), n)} | final {wilson(int((s.comb == 1).sum()), n)} | mean inliers {s.true_inl.mean():.1f}")


if __name__ == "__main__":
    main()
