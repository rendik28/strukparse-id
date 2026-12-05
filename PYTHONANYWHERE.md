# Deploy ke PythonAnywhere (gratis, tanpa kartu)

Akun Beginner PythonAnywhere: daftar cuma butuh username, email, dan
password — **tidak minta kartu kredit**. Web app di
`https://<username>.pythonanywhere.com`, tidak tidur, HTTPS otomatis.

## 1. Buat akun

1. Buka https://www.pythonanywhere.com → "Create a Beginner account".
2. Username: `rendik28` (kalau sudah dipakai, coba `rendik28id`).
   Username ini yang jadi alamat web: `rendik28.pythonanywhere.com`.
3. Email: rendikpratama02@gmail.com, lalu buat password.
4. Buka email verifikasi dari PythonAnywhere dan klik link-nya.

## 2. Ambil kode dari GitHub

Buka tab **Consoles → Bash**, lalu:

```bash
git clone https://github.com/rendik28/strukparse-id
cd strukparse-id && python3 test_parse.py   # harus 20/20, 80/80
```

## 3. Buat web app

1. Tab **Web → Add a new web app**.
2. Domain: terima `rendik28.pythonanywhere.com` (klik Next).
3. Framework: **Manual configuration** (bukan Flask/Django).
4. Python version: pilih yang terbaru (3.13 kalau ada).
5. Di bagian **Code**, isi:
   - Source code: `/home/rendik28/strukparse-id`
   - Working directory: `/home/rendik28/strukparse-id`

## 4. Isi file WSGI

1. Di tab Web, klik link **WSGI configuration file**
   (misal `/var/www/rendik28_pythonanywhere_com_wsgi.py`).
2. Hapus semua isinya, ganti dengan ini (sesuaikan username kalau beda):

```python
import sys
sys.path.insert(0, '/home/rendik28/strukparse-id')
from wsgi import application
```

3. Save.

## 5. Reload & tes

1. Tab Web → klik **Reload rendik28.pythonanywhere.com**.
2. Buka https://rendik28.pythonanywhere.com/health — harus
   `{"status": "ok"}`.
3. Tes parse (ganti `<host>` dengan domain di atas):

```bash
curl -X POST https://<host>/v1/parse \
  -H "X-API-Key: demo-12345" -H "Content-Type: application/json" \
  -d '{"text": "KOPI SENJA\nKOPI SUSU GULA AREN 18000\nTOTAL 18000\n"}'
```

Harus kembali JSON dengan `total: 18000`.

## 6. Nanti: kunci RapidAPI

Setelah listing RapidAPI dibuat, ambil Proxy Secret-nya, lalu di tab Web
→ **Environment variables** → tambah `RAPIDAPI_PROXY_SECRET` → Reload.
Sejak itu hanya request lewat RapidAPI yang diterima server.

## Yang perlu diingat

- Web app gratis **kedaluwarsa setelah 1 bulan** kalau tidak
  diperpanjang — PythonAnywhere mengirim email pengingat, tinggal klik
  perpanjang. (Pasang pengingat bulanan.)
- Jatah CPU 100 detik/hari (untuk console/task); API ini ringan
  (stdlib, tanpa dependensi) dan jauh di bawah batas.
- Akun gratis baru tidak punya scheduled task — ping pemantau `/health`
  tiap 10 menit dipasang dari luar (UptimeRobot gratis).
