"""Pengenalan kartu end-to-end: deteksi -> pelurusan -> DINOv2-S -> re-ranking SIFT/RANSAC.

Dua tahap pencarian kartu:
  1. seluruh foto (cepat);
  2. bila hasilnya belum "yakin": cari kartu per potongan foto (tile), karena pada latar yang ramai garis tepi kartu
     menyatu dengan latar sehingga kontur kartu tidak pernah muncul sebagai kandidat pada foto utuh.
"""
from dataclasses import dataclass, field

import cv2
import numpy as np

from .features import Extractor, region_of
from .preprocess import Quad, find_card_quads_v2, warp_card
from .rerank import combined, describe, gallery_desc, inliers
from .retrieval import Index

MAX_SIDE = 1000      # sisi terpanjang foto yang diproses (diukur pada data/samples: lebih banyak terbaca, 2x lebih cepat)
K = 50
K_TILE = 30          # kandidat yang diperiksa SIFT pada tahap potongan (lebih hemat waktu)
CONFIDENT = 20       # jumlah inlier RANSAC untuk label "yakin" (perkiraan dari foto sampel, belum diuji luas)
MAYBE = 8
TILE_FRACS = (0.7, 0.45)   # ukuran potongan relatif terhadap foto; tumpang tindih 50%
TILE_MIN_SCORE = 0.7
TILE_MAX_CLUSTERS = 60
TILE_KEEP = 3
TABLE_AREA = 0.12            # bila semua kartu yang ditemukan lebih kecil dari ini (fraksi foto): kemungkinan banyak kartu
TABLE_FRACS = (0.7, 0.45, 0.3)
TABLE_TILE_PX = 800          # potongan diperbesar sampai ukuran ini sebelum dicari konturnya
TABLE_CHECK = 30             # jumlah kelompok terbaik (menurut DINOv2) yang diverifikasi SIFT
TABLE_MAX_RATIO = 3.0        # kartu di meja seukuran; kotak > 3x median kartu lain = latar (mis. gambar playmat)


@dataclass
class Candidate:
    image_id: int
    passcode: int
    name: str
    sim: float
    inliers: int
    score: float


@dataclass
class CardResult:
    quad: np.ndarray
    card: np.ndarray            # kartu terluruskan (sudah dibalik bila perlu), 590x860
    top: list[Candidate] = field(default_factory=list)
    status: str = ""            # yakin | cukup | kurang yakin

    @property
    def best(self) -> Candidate:
        return self.top[0]


def _cluster(quads: list[Quad], diag_frac: float = 0.3) -> list[list[Quad]]:
    """Kelompokkan kandidat yang berpusat berdekatan DAN berukuran mirip (poligon raksasa yang satu pusat dengan
    kartu kecil bukan kartu yang sama)."""
    groups: list[list[Quad]] = []
    for q in sorted(quads, key=lambda c: -c.score):
        ctr = q.pts.mean(axis=0)
        diag = np.linalg.norm(q.pts[0] - q.pts[2])
        area = cv2.contourArea(q.pts.astype(np.float32))
        for g in groups:
            a0 = cv2.contourArea(g[0].pts.astype(np.float32))
            if np.linalg.norm(ctr - g[0].pts.mean(axis=0)) < diag_frac * diag and 0.6 < area / max(a0, 1) < 1.67:
                g.append(q)
                break
        else:
            groups.append([q])
    return groups


def _tiles(h: int, w: int, frac: float, overlap: float = 0.5):
    th, tw = int(h * frac), int(w * frac)
    sy, sx = max(1, int(th * (1 - overlap))), max(1, int(tw * (1 - overlap)))
    ys = sorted({*range(0, h - th + 1, sy), h - th})
    xs = sorted({*range(0, w - tw + 1, sx), w - tw})
    return [(x, y, tw, th) for y in ys for x in xs]


