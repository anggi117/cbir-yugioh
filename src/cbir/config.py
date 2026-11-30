from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
RAW_YGOPRO = DATA / "raw" / "ygoprodeck"
RAW_YGORES = DATA / "raw" / "ygoresources"
RAW_YGORES_CARD = RAW_YGORES / "card"
IMG_FULL = DATA / "images" / "full"
IMG_CROPPED = DATA / "images" / "cropped"
DB_PATH = DATA / "db.sqlite"

YGOPRO_CARDINFO = "https://db.ygoprodeck.com/api/v7/cardinfo.php"
YGORES_BASE = "https://db.ygoresources.com"

# Batas sopan, jauh di bawah 20 req/detik milik YGOPRODeck.
YGOPRO_MIN_INTERVAL = 0.25
YGORES_MIN_INTERVAL = 0.35
USER_AGENT = "cbir-yugioh-student-project/0.1 (academic image-processing coursework)"
