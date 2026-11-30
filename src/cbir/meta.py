"""Statistik meta kartu dari API situs Yu-Gi-Oh! Meta (yugiohmeta.com), format OCG.

API ini internal (dipakai frontend situs itu sendiri, tanpa dokumentasi publik), jadi semua pembacaan dibuat defensif:
bila gagal, fungsi mengembalikan None dan aplikasi tetap berjalan tanpa bagian statistik.

Penyambungan: field `konamiID` di API itu SAMA dengan passcode YGOPRODeck (divalidasi 60/60 kartu acak) dan `gameId`
sama dengan Konami ID YGOResources.
"""
import hashlib
import json
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from urllib.parse import quote

import requests

from .config import DATA

SITE = "https://www.yugiohmeta.com"
API = SITE + "/api/v1"
IMG = "https://s3.duellinksmeta.com/cards/{id}_w360.webp"
CACHE_DIR = DATA / "cache" / "yugiohmeta"
TTL = 12 * 3600          # cache dianggap segar selama 12 jam
STALE_OK = 14 * 24 * 3600  # bila jaringan gagal, cache lama sampai 14 hari masih dipakai
MIN_INTERVAL = 0.25      # jeda minimum antar-request ke server
MAX_DECKS = 6            # jumlah deck-type yang diambil statistik detailnya (dan ikonnya)
NO_RANK = 1e300          # API memakai angka sangat besar (1.79e308) untuk "belum ada peringkat"
UA = "cbir-yugioh-student-project/0.1 (academic coursework; read-only, cached)"

_session = requests.Session()
_session.headers["User-Agent"] = UA
_last = [0.0]


@dataclass
class DeckStat:
    name: str
    pct_decks: float        # % deck pada deck-type itu yang memakai kartu (>=1 kopi)
    avg_copies: float       # rata-rata jumlah kopi di deck yang memakainya
    copies: dict            # {jumlah kopi: % deck}
    sample: int             # jumlah deck sampel
    cover: str = ""         # _id kartu sampul deck (untuk ikon)
    page_url: str = ""


@dataclass
class MetaVersion:
    card_id: str
    name: str
    name_ja: str
    alt_art: bool
    decks: list[str]        # deck-type OCG yang memakai kartu ini
    decks_from: str         # "ocg" atau "umum" (bila data belum dipisah per format)
    rank: int | None
    rank_from: str
    release: str            # tanggal rilis OCG (YYYY-MM-DD) atau ""
    handtrap: bool
    engine: bool
    floodgate: bool
    image_url: str
    page_url: str
    deck_stats: list[DeckStat] = field(default_factory=list)


def _cache_path(key: str):
    return CACHE_DIR / (hashlib.sha1(key.encode()).hexdigest()[:20] + ".json")


def _get_json(path: str, params: dict):
    """GET dengan cache disk (TTL), jeda sopan, dan cadangan cache lama saat jaringan gagal. None bila tak ada data."""
    key = path + "?" + "&".join(f"{k}={params[k]}" for k in sorted(params))
    cp = _cache_path(key)
    cached, age = None, None
    if cp.exists():
        try:
            blob = json.loads(cp.read_text(encoding="utf8"))
            cached, age = blob["data"], time.time() - blob["t"]
        except (ValueError, KeyError):
            cached = None
    if cached is not None and age < TTL:
        return cached
    for attempt in range(2):
        wait = _last[0] + MIN_INTERVAL - time.monotonic()
        if wait > 0:
            time.sleep(wait)
        _last[0] = time.monotonic()
        try:
            r = _session.get(API + path, params=params, timeout=15)
            if r.status_code == 200:
                data = r.json()
                CACHE_DIR.mkdir(parents=True, exist_ok=True)
                cp.write_text(json.dumps({"t": time.time(), "data": data}, ensure_ascii=False), encoding="utf8")
                return data
        except (requests.RequestException, ValueError):
            pass
        time.sleep(1 + attempt)
    if cached is not None and age < STALE_OK:
        return cached
    return None


def _date(s) -> str:
    return str(s)[:10] if s else ""


def _rank(v) -> int | None:
    try:
        v = float(v)
    except (TypeError, ValueError):
        return None
    return None if v >= NO_RANK or v <= 0 else int(v)


