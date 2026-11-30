"""OCR kode set pada kartu terluruskan + koreksi dengan kosakata tertutup (daftar printing kartu)."""
import re

import cv2
import numpy as np
from rapidfuzz.distance import Levenshtein

ALLOW = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-"
_reader = None

# Area kode set pada kartu 590x860 (di bawah kotak artwork, rata kanan); sengaja agak tinggi.
CODE_ROI = (0.45, 0.97, 0.62, 0.84)  # x0, x1, y0, y1 (lebar: posisi kode bergeser mengikuti pelurusan)
PATTERN = re.compile(r"^[A-Z0-9]{2,6}-[A-Z]{1,3}[A-Z0-9]{1,4}$")


def reader():
    global _reader
    if _reader is None:
        import easyocr
        _reader = easyocr.Reader(["en"], gpu=False, verbose=False)
    return _reader


def code_roi(card: np.ndarray, roi=CODE_ROI) -> np.ndarray:
    h, w = card.shape[:2]
    x0, x1, y0, y1 = roi
    return card[int(y0 * h):int(y1 * h), int(x0 * w):int(x1 * w)]


def _variants(roi: np.ndarray):
    big = cv2.resize(roi, None, fx=3, fy=3, interpolation=cv2.INTER_CUBIC)
    g = cv2.cvtColor(big, cv2.COLOR_BGR2GRAY)
    clahe = cv2.createCLAHE(3.0, (8, 8)).apply(g)
    sharp = cv2.addWeighted(g, 1.8, cv2.GaussianBlur(g, (0, 0), 3), -0.8, 0)
    yield "gray", g
    yield "clahe", clahe
    yield "sharp", sharp
    yield "inv", 255 - clahe


_CANON = str.maketrans({"O": "0", "Q": "0", "D": "0", "I": "1", "L": "1", "S": "5", "B": "8", "Z": "2", "G": "6", "U": "0"})


def canon(s: str) -> str:
    """Samakan huruf/angka yang sering tertukar oleh OCR supaya jarak edit tidak menghukumnya."""
    return s.translate(_CANON)


def clean(text: str) -> str:
    t = re.sub(r"[^A-Z0-9\-]", "", text.upper().replace(" ", ""))
    return t.replace("--", "-")


def read_code_candidates(card: np.ndarray):
    """Return list (teks_bersih, keyakinan) dari beberapa variasi praproses; hanya yang berpola kode."""
    out = []
    for _, img in _variants(code_roi(card)):
        for _, text, conf in reader().readtext(img, allowlist=ALLOW, detail=1, paragraph=False):
            t = clean(text)
            if "-" in t and len(t) >= 5:
                out.append((t, float(conf)))
    return out


def best_raw(cands):
    """Pilih kandidat berpola kode dengan keyakinan tertinggi; bila tak ada, yang terpanjang berkeyakinan tertinggi."""
    if not cands:
        return None
    pat = [c for c in cands if PATTERN.match(c[0])]
    pool = pat or cands
    return max(pool, key=lambda c: c[1])[0]


def correct(cands, vocab, max_dist: int = 2):
    """Cocokkan semua kandidat ke kosakata (daftar kode kartu): jarak edit terkecil, seri -> keyakinan tertinggi."""
    best = None
    for t, conf in cands:
        ct = canon(t)
        for v in vocab:
            d = Levenshtein.distance(ct, canon(v))
            key = (d, Levenshtein.distance(t, v), -conf)
            if best is None or key < best[0]:
                best = (key, v, d)
    if best is None or best[2] > max_dist:
        return None, None
    return best[1], best[2]
