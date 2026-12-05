# Hosting — StrukParse ID

Server sudah siap deploy: `server.py` bind `0.0.0.0`, baca `PORT` dari env,
tanpa dependensi (stdlib saja). Yang dibutuhkan: 1 service kecil yang selalu
bisa dihubungi lewat HTTPS.

## Rekomendasi: Render Free (mulai dari sini)

- Gratis selamanya, **tanpa kartu**: 750 jam/bulan (sebulan ~730 jam, cukup
  untuk 1 service jalan terus), 512 MB RAM, 100 GB bandwidth/bulan,
  HTTPS otomatis.
- Kelemahan: service **tidur setelah 15 menit tanpa traffic**, bangunnya
  ~30–60 detik. Diakali dengan ping gratis ke `/health` tiap 10 menit
  (misal UptimeRobot free) supaya tidak pernah tidur.
- Deploy: push repo ke GitHub → Render dashboard → New Web Service →
  pilih repo → start command `python3 server.py` → Deploy. Atau pakai
  `render.yaml` di repo ini (Blueprint).
- Kalau nanti ramai: naik ke Starter $7/bulan (selalu nyala, tanpa tidur).

## Alternatif: Oracle Cloud Always Free VM (selalu nyala, tanpa tidur)

- 2 OCPU / 12 GB RAM ARM + 2 VM AMD kecil + 200 GB disk + 10 TB
  bandwidth/bulan, gratis selamanya, tidak tidur.
- Syarat: **butuh kartu debit/kredit** untuk verifikasi identitas (kartu
  tidak akan ditagih selama akun tidak di-upgrade ke Pay As You Go).
- Kendala: kapasitas Ampere sering "out of capacity" (coba lagi / ganti
  region), dan VM bisa ditarik kalau idle 7 hari berturut-turut
  (CPU + network + memory di bawah 20%). Cocok kalau sudah punya kartu
  dan mau server yang benar-benar tidak pernah tidur.

## Yang tidak direkomendasikan

- Railway: cuma $5 kredit trial (habis 30 hari), setelah itu $5/bulan.
- Fly.io: tidak ada free tier untuk akun baru (sekitar $5/bulan + kartu).
- Vercel Hobby: gratis tapi **dilarang untuk pemakaian komersial**.
- Heroku: tidak ada free tier sejak Nov 2022.
- PythonAnywhere gratis: bisa, tapi server harus diubah ke WSGI
  (server kita sekarang `http.server` biasa).

## Setelah deploy

1. Catat URL HTTPS-nya (misal `https://strukparse-id.onrender.com`).
2. Pasang ping `/health` tiap 10 menit (UptimeRobot gratis) kalau pakai Render.
3. URL itu yang dimasukkan sebagai Base URL di listing RapidAPI
   (lihat `LISTING.md`).
4. Setelah listing dibuat, ambil Proxy Secret dari RapidAPI Studio dan
   set sebagai env `RAPIDAPI_PROXY_SECRET` di Render, lalu redeploy —
   sejak itu hanya request lewat RapidAPI yang diterima.
