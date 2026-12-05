# HANDOFF — 4 Produk API Baru (5 Des 2026)

Repo: https://github.com/rendik28/strukparse-id (branch main)
Live: https://rendik28.pythonanywhere.com (PythonAnywhere gratis, WSGI)
Kode di: `sholat.py`, `bmkg.py`, `horoskop.py`, `server.py`, `wsgi.py`
Tes: `python3 test_products.py` (50+ cek) + `python3 test_parse.py` (tetap 100%)

**Yang TIDAK berubah:** `GET /health` dan `POST /v1/parse` — perilaku
sama persis (tes regresi: parse KOPI SENJA total 18000 tetap lolos).

---

## (a) Hasil validasi tiap produk

### 1. Sholat — GET /v1/sholat?kota=Jakarta&tanggal=2026-12-05
- Metode: Kemenag RI — Subuh 20°, Isya 18°, Ashar Syafi'i (faktor 1),
  Maghrib = terbenam, Imsak = Subuh − 10 mnt, ihtiyat
  (Subuh +2, Terbit −3, Dzuhur +3, Ashar +2, Maghrib +3, Isya +2),
  tiap waktu dibulatkan ke atas ke menit berikutnya.
- Referensi resmi: bimasislam.kemenag.go.id via
  `api.myquran.com/v2/sholat/jadwal/1301/2026/12/05` —
  Imsak 03:57, Subuh 04:07, Terbit 05:26, Dzuhur 11:47, Ashar 15:12,
  Maghrib 18:00, Isya 19:15.
- **Hasil hitung: Imsak 03:57, Subuh 04:07, Terbit 05:27 (+1), Dzuhur
  11:47, Ashar 15:12, Maghrib 18:00, Isya 19:15 — selisih maks 1 menit
  (toleransi ≤ 2 menit). LOLOS.**
- 30 kota didukung (WIB/WITA/WIT); urutan waktu masuk akal di 30 kota
  × 2 tanggal; kota tidak dikenal → 400 + daftar kota.

### 2. Cuaca — GET /v1/cuaca?kota=Jakarta (atau ?adm4=31.71.03.1001)
- Sumber: `api.bmkg.go.id/publik/prakiraan-cuaca?adm4=<kode>` — data
  terbuka BMKG, gratis, tanpa key. **BUKAN Open-Meteo** (gratisnya
  hanya non-komersial, dilarang untuk produk berbayar).
- **30/30 kota lolos fetch live dari VM** (via modul `bmkg.get_cuaca`):
  tiap kota mengembalikan ≥ 8 slot prakiraan 3 hari, lengkap dengan
  suhu/cuaca/kelembapan/angin. Kode adm4 per kota diverifikasi satu per
  satu ke api.bmkg.go.id (sumber kode: data Kepmendagri 2025).
- Cache in-memory TTL 15 menit (limit BMKG 60 req/menit/IP).
- Setiap respons membawa `"sumber": "BMKG"`.
- Kota tidak dikenal → 400 + daftar kota; adm4 tidak valid → 400
  (BMKG mengembalikan HTTP 404 untuk kode salah).

### 3. Gempa — GET /v1/gempa, /v1/gempa/terkini, /v1/gempa/dirasakan
- Sumber: feed JSON terbuka BMKG — `data.bmkg.go.id/DataMKG/TEWS/`:
  `autogempa.json` (terbaru), `gempaterkini.json` (M5+, 15),
  `gempadirasakan.json` (dirasakan, 15).
- **Dari VM (internet penuh): ketiga endpoint lolos live** — terbaru
  M4.4 barat Seluma, terkini 15 gempa (terbesar M5.5 Mbai-Nagekeo),
  dirasakan 15 gempa. Setiap respons membawa `"sumber": "BMKG"`.
- Cache TTL 60 detik.
- **PERINGATAN: dari PythonAnywhere gratis, feed ini kemungkinan besar
  GAGAL** (lihat (c) di bawah). Fallback mirror sudah diimplementasikan
  — lihat (c).

### 4. Horoskop — GET /v1/horoskop?zodiak=aries (atau ?tanggal=YYYY-MM-DD)
- Teks ditulis SENDIRI (original), 7 varian "umum" per zodiak + 3 teks
  pendek per kategori karier/cinta/keuangan. Pemilihan deterministik
  lewat hash MD5 (tanggal + zodiak + kategori).
- **Tes lolos:** tanggal sama → teks sama; 30 hari berbeda → 7 varian
  umum muncul untuk Aries; 12 zodiak + 4 kategori semua ada; alias
  (cancer→Kanker, pises→Pises) jalan; tanggal lahir 1990-04-15 →
  Aries, 1990-01-15 → Kaprikornus; zodiak tidak dikenal → 400.
- Tidak butuh data luar — jalan di hosting mana pun.

