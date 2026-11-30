"""Preprocessing foto kartu: deteksi kuadrilateral, koreksi perspektif, crop artwork."""
from dataclasses import dataclass

import cv2
import numpy as np

CARD_W, CARD_H = 590, 860  # rasio 59 x 86 mm, ~0.686
CARD_RATIO = 59 / 86

# Kotak artwork relatif terhadap kartu penuh (hasil kalibrasi data/crop_calibration.json).
ART_BOX = (0.1187, 0.1816, 0.7638, 0.5241)  # x, y, w, h


@dataclass
class Quad:
    pts: np.ndarray  # 4x2 float32, urutan: kiri-atas, kanan-atas, kanan-bawah, kiri-bawah
    score: float
    area_frac: float
    ratio: float


def order_corners(pts: np.ndarray) -> np.ndarray:
    pts = np.asarray(pts, dtype=np.float32).reshape(4, 2)
    s = pts.sum(axis=1)
    d = np.diff(pts, axis=1).ravel()
    return np.array([pts[np.argmin(s)], pts[np.argmin(d)], pts[np.argmax(s)], pts[np.argmax(d)]], dtype=np.float32)


def _quad_ratio(q: np.ndarray) -> float:
    w = (np.linalg.norm(q[1] - q[0]) + np.linalg.norm(q[2] - q[3])) / 2
    h = (np.linalg.norm(q[3] - q[0]) + np.linalg.norm(q[2] - q[1])) / 2
    return float(min(w, h) / max(w, h))


def _edge_maps(small: np.ndarray) -> list[np.ndarray]:
    gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
    blur = cv2.GaussianBlur(gray, (5, 5), 0)
    med = float(np.median(blur))
    maps = []
    for lo_f, hi_f in ((0.5, 1.2), (0.3, 0.8)):
        e = cv2.Canny(blur, int(max(10, lo_f * med)), int(max(40, hi_f * med + 30)))
        maps.append(cv2.dilate(e, np.ones((3, 3), np.uint8), iterations=1))
    sat = cv2.cvtColor(small, cv2.COLOR_BGR2HSV)[:, :, 1]
    th = cv2.adaptiveThreshold(blur, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY_INV, 31, 8)
    maps.append(cv2.morphologyEx(th, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)))
    maps.append(cv2.morphologyEx(cv2.threshold(sat, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)[1],
                                 cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8)))
    return maps


