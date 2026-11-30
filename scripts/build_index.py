"""Bangun indeks fitur galeri: python scripts/build_index.py <method> <region> [--limit N]."""
import sys
import time

import cv2
import numpy as np

from cbir.config import IMG_FULL
from cbir.db import connect
from cbir.features import METHODS, REGIONS, Extractor, region_of
from cbir.retrieval import INDEX_DIR, index_paths


def small_gallery(con, ids, n_extra: int, seed: int = 0):
    """Galeri kecil: semua gambar kartu yang ada di foto sampel + n_extra gambar acak sebagai pengecoh."""
    import random

    import pandas as pd

    from cbir.config import DATA
    labeled = {int(x) for x in pd.read_csv(DATA / "samples" / "labels.csv").passcode}
    keep = {r[0] for r in con.execute("SELECT image_id FROM card_image WHERE passcode IN (%s)" % ",".join(map(str, labeled)))}
    rest = [i for i in ids if i not in keep]
    random.Random(seed).shuffle(rest)
    return sorted((keep & set(ids)) | set(rest[:n_extra]))


def main() -> None:
    method, region = sys.argv[1], sys.argv[2]
    assert method in METHODS and region in REGIONS
    limit = int(sys.argv[sys.argv.index("--limit") + 1]) if "--limit" in sys.argv else None
    con = connect()
    ids = [r[0] for r in con.execute("SELECT image_id FROM card_image ORDER BY image_id")]
    ids = [i for i in ids if (IMG_FULL / f"{i}.jpg").exists()]
    tag = ""
    if "--subset" in sys.argv:
        ids, tag = small_gallery(con, ids, int(sys.argv[sys.argv.index("--subset") + 1])), "small"
    if limit:
        ids = ids[:limit]
    fp, ip = index_paths(method, region, tag)
    feats, kept = [], []
    if "--update" in sys.argv and fp.exists():  # pakai fitur lama, hitung hanya gambar baru
        old_ids, wanted = np.load(ip), set(ids)
        mask = np.array([int(i) in wanted for i in old_ids])
        feats, kept = [np.load(fp)[mask]], [int(i) for i in old_ids[mask]]
        have = set(kept)
        ids = [i for i in ids if i not in have]
        print(f"dipakai ulang {len(kept)}, dibuang {int((~mask).sum())}, baru {len(ids)}", flush=True)
    n_old = len(kept)
    ext = Extractor(method)
    t0 = time.perf_counter()
    B = 64
    for s in range(0, len(ids), B):
        imgs, ok = [], []
        for iid in ids[s:s + B]:
            im = cv2.imread(str(IMG_FULL / f"{iid}.jpg"))
            if im is None:
                continue
            imgs.append(region_of(im, region))
            ok.append(iid)
        feats.append(ext(imgs))
        kept += ok
        if (s // B) % 20 == 0:
            print(f"{s + len(ok)}/{len(ids)}  {time.perf_counter() - t0:.0f}s", flush=True)
    INDEX_DIR.mkdir(parents=True, exist_ok=True)
    np.save(fp, np.concatenate(feats).astype(np.float32))
    np.save(ip, np.array(kept))
    dt = time.perf_counter() - t0
    print(f"{method}/{region}: {len(kept)} gambar ({len(kept) - n_old} baru), {dt:.0f}s -> {fp.name}")


if __name__ == "__main__":
    main()
