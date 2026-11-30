"""Pemetaan passcode YGOPRODeck -> Konami ID YGOResources.

Urutan: (1) misc_info.konami_id, divalidasi silang dengan indeks nama EN;
(2) nama persis ternormalisasi yang unik; (3) saran fuzzy (TIDAK diterima otomatis).
"""
import re
import unicodedata

from rapidfuzz import fuzz, process


def norm_name(s: str) -> str:
    s = unicodedata.normalize("NFKC", s).casefold()
    s = s.replace("“", '"').replace("”", '"').replace("‘", "'").replace("’", "'")
    s = re.sub(r"[‐‑‒–—−]", "-", s)
    return re.sub(r"\s+", " ", s).strip()


def build_norm_index(idx_en: dict[str, list[int]]) -> dict[str, set[int]]:
    out: dict[str, set[int]] = {}
    for name, ids in idx_en.items():
        out.setdefault(norm_name(name), set()).update(ids)
    return out


def map_card(card: dict, idx_en: dict, norm_idx: dict) -> dict:
    name = card["name"]
    misc = (card.get("misc_info") or [{}])[0]
    kid = misc.get("konami_id")
    exact = set(idx_en.get(name, []))
    if kid:
        if not exact:
            return dict(konami_id=kid, method="misc_konami_id", conf=0.9, note="nama tidak ada di indeks EN")
        if kid in exact:
            return dict(konami_id=kid, method="misc_konami_id", conf=1.0, note=None)
        return dict(konami_id=kid, method="misc_konami_id", conf=0.5,
                    note=f"KONFLIK: indeks nama memetakan ke {sorted(exact)}")
    cands = norm_idx.get(norm_name(name), set())
    if len(cands) == 1:
        return dict(konami_id=next(iter(cands)), method="name_unique", conf=0.8, note=None)
    if len(cands) > 1:
        return dict(konami_id=None, method="unresolved", conf=0.0, note=f"nama ambigu: {sorted(cands)}")
    return dict(konami_id=None, method="unresolved", conf=0.0, note=None)


def fuzzy_suggestions(unresolved_names: list[str], norm_idx: dict, limit: int = 3, cutoff: float = 90):
    keys = list(norm_idx)
    res = {}
    for n in unresolved_names:
        hits = process.extract(norm_name(n), keys, scorer=fuzz.token_sort_ratio, limit=limit, score_cutoff=cutoff)
        if hits:
            res[n] = [(k, round(s, 1), sorted(norm_idx[k])) for k, s, _ in hits]
    return res