### Auth & HTTP (semua lolos)
- `/health` publik tanpa auth, di kedua mode auth.
- Tanpa key → 401; demo key → 200; key salah → 401.
- Mode `RAPIDAPI_PROXY_SECRET`: tanpa secret → 401, secret salah →
  401, secret cocok → 200 (termasuk `/v1/parse` — regresi lolos).
- HTTP lokal dites di **http.server dan wsgiref** (query string sampai
  lewat WSGI setelah perbaikan `wsgi.py` — PATH_INFO tidak membawa
  query, jadi `QUERY_STRING` kini ditempel ke path sebelum `handle()`).
- Total tes: **51 cek, semua lolos** (`python3 test_products.py`,
  dijalankan terakhir 5 Des 2026 ~16:59 WIB setelah push), termasuk
  **tes mirror: saat `data.bmkg.go.id` disimulasikan diblokir,
  `/v1/gempa` tetap 200 dari mirror GitHub** (`data_cache: mirror`).
  `python3 test_parse.py` tetap 100% (80/80).

---

## (b) Langkah deploy di PythonAnywhere (persis)

Di Bash console PythonAnywhere (akun rendik28), di `/home/rendik28/strukparse-id`:

```bash
cd /home/rendik28/strukparse-id
git pull origin main
python3 -m py_compile server.py wsgi.py sholat.py bmkg.py horoskop.py
python3 test_products.py    # harus: LOLOS semua, GAGAL: 0
python3 test_parse.py       # harus: OVERALL 80/80 = 100%
```

Lalu di tab **Web** → aplikasi `rendik28.pythonanywhere.com` → **Reload**.

Tes live (dari console PA atau mana pun; ganti `demo-12345` bila
`RAPIDAPI_PROXY_SECRET` sudah di-set — sesudah itu pakai header
`X-RapidAPI-Proxy-Secret` lewat RapidAPI, atau tes dari konsol PA
dengan env yang sama):

```bash
curl -s https://rendik28.pythonanywhere.com/health
curl -s "https://rendik28.pythonanywhere.com/v1/sholat?kota=jakarta&tanggal=2026-12-05" -H "X-API-Key: demo-12345"
curl -s "https://rendik28.pythonanywhere.com/v1/cuaca?kota=bandung" -H "X-API-Key: demo-12345"
curl -s "https://rendik28.pythonanywhere.com/v1/gempa/terkini" -H "X-API-Key: demo-12345"
curl -s "https://rendik28.pythonanywhere.com/v1/horoskop?zodiak=aries" -H "X-API-Key: demo-12345"
curl -s -X POST https://rendik28.pythonanywhere.com/v1/parse -H "X-API-Key: demo-12345" -H "Content-Type: application/json" -d '{"text": "KOPI SENJA\nTOTAL 18000\n"}'
```

Yang diharapkan: `/health` → `{"status": "ok"}`; sholat Subuh `04:07`;
cuaca `sumber: BMKG` + `jumlah_slot` ≥ 8; gempa `sumber: BMKG`;
horoskop `zodiak: Aries`; parse `total: 18000`.

---

## (c) PERINGATAN #1 — Allowlist internet PythonAnywhere gratis

