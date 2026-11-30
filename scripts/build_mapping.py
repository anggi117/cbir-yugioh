"""Bangun tabel card + card_image di SQLite dan laporan cakupan pemetaan."""
import json
from collections import Counter

from cbir.config import DATA, RAW_YGOPRO, RAW_YGORES
from cbir.db import connect
from cbir.mapping import build_norm_index, fuzzy_suggestions, map_card


def main() -> None:
    cards = json.load(open(RAW_YGOPRO / "cardinfo_misc_latest.json", encoding="utf8"))["data"]
    idx_en = json.load(open(RAW_YGORES / "idx_name_en.json", encoding="utf8"))
    norm_idx = build_norm_index(idx_en)

    con = connect()
    con.execute("DELETE FROM card_image")
    con.execute("DELETE FROM card")
    methods, unresolved, conflicts = Counter(), [], []
    n_img = 0
    for c in cards:
        m = map_card(c, idx_en, norm_idx)
        methods[(m["method"], m["conf"])] += 1
        if m["method"] == "unresolved":
            unresolved.append(c)
        if m["conf"] == 0.5:
            conflicts.append((c["name"], m["note"]))
        frame = c.get("frameType", "")
        con.execute(
            "INSERT INTO card VALUES (?,?,?,?,?,?,?,?,?)",
            (c["id"], m["konami_id"], c["name"], c.get("type"), frame,
             int("pendulum" in frame), m["method"], m["conf"], m["note"]),
        )
        for i, im in enumerate(c["card_images"]):
            con.execute(
                "INSERT INTO card_image(image_id,passcode,artwork_index,url_full,url_small,url_cropped)"
                " VALUES (?,?,?,?,?,?)",
                (im["id"], c["id"], i, im.get("image_url"), im.get("image_url_small"), im.get("image_url_cropped")),
            )
            n_img += 1
    con.commit()

    sugg = fuzzy_suggestions([c["name"] for c in unresolved], norm_idx)
    report = {
        "cards": len(cards),
        "images": n_img,
        "pendulum": con.execute("SELECT COUNT(*) FROM card WHERE is_pendulum=1").fetchone()[0],
        "by_method": {f"{k[0]}@{k[1]}": v for k, v in methods.items()},
        "unresolved": len(unresolved),
        "unresolved_by_frame": Counter(c.get("frameType") for c in unresolved).most_common(),
        "conflicts": conflicts,
        "fuzzy_suggestions_not_auto_accepted": sugg,
    }
    (DATA / "mapping_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf8")
    print(json.dumps({k: v for k, v in report.items() if k != "fuzzy_suggestions_not_auto_accepted"},
                     ensure_ascii=False, indent=1))
    print("saran fuzzy (perlu tinjauan):", len(sugg))
    for n, s in list(sugg.items())[:15]:
        print(" ", n, "->", s[0])


if __name__ == "__main__":
    main()
