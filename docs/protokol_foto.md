# Protokol Foto Uji (Fase 1B)

Tujuan: 40 kartu fisik difoto dengan kondisi yang konsisten supaya evaluasi bisa dibandingkan antar-kondisi.
Foto contoh yang sudah ada (`data/samples/sample01.webp`, kartu dalam sleeve + binder, ada glare) termasuk
kondisi *sleeve + glare* dan sudah menunjukkan bentuk data yang kita harapkan.

## 1. Persiapan
- Ponsel: kamera belakang, **tanpa filter, tanpa HDR agresif, tanpa beautify**. Format JPEG/HEIC asli.
  Kunci fokus pada kartu (ketuk layar). Jangan memakai zoom digital.
- Latar: satu warna polos kontras dengan tepi kartu (kain/kertas hitam atau abu gelap). Meja rata.
- Cahaya baseline: lampu ruangan merata atau dekat jendela; **tanpa sorotan langsung ke kartu**.
- Pilih 40 kartu: campur **OCG JP** dan **AE**, beragam tipe (Effect, Normal, Spell, Trap, Fusion/Synchro/Xyz/Link),
  minimal 2 Skill Card bila ada, beberapa foil. **Tanpa Pendulum.**
- Nomori kartu `k01` … `k40` (stiker kecil di wadah, bukan di kartu).

## 2. Daftar kondisi (per kartu)

Wajib untuk semua 40 kartu:

| Kode file | Kondisi | Cara |
|-----------|---------|------|
| `base` | Baseline | Tegak lurus, kartu memenuhi ±70% bingkai, tegak, tanpa sleeve atau sleeve bening tipis |
| `rot90`, `rot180` | Rotasi bidang | Kartu diputar 90° dan 180° (kamera tetap) |
| `rot20` | Rotasi kecil | Kartu miring ±20° |
| `tilt25` | Perspektif | Kamera miring ±25° dari tegak lurus |
| `tilt45` | Perspektif kuat | Kamera miring ±45° |
| `dim` | Cahaya redup | Lampu dimatikan sebagian, ISO/otomatis |
| `warm` | Cahaya hangat | Lampu kuning, tanpa lampu lain |
| `glare1` | Glare ringan | Sumber cahaya memantul sebagian pada kartu |
| `glare2` | Glare berat | Pantulan jelas menutup sebagian artwork |
| `blur1` | Blur ringan | Fokus sengaja meleset sedikit atau kamera bergerak |
| `far` | Jarak jauh | Kartu hanya ±30% bingkai |

Wajib untuk subset (sebanyak ±15 kartu, pilih yang berbeda-beda):

| Kode file | Kondisi |
|-----------|---------|
| `sleeve_clear` | Sleeve bening standar |
| `sleeve_matte` | Sleeve matte/ber-tekstur |
| `binder` | Di halaman binder/penyimpan kartu (seperti `sample01`) |

Total ±12 foto per kartu (±14–15 untuk subset), sekitar 500 foto. Ambil `base` **lebih dulu** untuk semua kartu;
foto kondisi gangguan disimpan terpisah dan tidak dipakai untuk menyetel parameter.

## 3. Penamaan dan folder

```
data/test/photos/
  k07_base.jpg
  k07_rot90.jpg
  k07_tilt25.jpg
  k07_glare2.jpg
  ...
data/test/cards.csv
```

Pola: `kNN_<kode kondisi>.jpg`. Jangan mengubah pola di tengah jalan. Bila mengambil ulang satu kondisi,
timpa filenya, jangan menambah akhiran baru.

## 4. `cards.csv` (satu baris per kartu, bukan per foto)

```csv
id,set_code,region,rarity,sleeve,frame_variant,catatan
k01,CH01-AE019,AE,Ultra Rare,ya,standar,
k02,DBGV-JP025,JP,Common,tidak,standar,
k03,UT01-JP007,JP,Ultimate Rare,ya,overframe,
```

- `frame_variant`: `standar` atau `overframe` (artwork melebar sampai menutupi bingkai kartu). Overframe dilaporkan
  sebagai subgrup tersendiri di evaluasi karena kotak artwork tetap tidak berlaku untuknya.

- `set_code`: **persis seperti tercetak** pada kartu (di bawah artwork, sisi kanan).
- `region`: `JP` atau `AE`.
- `rarity`: sesuai kartu bila Anda tahu; boleh dikosongkan.
- `sleeve`: apakah foto `base` memakai sleeve.
- `catatan`: bebas. Bila set code tidak ditemukan otomatis, tulis nama kartu di sini.

Passcode, nama kartu, dan Konami ID **tidak perlu** Anda tulis; saya cari otomatis dari `set_code`.
Angka 8 digit yang tercetak di kiri bawah kartu adalah passcode dan bisa dipakai sebagai pemeriksaan silang.

## 5. Pemeriksaan sebelum menyerahkan
- 40 kartu × minimal `base`.
- Tidak ada foto yang diedit/di-crop/di-filter.
- Semua nama file mengikuti pola.
- Set code terbaca jelas di foto `base` (zoom 100% masih terbaca). Bila tidak, foto ulang area bawah kartu.
