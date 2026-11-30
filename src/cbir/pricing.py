"""Tautan cek harga. Aplikasi TIDAK mengirim request ke situs toko: hanya menyusun URL pencarian yang dibuka
pengguna sendiri di browser-nya.

Pola URL dicek pada 2026-10-02 dengan membuka halaman hasilnya satu kali (keduanya mengembalikan halaman pencarian):
- TCG Corner: pencarian produk berdasarkan NAMA Inggris.
- Yuyutei  : pencarian berdasarkan NAMA Jepang (parameter formulir `search_word`).
"""
from urllib.parse import quote_plus

TCGCORNER_SEARCH = "https://tcg-corner.com/search?type=product&q={q}"
YUYUTEI_SEARCH = "https://yuyu-tei.jp/sell/ygo/s/search?search_word={q}"


def tcgcorner_url(name_en: str) -> str:
    return TCGCORNER_SEARCH.format(q=quote_plus(name_en))


def yuyutei_url(name_ja: str) -> str:
    return YUYUTEI_SEARCH.format(q=quote_plus(name_ja))


def google_url(query: str) -> str:
    return "https://www.google.com/search?q=" + quote_plus(f"{query} yugioh price")
