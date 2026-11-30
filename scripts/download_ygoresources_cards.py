"""Unduh /data/card/{konami_id} untuk semua kartu terpetakan (cache permanen), lalu ingest prints."""
import json
import sys

from cbir.config import RAW_YGORES_CARD, YGORES_BASE, YGORES_MIN_INTERVAL
from cbir.db import connect
from cbir.http import PoliteClient, atomic_write


def ingest(con) -> int:
    con.execute("DELETE FROM print")
    n = 0
    for p in RAW_YGORES_CARD.glob("*.json"):
        d = json.loads(p.read_text(encoding="utf8"))
        kid = d["cardId"]
        for lang, cd in d["cardData"].items():
            for pr in cd.get("prints", []):
                con.execute("INSERT OR IGNORE INTO print VALUES (?,?,?,?)",
                            (kid, lang, pr["code"], pr.get("date") or None))
                n += 1
    con.commit()
    return n


def main() -> None:
    con = connect()
    ids = [r[0] for r in con.execute(
        "SELECT DISTINCT konami_id FROM card WHERE konami_id IS NOT NULL ORDER BY konami_id")]
    if "--ingest-only" not in sys.argv:
        client = PoliteClient(YGORES_MIN_INTERVAL)
        gone = []
        for i, kid in enumerate(ids, 1):
            dest = RAW_YGORES_CARD / f"{kid}.json"
            if dest.exists():
                continue
            r = client.get(f"{YGORES_BASE}/data/card/{kid}")
            if r is None:
                gone.append(kid)
                continue
            atomic_write(dest, r.content)
            if i % 500 == 0:
                print(f"{i}/{len(ids)}", flush=True)
        print("tidak ditemukan (404):", gone)
    print("prints diingest:", ingest(con))


if __name__ == "__main__":
    main()