def find_card_quads(img: np.ndarray, max_dim: int = 1000, min_area_frac: float = 0.04,
                    ratio_tol: float = 0.12) -> list[Quad]:
    """Kembalikan kandidat kuadrilateral kartu (koordinat gambar asli), terbaik dulu."""
    h, w = img.shape[:2]
    scale = min(1.0, max_dim / max(h, w))
    small = cv2.resize(img, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA) if scale < 1 else img
    sh, sw = small.shape[:2]
    cands: list[Quad] = []
    for m in _edge_maps(small):
        cnts, _ = cv2.findContours(m, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
        for c in cnts:
            area = cv2.contourArea(c)
            if area < min_area_frac * sw * sh:
                continue
            hull = cv2.convexHull(c)
            peri = cv2.arcLength(hull, True)
            quad = None
            for eps in (0.015, 0.025, 0.04, 0.06):
                ap = cv2.approxPolyDP(hull, eps * peri, True)
                if len(ap) == 4:
                    quad = ap.reshape(4, 2)
                    break
            if quad is None:
                continue
            q = order_corners(quad)
            qa = cv2.contourArea(q)
            if qa < min_area_frac * sw * sh or qa > 0.98 * sw * sh:
                continue
            ratio = _quad_ratio(q)
            if abs(ratio - CARD_RATIO) > ratio_tol:
                continue
            fill = min(1.0, area / qa)
            score = (1 - abs(ratio - CARD_RATIO) / ratio_tol) * 0.5 + fill * 0.5
            cands.append(Quad(q / scale, float(score), qa / (sw * sh), ratio))
    return _dedupe(cands)


def _dedupe(cands: list[Quad]) -> list[Quad]:
    cands = sorted(cands, key=lambda c: -c.score)
    out: list[Quad] = []
    for c in cands:
        ctr = c.pts.mean(axis=0)
        diag = np.linalg.norm(c.pts[0] - c.pts[2])
        if all(np.linalg.norm(ctr - o.pts.mean(axis=0)) > 0.25 * diag or abs(c.area_frac - o.area_frac) > 0.05
               for o in out):
            out.append(c)
    return out


def warp_card(img: np.ndarray, quad: np.ndarray) -> np.ndarray:
    q = order_corners(quad)
    # pastikan orientasi tegak: sisi pendek di atas
    w = np.linalg.norm(q[1] - q[0])
    h = np.linalg.norm(q[3] - q[0])
    if w > h:
        q = np.roll(q, -1, axis=0)
    dst = np.array([[0, 0], [CARD_W - 1, 0], [CARD_W - 1, CARD_H - 1], [0, CARD_H - 1]], dtype=np.float32)
    M = cv2.getPerspectiveTransform(q, dst)
    return cv2.warpPerspective(img, M, (CARD_W, CARD_H), flags=cv2.INTER_CUBIC)


def crop_artwork(card: np.ndarray, box=ART_BOX) -> np.ndarray:
    h, w = card.shape[:2]
    x, y, bw, bh = box
    return card[int(y * h):int((y + bh) * h), int(x * w):int((x + bw) * w)]


# ---------------------------------------------------------------------------
# Penyempurnaan berbasis model: tepi kotak artwork harus jatuh pada posisi terkalibrasi.
# ---------------------------------------------------------------------------

def _scale_quad(q: np.ndarray, sx: float, sy: float) -> np.ndarray:
    """Skala kuadrilateral terhadap pusatnya, searah sumbu kartu (sisi atas->kanan dan atas->bawah)."""
    c = q.mean(axis=0)
    ex = (q[1] - q[0] + q[2] - q[3]) / 2
    ey = (q[3] - q[0] + q[2] - q[1]) / 2
    ex_u, ey_u = ex / np.linalg.norm(ex), ey / np.linalg.norm(ey)
    out = []
    for p in q:
        d = p - c
        px, py = float(d @ ex_u), float(d @ ey_u)
        out.append(c + ex_u * px * sx + ey_u * py * sy)
    return np.array(out, dtype=np.float32)


def art_frame_score(card: np.ndarray, box=ART_BOX, band: int = 4) -> float:
    """Seberapa kuat tepi kotak artwork berada di posisi terkalibrasi (0 = tak ada, makin besar makin selaras)."""
    g = cv2.GaussianBlur(cv2.cvtColor(card, cv2.COLOR_BGR2GRAY), (3, 3), 0).astype(np.float32)
    gx = np.abs(cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=3))
    gy = np.abs(cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=3))
    h, w = g.shape
    x0, y0 = int(box[0] * w), int(box[1] * h)
    x1, y1 = int((box[0] + box[2]) * w), int((box[1] + box[3]) * h)
    pad = 20
    base = float(np.mean(gx) + np.mean(gy)) / 2 + 1e-6

    def edge(arr, fixed, lo, hi, horizontal):
        best = 0.0
        for d in range(-band, band + 1):
            v = arr[fixed + d, lo:hi] if horizontal else arr[lo:hi, fixed + d]
            best = max(best, float(np.mean(v)))
        return best

    sides = [edge(gy, y0, x0 + pad, x1 - pad, True), edge(gy, y1, x0 + pad, x1 - pad, True),
             edge(gx, x0, y0 + pad, y1 - pad, False), edge(gx, x1, y0 + pad, y1 - pad, False)]
    # rata-rata dengan penalti sisi terlemah: tahan terhadap oklusi satu sisi
    return float((np.mean(sides) * 0.5 + min(sides) * 0.5) / base)


def refine_quad(img: np.ndarray, quad: np.ndarray, rng: float = 0.09, steps: int = 19):
    """Cari skala anisotropik (sx, sy) yang memaksimalkan art_frame_score. Return (quad, skor, (sx, sy))."""
    q0 = order_corners(quad)
    # tentukan orientasi tegak dulu agar sx=lebar, sy=tinggi
    if np.linalg.norm(q0[1] - q0[0]) > np.linalg.norm(q0[3] - q0[0]):
        q0 = np.roll(q0, -1, axis=0)
    grid = np.linspace(1 - rng, 1 + rng, steps)
    best = (-1.0, q0, (1.0, 1.0))
    for sx in grid:
        for sy in grid:
            q = _scale_quad(q0, sx, sy)
            s = art_frame_score(warp_card(img, q))
            if s > best[0]:
                best = (s, q, (float(sx), float(sy)))
    return best[1], best[0], best[2]


