"""Evaluasi OCR kode set pada foto satu-kartu berlabel.

Dua skenario koreksi: oracle (kosakata dari kartu yang BENAR) dan end-to-end (kosakata dari tebakan Top-1 DINOv2-S).
"""
import time

import cv2
import pandas as pd
from rapidfuzz.distance import Levenshtein

from cbir.config import DATA
from cbir.db import connect
from cbir.features import Extractor, region_of
from cbir.ocr import best_raw, correct, read_code_candidates
from cbir.preprocess import rectify_candidates_v2
from cbir.retrieval import Index


def vocab_of(con, passcode: int):
    return sorted({r[0] for r in con.execute(
        "SELECT p.code FROM print p JOIN card c ON c.konami_id=p.konami_id WHERE c.passcode=?", (passcode,))})


def main():
    con = connect()
    labels = pd.read_csv(DATA / "samples" / "labels.csv", dtype=str, keep_default_na=False)
    labels = labels[(labels.group == "single") & (labels.set_code != "")]
    ext, index = Extractor("dinov2s"), Index("dinov2s", "art")
    rows = []
    for _, r in labels.iterrows():
        img = cv2.imread(str(DATA / "samples" / r.file))
        cands = rectify_candidates_v2(img)
        if not cands:
            continue
        variants = [(ci, fl) for ci in range(len(cands)) for fl in (0, 1)]
        cards = [cv2.rotate(cands[ci]["card"], cv2.ROTATE_180) if fl else cands[ci]["card"] for ci, fl in variants]
        feats = ext([region_of(c, "art") for c in cards])
        scored = [index.search(f, k=1)[0][0] for f in feats]
        b = max(range(len(variants)), key=lambda i: scored[i].score)
        card, pred = cards[b], scored[b].passcode
        t0 = time.perf_counter()
        oc = read_code_candidates(card)
        dt = time.perf_counter() - t0
        raw = best_raw(oc)
        truth_pc = int(r.passcode)
        in_vocab = r.set_code in vocab_of(con, truth_pc)
        corr_o, d_o = correct(oc, vocab_of(con, truth_pc))
        corr_e, d_e = correct(oc, vocab_of(con, pred))
        rows.append(dict(file=r.file[:38], label=r.set_code, label_in_prints=in_vocab, raw=raw,
                         raw_ok=raw == r.set_code, cer=Levenshtein.normalized_distance(raw or "", r.set_code),
                         oracle=corr_o, oracle_ok=corr_o == r.set_code, e2e=corr_e, e2e_ok=corr_e == r.set_code,
                         id_ok=pred == truth_pc, n_cand=len(oc), t=round(dt, 2)))
    df = pd.DataFrame(rows)
    df.to_csv(DATA / "out" / "eval_ocr.csv", index=False)
    pd.set_option("display.width", 250)
    print(df[["file", "label", "raw", "oracle", "e2e", "id_ok", "label_in_prints"]].to_string(index=False))
    ok = df[df.label_in_prints]
    print(f"\nfoto berlabel: {len(df)} | label ada di data printing: {len(ok)}")
    for name, sub in (("semua berlabel", df), ("label terverifikasi di data printing", ok)):
        n = len(sub)
        print(f"[{name}, n={n}] OCR mentah exact {int(sub.raw_ok.sum())}/{n}, CER rata-rata {sub.cer.mean():.2f} | "
              f"+koreksi oracle {int(sub.oracle_ok.sum())}/{n} | end-to-end {int(sub.e2e_ok.sum())}/{n}")
    print(f"waktu OCR per foto: rata-rata {df.t.mean():.1f}s")


if __name__ == "__main__":
    main()
