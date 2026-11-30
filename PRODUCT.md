# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

Pengguna Indonesia yang memegang kartu Yu-Gi-Oh! OCG Jepang (JP) dan Asian-English (AE).

- **Kolektor dan pemain** (utama): memotret kartu di tangan, sleeve, binder, atau playmat, lalu ingin segera tahu kartu apa itu, printed code-nya, deck mana yang memakainya di meta OCG, dan di mana mengecek harga.
- **Dosen/penilai tugas Pengolahan Citra**: menilai apakah pipeline CBIR (deteksi kartu, DINOv2, verifikasi SIFT/RANSAC) bekerja pada foto nyata, bukan gambar bersih.
- **Pemilik toko atau penjual kartu**: mendata atau mengecek kartu dengan cepat.

Dipakai dari ponsel dan PC. Foto bisa berisi satu atau beberapa kartu sekaligus.

## Product Purpose

Duel Scanner mengenali kartu Yu-Gi-Oh! dari sebuah foto lewat kemiripan gambar (Content-Based Image Retrieval), lalu menampilkan identitas kartu, printed code JP/AE, statistik meta OCG, dan tautan cek harga ke toko. Ini tugas kuliah Pengolahan Citra: inti nilainya adalah pengenalan gambar yang terukur, bukan pencarian berdasarkan nama. Sukses berarti kartu yang benar muncul dari foto kondisi nyata (foil, sleeve, miring, latar ramai) dengan akurasi yang bisa dilaporkan jujur beserta ketidakpastiannya.

## Positioning

Pencarian kartu berdasarkan **gambar kartu itu sendiri** terhadap 14.767 kartu referensi, dengan data cetakan Asia (JP/AE) dari YGOResources dan statistik pemakaian deck OCG dari Yu-Gi-Oh! Meta milik pengguna. Situs katalog biasa mengharuskan mengetik nama kartu; produk ini cukup difoto.

## Operating Context

- Berjalan lokal di laptop pengguna (Python 3.12, Streamlit, CPU saja); tidak dipublikasikan. Keputusan ini bisa berubah, tetapi belum ada rencana hosting.
- Galeri referensi (gambar YGOPRODeck) diunduh dan disimpan lokal, tidak di-commit, karena gambar kartu berhak cipta Konami.
- Data kartu: YGOPRODeck (gambar, nama, passcode); YGOResources (Konami ID, printing, nama Jepang); Yu-Gi-Oh! Meta (deck, peringkat, versi artwork, gambar referensi).
- Foto uji adalah 41 foto bebas milik pengguna di `data/samples/` dengan label di `labels.csv`.

## Capabilities and Constraints

- Mengenali satu atau banyak kartu per foto; kandidat lain tersedia bila salah.
- Cetakan hanya JP (OCG) dan AE (Asian-English). Format meta hanya OCG. Kartu Pendulum dikecualikan dari uji; Skill Card boleh.
- Satu kartu dapat punya beberapa versi artwork (biasa dan alternate art); kartu overframe terus bertambah di set baru dan harus didukung.
- **Harga tidak diambil otomatis dari toko.** ToS TCG Corner melarang scraping; aplikasi hanya menyusun tautan pencarian (TCG Corner, Yuyutei, Google) yang dibuka pengguna sendiri.
- API Yu-Gi-Oh! Meta bersifat internal tanpa dokumentasi resmi: dibaca dengan jeda, cache disk, dan gagal dengan tenang.
- Gambar versi kartu dari CDN Yu-Gi-Oh! Meta hanya tersedia pada lebar 360px.
- Tidak ada data harga, API toko, atau pemetaan ID universal; pemetaan YGOPRODeck↔YGOResources memakai `konami_id` (cocok 60/60 sampel acak).
- Istilah yang dipakai: printed code (kode set), print, alternate art, overframe, OCG, AE.

## Brand Commitments

- Nama: **Duel Scanner**. Proyek terpisah dari Yu-Gi-Oh! Meta; situs itu hanya sumber data dan tujuan tautan.
- Bahasa antarmuka: Inggris, polos dan singkat; hindari nada marketing atau bahasa yang terdengar ditulis AI (diputuskan pengguna 2026-10-06).
- Antarmuka mengikuti `DESIGN.md` ("The Dark Console", palet "Lapis and gold": biru-hitam Mesir dengan emas kuningan, logo Eye of Wdjat; landing bergaya panggung hitam Apple iPhone 18 Pro dari Refero, lalu konsol tiga panel setelah ada foto; Inter untuk UI, Cinzel untuk judul dan nama kartu, JetBrains Mono untuk kode dan angka), mendukung PC dan ponsel (2026-10-07).
- Teks penjelasan seminimal mungkin; visual harus jelas tanpa dijelaskan. Desain datar atau generik ditolak.

## Evidence on Hand

- Galeri 14.767 gambar kartu dan indeks DINOv2 di `data/` (lokal).
- 41 foto uji nyata dengan label; 48 kartu unik, 9 foto multi-kartu, 7 overframe.
- Hasil terukur: DINOv2-S + verifikasi SIFT/RANSAC benar 24 dari 29 (83%, interval 95% 65–92%) pada foto satu kartu di galeri penuh; foto yang sama dipakai menyetel pipeline, jadi angkanya cenderung optimistis. Pembanding klasik (dHash) 48%.
- Tidak ada: set uji terkontrol sesuai protokol, data harga, testimoni, atau pengguna nyata di luar pemilik proyek. Jangan dikarang.

## Product Principles

1. **Foto nyata adalah kondisi dasar.** Foil, sleeve, tangan, playmat ramai, dan banyak kartu sekaligus bukan kasus tepi.
2. **Jawaban lewat visual, bukan penjelasan.** Layar menjawab: kartu apa, print mana, dipakai di deck apa, cek harga di mana, tanpa kalimat bantuan.
3. **Sumber data tetap sah.** Gambar lokal, harga lewat tautan, API dibaca dengan sopan dan di-cache.
4. **Jujur soal ketidakpastian.** Angka dilaporkan beserta interval dan keterbatasannya; pengguna selalu bisa mengoreksi hasil.
5. **Satu produk untuk ponsel dan PC.** Pengalaman geser dan sentuh sama pentingnya dengan layar lebar.

## Accessibility & Inclusion

- Wajib responsif untuk ponsel dan PC; target sentuh minimal ±42px.
- Menghormati preferensi "kurangi gerakan" (animasi pemindai berhenti).
- Gambar kartu memakai teks alternatif (nama kartu/versi).