def detect_and_rectify(img: np.ndarray, top_n: int = 6, min_score: float = 0.0):
    """Pipeline P1+P2: kandidat kontur -> penyempurnaan model -> kartu terkoreksi.

    Return daftar dict(quad, score, card) terurut skor, satu per kartu (deduplikasi lokasi).
    """
    cands = find_card_quads(img, ratio_tol=0.14)[:top_n]
    out = []
    for c in cands:
        q, s, sc = refine_quad(img, c.pts)
        out.append({"quad": q, "score": s, "scale": sc, "raw": c, "card": warp_card(img, q)})
    out.sort(key=lambda d: -d["score"])
    kept: list[dict] = []
    for d in out:
        ctr = d["quad"].mean(axis=0)
        diag = np.linalg.norm(d["quad"][0] - d["quad"][2])
        if d["score"] >= min_score and all(np.linalg.norm(ctr - k["quad"].mean(axis=0)) > 0.3 * diag for k in kept):
            kept.append(d)
    return kept


def rectify_candidates(img: np.ndarray, top_n: int = 4):
    """Pipeline cepat: kandidat kontur -> pelurusan, TANPA penyempurnaan skala.

    Return list dict(card, quad, score) terurut skor kontur. Orientasi (0/180) ditentukan pemanggil.
    """
    return [{"card": warp_card(img, c.pts), "quad": c.pts, "score": c.score} for c in find_card_quads(img)[:top_n]]


# ---------------------------------------------------------------------------
# Deteksi v2: lebih banyak penghasil kandidat (peta tepi, ambang Otsu, persegi miring) + toleransi lebih lebar.
# ---------------------------------------------------------------------------

def _maps_v2(small: np.ndarray) -> list[np.ndarray]:
    gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
    blur = cv2.GaussianBlur(gray, (5, 5), 0)
    maps = list(_edge_maps(small))
    k = np.ones((3, 3), np.uint8)
    # tepi per kanal warna (kartu berwarna vs latar netral sering hanya terlihat di satu kanal)
    for ch in cv2.split(small):
        e = cv2.Canny(cv2.GaussianBlur(ch, (5, 5), 0), 30, 90)
        maps.append(cv2.dilate(e, k, iterations=2))
    # blob terang/gelap terhadap ambang Otsu, dipisahkan dari objek lain dengan opening
    _, otsu = cv2.threshold(blur, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    for m in (otsu, cv2.bitwise_not(otsu)):
        m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((9, 9), np.uint8))
        maps.append(cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8)))
    return maps


def find_card_quads_v2(img: np.ndarray, max_dim: int = 1000, min_area_frac: float = 0.02,
                       ratio_tol: float = 0.20) -> list[Quad]:
    h, w = img.shape[:2]
    scale = min(1.0, max_dim / max(h, w))
    small = cv2.resize(img, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA) if scale < 1 else img
    sh, sw = small.shape[:2]
    cands: list[Quad] = []
    for m in _maps_v2(small):
        for mode in (cv2.RETR_EXTERNAL, cv2.RETR_LIST):
            cnts, _ = cv2.findContours(m, mode, cv2.CHAIN_APPROX_SIMPLE)
            for c in cnts:
                area = cv2.contourArea(c)
                if area < min_area_frac * sw * sh:
                    continue
                hull = cv2.convexHull(c)
                hull_area = cv2.contourArea(hull)
                peri = cv2.arcLength(hull, True)
                polys = []
                for eps in (0.015, 0.025, 0.04):
                    ap = cv2.approxPolyDP(hull, eps * peri, True)
                    if len(ap) == 4:
                        polys.append((order_corners(ap.reshape(4, 2)), "poly"))
                        break
                box = cv2.boxPoints(cv2.minAreaRect(hull))
                if hull_area / (cv2.contourArea(box.astype(np.float32)) + 1e-6) > 0.82:
                    polys.append((order_corners(box), "rect"))
                for q, kind in polys:
                    qa = cv2.contourArea(q)
                    if qa < min_area_frac * sw * sh or qa > 0.98 * sw * sh:
                        continue
                    ratio = _quad_ratio(q)
                    tol = ratio_tol if kind == "poly" else 0.12
                    if abs(ratio - CARD_RATIO) > tol:
                        continue
                    fill = min(1.0, hull_area / qa)
                    score = (1 - abs(ratio - CARD_RATIO) / tol) * 0.5 + fill * 0.5
                    cands.append(Quad(q / scale, float(score), qa / (sw * sh), ratio))
    return _dedupe(cands)


def rectify_candidates_v2(img: np.ndarray, top_n: int = 8):
    return [{"card": warp_card(img, c.pts), "quad": c.pts, "score": c.score}
            for c in find_card_quads_v2(img)[:top_n]]
