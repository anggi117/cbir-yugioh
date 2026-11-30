from cbir.mapping import build_norm_index, map_card, norm_name

IDX = {
    '"Raise Moon" the City that Never Sleeps': [23552],
    "Black Luster Soldier": [1, 2],
    "Dark Magician": [4041],
}


def card(name, konami=None):
    return {"id": 1, "name": name, "misc_info": [{"konami_id": konami}] if konami else [{}]}


def test_norm_name_unifies_quotes_and_dashes():
    assert norm_name("“Raise Moon”  –  X") == '"raise moon" - x'


def test_konami_id_validated_by_name():
    m = map_card(card('"Raise Moon" the City that Never Sleeps', 23552), IDX, build_norm_index(IDX))
    assert (m["konami_id"], m["method"], m["conf"]) == (23552, "misc_konami_id", 1.0)


def test_konami_id_name_missing_is_lower_confidence():
    m = map_card(card("Kartu Baru", 99999), IDX, build_norm_index(IDX))
    assert m["konami_id"] == 99999 and m["conf"] == 0.9


def test_conflict_is_flagged_not_overwritten():
    m = map_card(card("Dark Magician", 777), IDX, build_norm_index(IDX))
    assert m["konami_id"] == 777 and m["conf"] == 0.5 and "KONFLIK" in m["note"]


def test_unique_name_fallback():
    m = map_card(card("dark magician"), IDX, build_norm_index(IDX))
    assert (m["konami_id"], m["method"]) == (4041, "name_unique")


def test_ambiguous_name_stays_unresolved():
    m = map_card(card("Black Luster Soldier"), IDX, build_norm_index(IDX))
    assert m["konami_id"] is None and m["method"] == "unresolved"
