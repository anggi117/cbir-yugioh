"""Unduh gambar galeri sekali (full + cropped), resumable. Jangan hotlink."""
import json
from concurrent.futures import ThreadPoolExecutor

from cbir.config import DATA, IMG_CROPPED, IMG_FULL
from cbir.db import connect
from cbir.http import PoliteClient, atomic_write

MIN_INTERVAL = 0.15  # ~6-7 req/detik total, jauh di bawah batas 20/detik


def fetch(client: PoliteClient, url: str, dest) -> str:
    if dest.exists():
        return "skip"
    r = client.get(url)
    if r is None:
        return "404"
    atomic_write(dest, r.content)
    return "ok"


def refresh_flags(con) -> None:
    for (iid,) in con.execute("SELECT image_id FROM card_image").fetchall():
        con.execute(
            "UPDATE card_image SET has_full=?, has_cropped=? WHERE image_id=?",
            ((IMG_FULL / f"{iid}.jpg").exists(), (IMG_CROPPED / f"{iid}.jpg").exists(), iid),
        )
    con.commit()


def main() -> None:
    con = connect()
    rows = con.execute("SELECT image_id, url_full, url_cropped FROM card_image ORDER BY image_id").fetchall()
    client = PoliteClient(MIN_INTERVAL)
    jobs = []
    for r in rows:
        if r["url_full"]:
            jobs.append((r["url_full"], IMG_FULL / f"{r['image_id']}.jpg", "full", r["image_id"]))
        if r["url_cropped"]:
            jobs.append((r["url_cropped"], IMG_CROPPED / f"{r['image_id']}.jpg", "cropped", r["image_id"]))
    missing, done = [], 0

    def run(j):
        try:
            return j, fetch(client, j[0], j[1])
        except Exception as e:  # catat dan lanjut; bisa diulang karena resumable
            return j, f"error:{e}"

    with ThreadPoolExecutor(4) as ex:
        for j, st in ex.map(run, jobs):
            done += 1
            if st not in ("ok", "skip"):
                missing.append({"image_id": j[3], "kind": j[2], "status": st, "url": j[0]})
            if done % 500 == 0:
                print(f"{done}/{len(jobs)} missing={len(missing)}", flush=True)
    (DATA / "images" / "missing.json").write_text(json.dumps(missing, indent=1), encoding="utf8")
    refresh_flags(con)
    print(f"selesai: {len(jobs)} job, {len(missing)} tidak tersedia/gagal")


if __name__ == "__main__":
    main()
