# StrukParse ID — API Parser Struk & Invoice Bahasa Indonesia

Kirim teks struk/invoice berbahasa Indonesia, terima JSON terstruktur.
Prototipe: Python stdlib saja, tanpa dependensi, tanpa AI, tanpa biaya jalan.

## Menjalankan server

```bash
cd ~/workspace/api-struk
python3 server.py
# StrukParse ID jalan di http://localhost:8080
```

## Endpoint

### GET /health

```bash
curl -s http://localhost:8080/health
```

```json
{"status": "ok"}
```

### POST /v1/parse

Header `X-API-Key` wajib. Body JSON `{"text": "..."}` (teks struk).
Key demo: `demo-12345` (limit 100 request/hari).

```bash
curl -s -X POST http://localhost:8080/v1/parse \
  -H "Content-Type: application/json" \
  -H "X-API-Key: demo-12345" \
  -d '{"text": "KOPI SENJA\nJl. Braga No. 10, Bandung\nTanggal: 05-12-2026\n--------------------------------\nKopi Susu Gula Aren 2  36000\nCroissant Butter 1  18000\nAir Mineral 1  5000\n--------------------------------\nSubtotal  59.000\nPPN 11%  6.490\nTotal  65.490\nGoPay  65.490"}'
```

Respons (200):

```json
{
  "merchant": "KOPI SENJA",
  "date": "2026-12-05",
  "items": [
    {"name": "Kopi Susu Gula Aren", "qty": 2, "unit_price": 18000, "line_total": 36000},
    {"name": "Croissant Butter", "qty": 1, "unit_price": 18000, "line_total": 18000},
    {"name": "Air Mineral", "qty": 1, "unit_price": 5000, "line_total": 5000}
  ],
  "subtotal": 59000,
  "tax": 6490,
  "service_charge": null,
  "total": 65490,
  "cash_paid": null,
  "change": null,
  "payment_method": "GoPay",
  "currency": "IDR",
  "confidence": 1.0
}
```

Kode error: `401` key hilang/salah, `400` body bukan JSON / text kosong,
`429` kuota harian key habis, `422` parser gagal (server tetap jalan).
Respons sukses membawa header `X-RateLimit-Limit` dan
`X-RateLimit-Remaining`.

## Tambah key baru

Edit `keys.json` (server membaca ulang tiap request, tanpa restart):

```json
{
  "demo-12345": {"plan": "demo", "daily_limit": 100},
  "pelanggan-abc": {"plan": "pro", "daily_limit": 10000}
}
```

Pemakaian per key per hari tercatat otomatis di `usage.json`.

## Tes parser

```bash
python3 test_parse.py
```

Hasil tes (5 Des 2026, 20 sampel di `samples/`):

| Field | Akurasi |
|---|---|
| merchant | 20/20 = 100% |
| date | 20/20 = 100% |
| items | 20/20 = 100% |
| total | 20/20 = 100% |
| subtotal (sekunder) | 20/20 = 100% |
| tax (sekunder) | 20/20 = 100% |
| service_charge (sekunder) | 20/20 = 100% |
| payment_method (sekunder) | 20/20 = 100% |

**OVERALL: 80/80 = 100%** (target >= 80%).

Sampel 01–10 (tahap 1): Indomaret, Alfamart, warung, restoran, laundry,
invoice PT, apotek, warteg, toko kopi, parkir.
Sampel 11–20 (tahap 2): bengkel, salon, fotokopi/print, pom bensin,
toko elektronik, struk ATM, invoice freelance/desain, tiket bioskop,
Super Indo, struk berantakan (tanpa qty, harga tanpa "Rp", tanggal
DD-MM-YYYY).

Dua perbaikan parser di tahap 2 (dari sampel baru): kata "service" /
"tunai" di nama item ("Jasa Service", "Tarik Tunai") tidak lagi salah
dianggap baris label — pengecekan label kini posisional, dan angka
berlabel (subtotal/pajak/service) hanya diambil dari baris label.

## Batas prototipe

- Input baru teks (belum OCR gambar).
- Satu server, satu proses; `usage.json` ditulis per request
  (cukup untuk prototipe, belum untuk trafik besar).
- Belum ada hosting publik / listing marketplace — itu langkah berikutnya.
