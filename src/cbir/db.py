import sqlite3

from .config import DB_PATH

SCHEMA = """
CREATE TABLE IF NOT EXISTS card (
  passcode INTEGER PRIMARY KEY,
  konami_id INTEGER,
  name_en TEXT NOT NULL,
  card_type TEXT,
  frame_type TEXT,
  is_pendulum INTEGER NOT NULL DEFAULT 0,
  map_method TEXT NOT NULL,
  map_confidence REAL NOT NULL,
  map_note TEXT
);
CREATE INDEX IF NOT EXISTS ix_card_konami ON card(konami_id);

CREATE TABLE IF NOT EXISTS card_image (
  image_id INTEGER PRIMARY KEY,
  passcode INTEGER NOT NULL REFERENCES card(passcode),
  artwork_index INTEGER NOT NULL,
  url_full TEXT, url_small TEXT, url_cropped TEXT,
  has_full INTEGER NOT NULL DEFAULT 0,
  has_cropped INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS ix_img_card ON card_image(passcode);

CREATE TABLE IF NOT EXISTS print (
  konami_id INTEGER NOT NULL,
  lang TEXT NOT NULL,
  code TEXT NOT NULL,
  date TEXT,
  PRIMARY KEY (konami_id, lang, code)
);
CREATE INDEX IF NOT EXISTS ix_print_code ON print(code);

CREATE TABLE IF NOT EXISTS price (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  set_code TEXT, region TEXT, rarity TEXT, condition TEXT,
  price REAL, currency TEXT, source TEXT, source_url TEXT,
  captured_at TEXT NOT NULL, note TEXT
);
"""


def connect() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(DB_PATH, timeout=120)
    con.row_factory = sqlite3.Row
    have = con.execute("SELECT COUNT(*) FROM sqlite_master WHERE type='table' AND name IN ('card','card_image','print','price')").fetchone()[0]
    if have < 4:  # buat skema hanya bila belum ada, supaya pembaca tidak berebut kunci tulis
        con.executescript(SCHEMA)
    return con
