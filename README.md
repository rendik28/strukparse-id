# StrukParse ID — API Parser Struk & Invoice Bahasa Indonesia

Kirim teks struk atau invoice berbahasa Indonesia, terima JSON terstruktur
dalam hitungan milidetik. Merchant, tanggal, item belanja, subtotal, PPN,
service charge, total, dan metode bayar — dalam satu panggilan.

**Live:** https://rendik28.pythonanywhere.com
**Marketplace:** RapidAPI — [StrukParse ID di RapidAPI](https://rapidapi.com/rendik28/api/strukparse-id-indonesian-receipt-invoice-parser-api)

Produk lain dari server yang sama (semua live di RapidAPI):
- [Jadwal Sholat Indonesia](https://rapidapi.com/rendik28/api/jadwal-sholat-indonesia-prayer-times-api) — jadwal sholat harian per kota, metode Kemenag RI
- [Cuaca Indonesia (BMKG)](https://rapidapi.com/rendik28/api/cuaca-indonesia-bmkg-weather-forecast-api) — prakiraan cuaca 3 hari per kota, sumber BMKG
- [Gempa Terkini Indonesia (BMKG)](https://rapidapi.com/rendik28/api/gempa-terkini-indonesia-bmkg-earthquake-api) — gempa terbaru dan dirasakan, sumber BMKG
- [Horoskop Harian Indonesia](https://rapidapi.com/rendik28/api/horoskop-harian-indonesia-daily-horoscope-api) — horoskop harian per zodiak

Dibangun untuk aplikasi kasir/POS, fintech, akuntansi, dan UMKM Indonesia
yang butuh data struk tanpa membangun parser sendiri. Tanpa AI per request,
jadi cepat dan murah.

## Cara pakai (lewat RapidAPI)

Daftar gratis di RapidAPI, subscribe paket **BASIC (gratis, 100 request/bulan)**,
lalu panggil endpoint lewat proxy RapidAPI:

```bash
curl -X POST https://strukparse-id-indonesian-receipt-invoice-parser-api.p.rapidapi.com/v1/parse \
  -H "Content-Type: application/json" \
  -H "X-RapidAPI-Key: KEY_KAMU" \
  -H "X-RapidAPI-Host: strukparse-id-indonesian-receipt-invoice-parser-api.p.rapidapi.com" \
  -d '{"text": "KOPI SENJA\n05/12/2026\n2 Kopi Susu Gula Aren 36000\n1 Croissant Butter 18000\nSubtotal 59000\nPPN 11% 6490\nTOTAL 65490\nGoPay 65490"}'
```

Respons (200):

```json
{
  "merchant": "KOPI SENJA",
  "date": "2026-12-05",
  "items": [
    {"name": "Kopi Susu Gula Aren", "qty": 2, "unit_price": 18000, "line_total": 36000},
    {"name": "Croissant Butter", "qty": 1, "unit_price": 18000, "line_total": 18000}
  ],
  "subtotal": 59000,
  "tax": 6490,
  "service_charge": null,
  "total": 65490,
  "payment_method": "GoPay",
  "currency": "IDR",
  "confidence": 1.0
}
```

> Host RapidAPI di atas mengikuti pola standar; cek host persisnya di halaman
> listing RapidAPI setelah publish.

## Harga

| Paket | Harga | Kuota |
|---|---|---|
| BASIC | Gratis | 100 request/bulan |
| PRO | $10/bulan | 2.000 request/bulan |
| ULTRA | $29/bulan | 10.000 request/bulan |
| MEGA | $99/bulan | 50.000 request/bulan |
| Overage | $0,005/request | di atas kuota |

## Endpoint

- `GET /health` → `{"status": "ok"}`
- `POST /v1/parse` — body JSON `{"text": "..."}` (teks struk/invoice).
  Kode error: `400` body bukan JSON / text kosong, `401` key tidak valid,
  `429` kuota paket habis. Respons sukses membawa header `X-RateLimit-Limit`
  dan `X-RateLimit-Remaining`.

## Akurasi

Diuji pada 20 sampel struk nyata (Indomaret, Alfamart, warung, restoran,
laundry, invoice PT, apotek, warteg, toko kopi, bengkel, salon, pom bensin,
toko elektronik, struk ATM, tiket bioskop, dan lainnya): **80/80 = 100%**
untuk merchant, tanggal, item, total, subtotal, pajak, service charge, dan
metode bayar. Lihat `samples/` dan `test_parse.py`.

## Cara kerja

Parser berbasis aturan (rule-based), Python stdlib saja — tanpa dependensi,
tanpa model AI per request. Cepat, deterministik, dan biaya jalan hampir nol.

## Batas saat ini

- Input berupa **teks** (hasil OCR atau salinan teks struk) — belum ada OCR gambar.
- Mata uang IDR.

## Menjalankan sendiri (lokal)

```bash
python3 server.py          # jalan di http://localhost:8080
python3 test_parse.py      # tes parser, 20/20 sampel
```

Key demo lokal `demo-12345` (limit 100 request/hari) hanya untuk tes lokal.
Server produksi hanya menerima request lewat proxy RapidAPI.

## Teks promosi siap pakai

Lihat `PROMOSI.md` — teks posting Bahasa Indonesia & Inggris, siap salin-tempel.
