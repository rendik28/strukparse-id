# Draf Listing RapidAPI — StrukParse ID

## Nama
**StrukParse ID — Indonesian Receipt & Invoice Parser API**

## Deskripsi singkat
Parse Indonesian receipt and invoice text into structured JSON. Merchant,
date, line items, subtotal, PPN tax, service charge, total and payment
method — in one call.

## Deskripsi panjang (untuk halaman listing)
StrukParse ID turns raw Indonesian receipt text into clean, structured
JSON. Paste the text of a struk from Indomaret, Alfamart, a warung,
restaurant, laundry, apotek, or a PT invoice (with 11% PPN), and get back
the merchant name, transaction date, every line item with quantity and
price, subtotal, tax, service charge, grand total, and payment method
(Tunai, QRIS, GoPay, OVO, DANA, debit). Built for Indonesian fintech,
POS, accounting and UMKM apps that need receipt data without building
their own parser. Response time is milliseconds — no AI model is called
per request.

- Kategori: Data
- Endpoint: `POST /v1/parse` (+ `GET /health`)
- Format: JSON, mata uang IDR

## Contoh request
```http
POST /v1/parse
Content-Type: application/json

{"text": "KOPI SENJA\n05/12/2026\n2 Kopi Susu Gula Aren 36000\n1 Croissant Butter 18000\nSubtotal 59000\nPPN 11% 6490\nTOTAL 65490\nGoPay 65490"}
```

## Contoh response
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
  "total": 65490,
  "payment_method": "GoPay",
  "currency": "IDR",
  "confidence": 1.0
}
```

## Harga (draf — boleh diubah)
| Plan | Harga | Kuota |
|---|---|---|
| BASIC | Gratis | 100 request/bulan |
| PRO | $10/bulan | 2.000 request/bulan |
| ULTRA | $29/bulan | 10.000 request/bulan |
| MEGA | $99/bulan | 50.000 request/bulan |
| Overage | $0,005/request | di atas kuota |

Harga mulai rendah karena biaya jalan API ini hampir nol (tanpa AI per
request). Naikkan nanti kalau sudah ada pelanggan dan ulasan.

## Uang: cara kerja & fakta penting
- Listing di RapidAPI **gratis**. RapidAPI potong **25%** dari setiap
  pembayaran (sejak 15 Nov 2025).
- Payout **hanya via PayPal** — tidak ada transfer bank langsung.
- Pembayaran telat: penjualan bulan Januari dibayar awal Maret
  (sekitar 5 minggu setelah akhir bulan), dikurangi fee RapidAPI +
  fee PayPal.
- Tidak ada jaminan pembeli: yang bayar cuma pelanggan PRO/ULTRA/MEGA.
  Pengguna BASIC gratis tidak menghasilkan uang.

## Checklist — yang harus dilakukan Rendik
1. Buat akun di rapidapi.com → buka **Studio** → **Add API Project**.
2. Isi **Payment Settings** dengan **email PayPal** kamu (tanpa ini
   tidak ada cara RapidAPI mengirim uang).
3. Deploy server dulu (lihat `HOSTING.md`), salin URL HTTPS-nya.
4. Di Studio: import `openapi.yaml`, set Base URL ke URL deploy.
5. Atur plan & harga sesuai tabel di atas, lalu **Publish**.
6. Ambil **Proxy Secret** (Studio → API ini → Gateway → Firewall
   Settings) → set sebagai env `RAPIDAPI_PROXY_SECRET` di hosting →
   redeploy. Sejak itu server hanya menerima request lewat RapidAPI.
7. Jangan pernah membagikan proxy secret ke siapa pun. Key demo
   `demo-12345` hanya untuk tes lokal, bukan untuk listing.