def _status(n_inliers: int) -> str:
    return "yakin" if n_inliers >= CONFIDENT else "cukup" if n_inliers >= MAYBE else "kurang yakin"


class Recognizer:
    def __init__(self, method: str = "dinov2s", region: str = "art", tag: str = ""):
        self.region = region
        self.ext = Extractor(method)
        self.index = Index(method, region, tag)

    def _best_variant(self, img, group: list[Quad], n_quads: int = 3):
        cards = []
        for q in group[:n_quads]:
            card = warp_card(img, q.pts)
            cards += [(q, card), (q, cv2.rotate(card, cv2.ROTATE_180))]
        feats = self.ext([region_of(c, self.region) for _, c in cards])
        scores = [self.index.search(f, k=1)[0][0].score for f in feats]
        i = int(np.argmax(scores))
        return cards[i][0], cards[i][1], feats[i], scores[i]

    def _result(self, q: Quad, card, feat, k: int) -> CardResult:
        hits, _ = self.index.search(feat, k=k)
        qd = describe(region_of(card, self.region))
        cands = []
        for h in hits:
            n = inliers(qd, gallery_desc(h.image_id))
            cands.append(Candidate(h.image_id, h.passcode, h.name, h.score, n, combined(h.score, n)))
        cands.sort(key=lambda c: -c.score)
        return CardResult(q.pts, card, cands[:5], _status(cands[0].inliers))

    def _full_pass(self, img, max_cards: int) -> list[CardResult]:
        out = []
        for group in _cluster(find_card_quads_v2(img)[:12])[:max_cards]:
            q, card, feat, _ = self._best_variant(img, group)
            out.append(self._result(q, card, feat, K))
        return out

    def _tile_pass(self, img) -> list[CardResult]:
        h, w = img.shape[:2]
        quads: list[Quad] = []
        for frac in TILE_FRACS:
            for x, y, tw, th in _tiles(h, w, frac):
                for q in find_card_quads_v2(img[y:y + th, x:x + tw]):
                    if q.score >= TILE_MIN_SCORE:
                        quads.append(Quad(q.pts + np.float32([x, y]), q.score, q.area_frac * tw * th / (w * h), q.ratio))
        groups = _cluster(quads)[:TILE_MAX_CLUSTERS]
        # Skor bentuk (kepersegian) tidak bisa membedakan kartu dari poligon sampah, jadi SEMUA kelompok dinilai
        # dengan kemiripan DINOv2 (satu kandidat wakil x dua arah), lalu hanya yang terbaik dilanjutkan.
        probes = []
        for gi, g in enumerate(groups):
            card = warp_card(img, g[0].pts)
            probes += [(gi, card), (gi, cv2.rotate(card, cv2.ROTATE_180))]
        if not probes:  # tidak ada kontur sama sekali: bukan error, cukup "tidak ada kartu"
            return []
        feats = self.ext([region_of(c, self.region) for _, c in probes])
        best: dict[int, float] = {}
        for (gi, _), f in zip(probes, feats, strict=True):
            best[gi] = max(best.get(gi, 0.0), self.index.search(f, k=1)[0][0].score)
        out = []
        for gi in sorted(best, key=best.get, reverse=True)[:TILE_KEEP]:
            q, card, feat, _ = self._best_variant(img, groups[gi], n_quads=3)
            out.append(self._result(q, card, feat, K_TILE))
        return out

    def _table_pass(self, img, done: list[CardResult]) -> list[CardResult]:
        """Banyak kartu kecil (meja/playmat): garis tepinya menyatu dengan latar, jadi cari per potongan yang diperbesar
        dan simpan SEMUA kartu yang yakin, bukan hanya beberapa terbaik."""
        h, w = img.shape[:2]
        quads: list[Quad] = []
        for frac in TABLE_FRACS:
            for x, y, tw, th in _tiles(h, w, frac):
                up = max(1.0, TABLE_TILE_PX / max(th, tw))
                tile = cv2.resize(img[y:y + th, x:x + tw], None, fx=up, fy=up, interpolation=cv2.INTER_CUBIC)
                for q in find_card_quads_v2(tile):
                    if q.score >= TILE_MIN_SCORE:
                        quads.append(Quad(q.pts / up + np.float32([x, y]), q.score, q.area_frac * tw * th / (w * h), q.ratio))
        groups = _cluster(quads)
        probes = []
        for gi, g in enumerate(groups):
            card = warp_card(img, g[0].pts)
            probes += [(gi, card), (gi, cv2.rotate(card, cv2.ROTATE_180))]
        if not probes:
            return []
        best: dict[int, float] = {}
        for (gi, _), f in zip(probes, self.ext([region_of(c, self.region) for _, c in probes]), strict=True):
            best[gi] = max(best.get(gi, 0.0), self.index.search(f, k=1)[0][0].score)
        found = [r for r in done if r.status == "yakin"]
        out, checked = [], 0
        for gi in sorted(best, key=best.get, reverse=True):
            center = groups[gi][0].pts.mean(axis=0).astype(float)
            if any(cv2.pointPolygonTest(r.quad.astype(np.float32), (center[0], center[1]), False) > 0 for r in found):
                continue  # kartu di titik ini sudah ketemu
            q, card, feat, _ = self._best_variant(img, groups[gi])
            r = self._result(q, card, feat, K_TILE)
            if r.status == "yakin":
                found.append(r)
                out.append(r)
            checked += 1
            if checked == TABLE_CHECK:
                break
        if not found:
            return out
        limit = TABLE_MAX_RATIO * np.median([cv2.contourArea(r.quad.astype(np.float32)) for r in found])
        return [r for r in out if cv2.contourArea(r.quad.astype(np.float32)) <= limit]

    def recognize(self, img: np.ndarray, max_cards: int = 6) -> list[CardResult]:
        """Foto besar dikecilkan dulu: meluruskan kartu langsung dari foto resolusi tinggi menimbulkan aliasing yang
        merusak titik SIFT. Koordinat quad dikembalikan ke ukuran foto asli."""
        s = min(1.0, MAX_SIDE / max(img.shape[:2]))
        if s == 1.0:
            return self._recognize(img, max_cards)
        results = self._recognize(cv2.resize(img, None, fx=s, fy=s, interpolation=cv2.INTER_AREA), max_cards)
        for r in results:
            r.quad = r.quad / s
        return results

    def _recognize(self, img: np.ndarray, max_cards: int) -> list[CardResult]:
        results = self._full_pass(img, max_cards)
        if not results or max(r.best.inliers for r in results) < CONFIDENT:
            results += self._tile_pass(img)
        area = img.shape[0] * img.shape[1]
        sure = [r for r in results if r.status == "yakin"]
        # hanya bila sudah ada kartu yakin dan semuanya kecil; foto satu kartu yang gagal tidak ikut diperlambat
        if sure and all(cv2.contourArea(r.quad.astype(np.float32)) < TABLE_AREA * area for r in sure):
            results += self._table_pass(img, results)
        # urut dari yang paling pasti; buang hasil yang berimpit dengan yang sudah dipilih
        kept: list[CardResult] = []
        for r in sorted(results, key=lambda r: -r.best.inliers):
            ctr, diag = r.quad.mean(axis=0), np.linalg.norm(r.quad[0] - r.quad[2])
            if any(np.linalg.norm(ctr - k.quad.mean(axis=0)) < 0.3 * diag for k in kept):
                continue
            # kartu pertama selalu ditampilkan; kartu lain hanya bila yakin (membuang kontur bukan-kartu)
            if not kept or r.status == "yakin":
                kept.append(r)
        return sorted(kept, key=lambda r: (round(float(r.quad[:, 1].mean()) / max(img.shape[0] // 4, 1)),
                                           r.quad[:, 0].mean()))
