import json
from pathlib import Path

from cbir.meta import MetaVersion, parse_cards, parse_deck_stat, stats_version

FX = Path(__file__).parent / "fixtures"


def load(name):
    return json.loads((FX / name).read_text(encoding="utf8"))


def test_parse_cards_orders_normal_before_alt_and_reads_ocg():
    vs = parse_cards(load("ym_cards_faimena.json"))
    assert [v.alt_art for v in vs] == [False, True] or [v.alt_art for v in vs] == [False, False]
    first = vs[0]
    assert first.name == "Dracotail Faimena"
    assert first.decks[:2] == ["Dracotail", "Branded"] and first.decks_from == "ocg"
    assert first.rank == 569 and first.rank_from == "ocg"
    assert first.release == "2025-03-22"
    assert first.page_url.endswith("/cards/Dracotail%20Faimena")


def test_no_rank_sentinel_becomes_none_and_falls_back_to_general():
    vs = parse_cards(load("ym_cards_faimena.json"))
    other = [v for v in vs if v.release == "2026-08-29"][0]
    assert other.decks_from == "umum" and other.decks == ["Branded", "Dracotail"]
    assert other.rank == 133 and other.rank_from == "umum"


def test_parse_cards_is_defensive():
    assert parse_cards(None) == [] and parse_cards([]) == []


def test_deck_stat_percentage_and_copies():
    raw = load("ym_decktype_branded.json")
    ids = {"67a6f99899e3de283a567e6d", "67a6f9bc99e3de283a568402"}
    s = parse_deck_stat(raw, "Branded", ids)
    assert s is not None
    assert round(s.pct_decks) == 11 and s.avg_copies == 3 and s.sample == 9 and s.copies == {3: 11}
    assert s.cover and s.page_url.endswith("/tier-list/deck-types/Branded")


def test_deck_stat_missing_card_or_deck_returns_none():
    raw = load("ym_decktype_branded.json")
    assert parse_deck_stat(raw, "Branded", {"tidak-ada"}) is None
    assert parse_deck_stat(raw, "Deck Lain", {"67a6f9bc99e3de283a568402"}) is None
    assert parse_deck_stat(None, "Branded", set()) is None


def _mv(**kw):
    base = dict(card_id="x", name="X", name_ja="", alt_art=False, decks=[], decks_from="ocg", rank=None, rank_from="ocg", release="",
                handtrap=False, engine=False, floodgate=False, image_url="", page_url="u")
    base.update(kw)
    return MetaVersion(**base)


def test_alt_art_without_stats_borrows_them_from_the_version_that_has_data():
    standard = _mv(rank=14, decks=["A", "B"])
    alt = _mv(alt_art=True)
    assert stats_version([standard, alt], 1) is standard
    assert stats_version([standard, alt], 0) is standard


def test_version_with_its_own_stats_keeps_them_and_all_empty_stays_put():
    a, b = _mv(rank=3, decks=["A"]), _mv(rank=9, decks=["B", "C"])
    assert stats_version([a, b], 0) is a
    empty = [_mv(), _mv(alt_art=True)]
    assert stats_version(empty, 1) is empty[1]
