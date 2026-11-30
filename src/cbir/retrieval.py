"""Indeks galeri dan pencarian kosinus (brute-force NumPy)."""
import time
from dataclasses import dataclass

import numpy as np

from .config import DATA
from .db import connect

INDEX_DIR = DATA / "index"


def index_paths(method: str, region: str, tag: str = ""):
    base = f"{method}_{region}{'_' + tag if tag else ''}"
    return INDEX_DIR / f"{base}_feat.npy", INDEX_DIR / f"{base}_ids.npy"


@dataclass
class Hit:
    image_id: int
    passcode: int
    name: str
    score: float


class Index:
    def __init__(self, method: str, region: str, tag: str = ""):
        fp, ip = index_paths(method, region, tag)
        self.feat = np.load(fp)
        self.ids = np.load(ip)
        con = connect()
        rows = con.execute("SELECT i.image_id, i.passcode, c.name_en FROM card_image i JOIN card c USING(passcode)")
        self.meta = {r[0]: (r[1], r[2]) for r in rows}

    def search(self, q: np.ndarray, k: int = 5, unique_cards: bool = True):
        """Return (hits, detik). q: vektor ternormalisasi (D,)."""
        t0 = time.perf_counter()
        s = self.feat @ q.astype(np.float32)
        order = np.argpartition(-s, min(len(s) - 1, k * 6))[:k * 6]
        order = order[np.argsort(-s[order])]
        hits, seen = [], set()
        for j in order:
            iid = int(self.ids[j])
            pc, name = self.meta[iid]
            if unique_cards and pc in seen:
                continue
            seen.add(pc)
            hits.append(Hit(iid, pc, name, float(s[j])))
            if len(hits) == k:
                break
        return hits, time.perf_counter() - t0
