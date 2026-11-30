"""Satu request: seluruh database kartu YGOPRODeck (dengan misc=yes -> konami_id)."""
import datetime as dt
import json

from cbir.config import RAW_YGOPRO, YGOPRO_CARDINFO, YGOPRO_MIN_INTERVAL
from cbir.http import PoliteClient, atomic_write


def main() -> None:
    client = PoliteClient(YGOPRO_MIN_INTERVAL)
    r = client.get(YGOPRO_CARDINFO, params={"misc": "yes"})
    data = r.content
    n = len(json.loads(data)["data"])
    stamp = dt.date.today().isoformat()
    atomic_write(RAW_YGOPRO / f"cardinfo_misc_{stamp}.json", data)
    atomic_write(RAW_YGOPRO / "cardinfo_misc_latest.json", data)
    print(f"{n} kartu, {len(data)/1e6:.1f} MB -> cardinfo_misc_{stamp}.json")


if __name__ == "__main__":
    main()