def parse_cards(raw) -> list[MetaVersion]:
    """Ubah daftar kartu dari API menjadi daftar versi (biasa dan alternate art). Murni, tanpa jaringan."""
    out = []
    for x in raw or []:
        decks, src = list(x.get("deckTypesOCG") or []), "ocg"
        if not decks and x.get("deckTypes"):
            decks, src = list(x["deckTypes"]), "umum"
        rk, rsrc = _rank(x.get("ocgPopRank")), "ocg"
        if rk is None:
            rk, rsrc = _rank(x.get("popRank")), "umum"
        out.append(MetaVersion(
            card_id=x["_id"], name=x.get("name", ""), name_ja=x.get("name_ja") or "",
            alt_art=bool(x.get("alternateArt")), decks=decks, decks_from=src, rank=rk, rank_from=rsrc,
            release=_date(x.get("ocgRelease")), handtrap=bool(x.get("handtrap")), engine=bool(x.get("engine")),
            floodgate=bool(x.get("floodgate")), image_url=IMG.format(id=x["_id"]),
            page_url=f"{SITE}/cards/{quote(x.get('name', ''), safe='')}"))
    # versi biasa dulu, lalu alternate art
    return sorted(out, key=lambda v: v.alt_art)


def parse_deck_stat(raw, deck_name: str, card_ids: set[str]) -> DeckStat | None:
    """Ambil statistik kartu di dalam satu deck-type (hanya OCG). Murni, tanpa jaringan."""
    for d in raw or []:
        if d.get("name") != deck_name:
            continue
        b = d.get("deckBreakdownOCG") or {}
        for c in b.get("cards", []):
            if c.get("card") in card_ids:
                copies = {int(c["at"]): c["per"]} if c.get("at") is not None else {}
                for o in c.get("otherPers", []):
                    copies[int(o["at"])] = o["per"]
                copies = dict(sorted((k, v) for k, v in copies.items() if k > 0 and v))
                return DeckStat(deck_name, round(float(c.get("totalPer", 0)), 1), float(c.get("avgAt", 0)),
                                copies, int(b.get("total", 0)), str(d.get("card") or ""),
                                f"{SITE}/tier-list/deck-types/{quote(deck_name, safe='')}")
        return None
    return None


def stats_version(versions: list[MetaVersion], sel: int) -> MetaVersion:
    """Version whose usage stats to show for the selected art. Stats belong to the card, so when the chosen art has no rank and
    no decks (typical for alternate art), borrow them from the version that does."""
    chosen = versions[sel]
    if chosen.decks or chosen.rank:
        return chosen
    donors = [x for x in versions if x.decks or x.rank]
    return max(donors, key=lambda x: len(x.decks)) if donors else chosen


def fetch_versions(passcode: int) -> list[MetaVersion] | None:
    raw = _get_json("/cards", {"konamiID": int(passcode)})
    return None if raw is None else parse_cards(raw)


def fetch_deck_stats(version: MetaVersion, all_ids: set[str]) -> list[DeckStat]:
    names = version.decks[:MAX_DECKS]
    if not names:
        return []

    def one(n):
        return parse_deck_stat(_get_json("/deck-types", {"name": n, "limit": 5}), n, all_ids)

    with ThreadPoolExecutor(max_workers=min(4, len(names))) as ex:
        stats = [s for s in ex.map(one, names) if s]
    return sorted(stats, key=lambda s: -s.pct_decks)


def meta_for_card(passcode: int):
    """Return (versi_list, ids) atau None. Statistik deck dilampirkan ke tiap versi."""
    versions = fetch_versions(passcode)
    if not versions:
        return None
    ids = {v.card_id for v in versions}
    for v in versions:
        v.deck_stats = fetch_deck_stats(v, ids)
    return versions


def thumbnail(card_id: str):
    """Unduh sekali gambar kecil versi kartu ke cache lokal; None bila gagal."""
    p = CACHE_DIR / "img" / f"{card_id}.webp"
    if p.exists():
        return p
    try:
        r = _session.get(IMG.format(id=card_id), timeout=15)
        if r.status_code == 200 and r.content:
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(r.content)
            return p
    except requests.RequestException:
        pass
    return None


def deck_icon(cover_id: str, size: int = 160):
    """Ikon deck: potongan artwork (persegi) dari kartu sampul deck, disimpan sekali di cache lokal."""
    if not cover_id:
        return None
    p = CACHE_DIR / "deck_icon" / f"{cover_id}_{size}.jpg"
    if p.exists():
        return p
    src = thumbnail(cover_id)
    if src is None:
        return None
    import cv2

    from .preprocess import ART_BOX
    im = cv2.imread(str(src))
    if im is None:
        return None
    h, w = im.shape[:2]
    x, y, bw, bh = ART_BOX
    art = im[int(y * h):int((y + bh) * h), int(x * w):int((x + bw) * w)]
    art = cv2.resize(art, (size, size), interpolation=cv2.INTER_AREA)
    p.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(p), art, [cv2.IMWRITE_JPEG_QUALITY, 86])
    return p
