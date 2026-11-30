"""Evaluasi pipeline lengkap seperti di aplikasi (Recognizer: pencarian utuh + tahap potongan) pada foto berlabel.

Satu kartu : benar bila hasil dengan keyakinan tertinggi (inlier terbanyak) = kartu label.
Multi-kartu: recall = berapa kartu berlabel (passcode unik) muncul di antara hasil; presisi = hasil yang benar.
"""
import time

import cv2
import pandas as pd
from statsmodels.stats.proportion import proportion_confint

from cbir.config import DATA
from cbir.recognize import Recognizer


def main():
    lab = pd.read_csv(DATA / "samples" / "labels.csv", dtype=str, keep_default_na=False)
    rec = Recognizer()
    rec.recognize(cv2.imread(str(DATA / "samples" / "sample24_ddd_wave_caesar_hand_ae.webp"))[:300, :300])
    rows = []
    for f, g in lab.groupby("file", sort=False):
        img = cv2.imread(str(DATA / "samples" / f))
        t0 = time.perf_counter()
        res = rec.recognize(img)
        dt = time.perf_counter() - t0
        truth = {int(x) for x in g.passcode}
        found = {r.best.passcode for r in res} & truth
        rows.append(dict(file=f, group=g.iloc[0].group, diff=(g.art_in_gallery == "beda").any(), n_truth=len(truth),
                         n_res=len(res), top1_ok=bool(res) and max(res, key=lambda r: r.best.inliers).best.passcode in truth,
                         n_ok=sum(r.best.passcode in truth for r in res), found=len(found),
                         status=",".join(r.status for r in res), secs=round(dt, 1)))
        print(f"{f[:44]:44s} {dt:5.1f}s  benar {rows[-1]['n_ok']}/{len(res)} hasil, {len(found)}/{len(truth)} label  [{rows[-1]['status']}]",
              flush=True)
    df = pd.DataFrame(rows)
    df.to_csv(DATA / "out" / "eval_pipeline.csv", index=False)
    s = df[(df.group == "single") & ~df["diff"]]
    k, n = int(s.top1_ok.sum()), len(s)
    lo, hi = proportion_confint(k, n, method="wilson")
    print(f"\nSATU KARTU (tanpa kartu beda-artwork): Top-1 {k}/{n} = {k / n:.0%}  CI95 [{lo:.0%}, {hi:.0%}]")
    print("  gagal:", list(s[~s.top1_ok].file.str.slice(0, 40)))
    m = df[df.group == "multi"]
    print(f"MULTI-KARTU ({len(m)} foto): kartu berlabel ditemukan {int(m.found.sum())}/{int(m.n_truth.sum())}; "
          f"hasil benar {int(m.n_ok.sum())}/{int(m.n_res.sum())}")
    print(f"waktu: rata-rata {df.secs.mean():.1f}s, median {df.secs.median():.1f}s, maks {df.secs.max():.1f}s")


if __name__ == "__main__":
    main()
