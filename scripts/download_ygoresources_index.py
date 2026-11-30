"""Indeks nama YGOResources (en, ja). Dua request saja."""
from cbir.config import RAW_YGORES, YGORES_BASE, YGORES_MIN_INTERVAL
from cbir.http import PoliteClient, atomic_write


def main() -> None:
    client = PoliteClient(YGORES_MIN_INTERVAL)
    for lang in ("en", "ja"):
        r = client.get(f"{YGORES_BASE}/data/idx/card/name/{lang}")
        atomic_write(RAW_YGORES / f"idx_name_{lang}.json", r.content)
        print(lang, f"{len(r.content)/1e3:.0f} KB")


if __name__ == "__main__":
    main()
