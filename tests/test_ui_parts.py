from cbir.ui_parts import SUBTYPE_ICON, facts_html, hasil_bootstrap


def spell(race):
    return {"frameType": "spell", "type": "Spell Card", "race": race}


def test_normal_spell_has_no_subtype_icon():
    h = facts_html(spell("Normal"))
    assert "魔" in h and "Spell Card" in h and "stype" not in h


def test_quick_play_and_continuous_spells_get_their_icon():
    assert 'class="stype"' in facts_html(spell("Quick-Play")) and "Quick-Play" in facts_html(spell("Quick-Play"))
    assert "Continuous" in facts_html(spell("Continuous")) and "stype" in facts_html(spell("Continuous"))


def test_every_known_subtype_renders_for_spell_and_trap():
    for kind in SUBTYPE_ICON:
        for frame, kanji in (("spell", "魔"), ("trap", "罠")):
            h = facts_html({"frameType": frame, "race": kind})
            assert kanji in h and kind in h and "<svg" in h


def test_trap_normal_has_no_icon_and_unknown_subtype_is_ignored():
    assert "stype" not in facts_html({"frameType": "trap", "race": "Normal"})
    assert "stype" not in facts_html(spell("Sesuatu"))


def test_monster_facts_unchanged():
    h = facts_html({"frameType": "effect", "attribute": "WATER", "level": 5, "race": "Spellcaster",
                    "type": "Effect Monster", "atk": 1300, "def": 2500})
    assert "水" in h and "ATK" in h and "1300" in h and "stype" not in h


def test_carousel_single_slide_has_no_script_dots_or_nav():
    from cbir.ui_parts import carousel_html
    h = carousel_html([("https://x/a.webp", "Artwork biasa")], 0, 0)
    assert "<script" not in h and "dots" not in h and "nav" not in h and h.count('class="slide"') == 1


def test_carousel_multi_slide_has_script_dots_nav_and_start():
    from cbir.ui_parts import carousel_html
    h = carousel_html([("https://x/a.webp", "Artwork biasa"), ("https://x/b.webp", "Alternate art")], 1, 3)
    assert h.count('class="slide"') == 2 and "<script" not in h and 'data-card="3"' in h and 'data-start="1"' in h
    assert h.count("<i class=") == 2 and 'class="on"' in h and "nav prev" in h and "nav next" in h
    assert "Alternate art" in h


def test_carousel_start_is_clamped_and_urls_escaped():
    from cbir.ui_parts import carousel_html
    h = carousel_html([('https://x/a.webp?x="1"&y=2', "A"), ("https://x/b.webp", "B")], 9, 0)
    assert 'data-start="1"' in h and "&quot;" in h


def test_bootstrap_injects_script_into_parent_document_once():
    from cbir.ui_parts import REFCAR_JS, refcar_bootstrap
    b = refcar_bootstrap()
    assert b.startswith("<script>") and "window.parent" in b and "createElement('script')" in b and "refcar-js" in b
    assert "__refcar" in REFCAR_JS and "MutationObserver" in REFCAR_JS and "pointerdown" in REFCAR_JS
    assert "</script>" not in REFCAR_JS  # aman disisipkan sebagai string


def test_hasil_bootstrap_scrolls_only_when_asked():
    on, off = hasil_bootstrap(True), hasil_bootstrap(False)
    assert "var go=true;" in on and "var go=false;" in off
    assert on.startswith("<script>") and "getElementById('hasil')" in on
