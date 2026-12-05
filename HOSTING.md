# Hosting — StrukParse ID

Server sudah siap deploy: `server.py` bind `0.0.0.0`, baca `PORT` dari env,
tanpa dependensi (stdlib saja). Yang dibutuhkan: 1 service kecil yang selalu
bisa dihubungi lewat HTTPS.

## Rekomendasi: PythonAnywhere Beginner (gratis, tanpa kartu)

- Gratis selamanya, **tanpa kartu kredit**: daftar cuma butuh username,
  email, dan password. 1 web app di `username.pythonanywhere.com`,
  512 MB disk, HTTPS otomatis.
- **Tidak tidur** seperti Render Free — web app jalan terus saat ada
  request, tanpa spin-down 15 menit.
- Server sudah diubah ke WSGI (`wsgi.py`, logika sama persis dengan
  `server.py` — dites 16/16 cek HTTP lokal). Deploy manual config,
  lihat `PYTHONANYWHERE.md` untuk langkah persisnya.
- Yang perlu diingat: web app gratis **kedaluwarsa setelah 1 bulan kalau
  tidak diperpanjang** — tinggal klik perpanjang (ada pengingat email).
  Jatah CPU 100 detik/hari (untuk console/task; API sekecil ini, stdlib
  tanpa dependensi, jauh di bawah batas). Internet keluar dibatasi
  allowlist — tidak masalah, API ini tidak memanggil ke luar.
  Akun gratis baru tidak punya scheduled task (sejak Jan 2026), jadi
  ping pemantau tetap dari luar (UptimeRobot gratis).

## Cadangan kalau nanti mau pakai kartu: Render Free

- **TERBUKTI 5 Des 2026: Render sekarang MINTA KARTU PEMBAYARAN dulu
  walau paket Free** (otorisasi sementara $1 USD untuk verifikasi,
  bukan tagihan). Deploy kami terhenti di dialog "Add Card" — klaim
  lama "Render gratis tanpa kartu" sudah tidak berlaku.
- Kalau suatu saat kartu ditambahkan: 750 jam/bulan, 512 MB RAM,
  `render.yaml` di repo ini (Blueprint) masih siap pakai. Kelemahan:
  service tidur setelah 15 menit tanpa traffic, bangun ~30–60 detik
  (diakali ping `/health` tiap 10 menit).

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

## Setelah deploy

1. Catat URL HTTPS-nya (misal `https://rendik28.pythonanywhere.com`).
2. Tes `/health` sampai mengembalikan `{"status": "ok"}`, lalu tes
   `POST /v1/parse` dengan demo key.
3. Pasang ping `/health` tiap 10 menit (UptimeRobot gratis) sebagai
   pemantau uptime.
4. URL itu yang dimasukkan sebagai Base URL di listing RapidAPI
   (lihat `LISTING.md`).
5. Setelah listing dibuat, ambil Proxy Secret dari RapidAPI Studio dan
   set sebagai env `RAPIDAPI_PROXY_SECRET` di tab Web PythonAnywhere
   (bagian Environment variables), lalu Reload — sejak itu hanya
   request lewat RapidAPI yang diterima.
6. **Ingat perpanjang web app tiap bulan** (klik perpanjang saat ada
   email pengingat dari PythonAnywhere).
