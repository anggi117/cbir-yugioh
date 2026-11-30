"""Verifikasi geometris: SIFT + RANSAC antara artwork kueri dan artwork galeri."""
import cv2
import numpy as np

from .config import IMG_FULL
from .features import canonical, region_of

_sift = cv2.SIFT_create(nfeatures=1000)
_bf = cv2.BFMatcher(cv2.NORM_L2)
_clahe = cv2.createCLAHE(2.0, (8, 8))
_cache: dict = {}


def describe(art_bgr: np.ndarray):
    g = _clahe.apply(cv2.resize(cv2.cvtColor(art_bgr, cv2.COLOR_BGR2GRAY), (400, 400)))
    return _sift.detectAndCompute(g, None)


def gallery_desc(image_id: int):
    if image_id not in _cache:
        _cache[image_id] = describe(region_of(canonical(cv2.imread(str(IMG_FULL / f"{image_id}.jpg"))), "art"))
    return _cache[image_id]


def inliers(q, g) -> int:
    (kq, dq), (kg, dg) = q, g
    if dq is None or dg is None or len(kq) < 8 or len(kg) < 8:
        return 0
    good = [m[0] for m in _bf.knnMatch(dq, dg, k=2) if len(m) == 2 and m[0].distance < 0.75 * m[1].distance]
    if len(good) < 8:
        return 0
    src = np.float32([kq[m.queryIdx].pt for m in good])
    dst = np.float32([kg[m.trainIdx].pt for m in good])
    _, mask = cv2.findHomography(src, dst, cv2.RANSAC, 6.0)
    return int(mask.sum()) if mask is not None else 0


def combined(sim: float, n_inliers: int) -> float:
    return sim + 0.5 * min(n_inliers, 60) / 60