Dicek 5 Des 2026 dari daftar allowlist
(https://www.pythonanywhere.com/whitelist/):

| Domain | Di allowlist? | Dampak |
|---|---|---|
| `api.bmkg.go.id` | **YA** | `/v1/cuaca` jalan dari PA |
| `data.bmkg.go.id` | **TIDAK** | `/v1/gempa` kemungkinan besar GAGAL dari PA |
| `api.github.com` | **YA** | Dipakai fallback mirror gempa |
| `raw.githubusercontent.com` | TIDAK | Jangan pakai untuk mirror |
| `cdn.jsdelivr.net` | YA | Alternatif mirror (tidak dipakai saat ini) |

**Perintah untuk dites dari konsol PA saat deploy** (sebelum Reload):

```bash
curl -s -m 15 "https://api.bmkg.go.id/publik/prakiraan-cuaca?adm4=31.71.03.1001" | head -c 200; echo
curl -s -m 15 "https://data.bmkg.go.id/DataMKG/TEWS/autogempa.json"; echo
curl -s -m 15 "https://api.github.com/repos/rendik28/strukparse-id/contents/data-bmkg/autogempa.json" | head -c 200; echo
```

- Bila perintah 1 berhasil → cuaca OK.
- Bila perintah 2 gagal (timeout / 403 / kosong) → gempa direct
  terkonfirmasi diblokir; lanjut ke fallback mirror.
- Bila perintah 3 berhasil → mirror OK.

**Fallback yang sudah diimplementasikan (bmkg.py):**
1. `get_gempa()` mencoba `data.bmkg.go.id` dulu (sumber `"live"`).
2. Bila gagal → ambil dari mirror GitHub via `api.github.com`
   (file `data-bmkg/*.json` di repo), sumber `"mirror"`, dan respons
   membawa `"data_cache": "mirror"` + catatan. Cache mirror 5 menit
   (rate limit GitHub tanpa auth 60 req/jam; maks 12 req/jam).
3. Bila keduanya gagal tapi ada cache lama → kembalikan cache lama
   dengan `"data_cache": "stale"`.
4. Bila tidak ada cache sama sekali → HTTP 502 dengan pesan error
   yang menjelaskan penyebabnya (bukan 500 misterius).
5. Mirror diisi otomatis: GitHub Action
   `docs/mirror-bmkg-workflow.yml` mengambil 3 feed BMKG tiap
   5 menit dan commit ke `data-bmkg/` bila berubah (file seed sudah
   ada di repo). **Action BELUM aktif**: file disimpan di `docs/`
   karena token gh CLI tidak punya scope `workflow` (push ke
   `.github/workflows/` ditolak GitHub) — salin file itu ke
   `.github/workflows/mirror-bmkg.yml` lewat web UI GitHub untuk
   mengaktifkannya. Sampai aktif, mirror berisi seed 5 Des 2026
   (data lama tapi valid) dan tetap lebih baik daripada 502.
6. Cuaca punya fallback yang sama (cache stale + 502 jelas), tapi
   tidak butuh mirror karena `api.bmkg.go.id` ada di allowlist.

**Bila mirror pun gagal dari PA** (mis. rate limit GitHub habis):
opsi jangka panjang — (a) naikkan paket PA berbayar (outbound bebas),
atau (b) pindahkan feed gempa ke hosting lain yang mengizinkan
`data.bmkg.go.id`. Jangan hapus endpoint gempa diam-diam: 502 dengan
pesan jelas lebih baik daripada data palsu.

**Catatan tanggal:** allowlist PA bisa berubah sewaktu-waktu. Bila
deploy dilakukan berminggu-minggu setelah 5 Des 2026, ulangi tes
curl di atas sebelum menyimpulkan.

---

## (d) Detail listing RapidAPI per produk

Harga sama untuk keempat produk (seperti StrukParse):
**BASIC gratis 100 req/bulan; PRO $10/bulan 2.000 req/bulan;
ULTRA $29/bulan 10.000 req/bulan; MEGA $99/bulan 50.000 req/bulan;
overage $0,005/request.** Payout via PayPal (email:
rendikpratama02@gmail.com). Origin yang sama
(https://rendik28.pythonanywhere.com) + proxy secret yang sama —
satu `RAPIDAPI_PROXY_SECRET` berlaku untuk semua endpoint `/v1/*`.

### 1. Sholat — file `openapi-sholat.yaml`
- Nama: **Jadwal Sholat Indonesia — Prayer Times API**
- Kategori: Data (atau Religion — pilih yang tersedia; Data aman)
- Deskripsi singkat: Jadwal sholat harian 30 kota Indonesia dengan metode Kemenag RI, akurat 1 menit dari jadwal resmi.
- Endpoint: `GET /v1/sholat`
- Keyword: prayer times, sholat, jadwal sholat, Indonesia, Kemenag, adhan, Islamic

### 2. Cuaca — file `openapi-cuaca.yaml`
- Nama: **Cuaca Indonesia — BMKG Weather Forecast API**
- Kategori: Data
- Deskripsi singkat: Prakiraan cuaca 3 hari untuk 30 kota Indonesia, langsung dari data terbuka BMKG.
- Endpoint: `GET /v1/cuaca`
- Keyword: weather, cuaca, BMKG, forecast, Indonesia, prakiraan cuaca

### 3. Gempa — file `openapi-gempa.yaml`
- Nama: **Gempa Terkini Indonesia — BMKG Earthquake API**
- Kategori: Data
- Deskripsi singkat: Gempa terbaru, M5+, dan dirasakan di Indonesia, langsung dari feed BMKG (dengan mirror bila hosting memblokir sumber).
- Endpoint: `GET /v1/gempa`, `GET /v1/gempa/terkini`, `GET /v1/gempa/dirasakan`
- Keyword: earthquake, gempa, BMKG, Indonesia, seismic, shakemap

### 4. Horoskop — file `openapi-horoskop.yaml`
- Nama: **Horoskop Harian Indonesia — Daily Horoscope API**
- Kategori: Data (atau Entertainment — pilih yang tersedia)
- Deskripsi singkat: Horoskop harian 12 zodiak berbahasa Indonesia (umum, karier, cinta, keuangan), teks original, berganti tiap hari.
- Endpoint: `GET /v1/horoskop`
- Keyword: horoscope, horoskop, zodiac, zodiak, Indonesia, daily

**Urutan listing yang disarankan:** Sholat → Cuaca → Horoskop →
Gempa terakhir (gempa butuh verifikasi mirror dari PA dulu; jangan
publish sebelum tes (c) di atas menunjukkan mirror jalan dari PA).
