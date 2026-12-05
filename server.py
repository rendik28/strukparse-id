"""StrukParse ID — HTTP server (Python stdlib only, tanpa framework).

Jalankan: python3 server.py  (port 8080)
Endpoint:
  GET  /health    -> {"status": "ok"} (publik, tanpa auth)
  POST /v1/parse  header X-API-Key, body {"text": "..."} -> JSON hasil parser
  GET  /v1/sholat?kota=Jakarta&tanggal=YYYY-MM-DD -> jadwal sholat (Kemenag)
  GET  /v1/cuaca?kota=Jakarta / ?adm4=31.71.03.1001 -> prakiraan cuaca BMKG
  GET  /v1/gempa[/terkini|/dirasakan] -> gempa BMKG
  GET  /v1/horoskop?zodiak=aries / ?tanggal=YYYY-MM-DD (tgl lahir)
       [&hari=YYYY-MM-DD] -> horoskop harian
  Endpoint /v1/* butuh auth yang sama seperti /v1/parse: bila env
  RAPIDAPI_PROXY_SECRET / RAPIDAPI_PROXY_SECRETS di-set, hanya request
  dengan header X-RapidAPI-Proxy-Secret yang cocok (RapidAPI memberi
  secret BERBEDA untuk tiap listing — daftar dipisah koma); bila tidak
  di-set, pakai X-API-Key.
  401 key hilang/salah, 400 body bukan JSON / text kosong,
  429 kuota harian key habis, 422 parser gagal (server tetap jalan).
Kunci di keys.json, pemakaian harian di usage.json (dibuat otomatis).

Logika inti ada di handle() supaya bisa dipakai dua jalan:
  - http.server (server.py, dipakai lokal & Render)
  - WSGI (wsgi.py, dipakai PythonAnywhere)
"""

import json
import os
import sys
from datetime import date
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from parser import parse_receipt  # noqa: E402
import bmkg  # noqa: E402
import horoskop  # noqa: E402
import sholat  # noqa: E402

BASE = os.path.dirname(os.path.abspath(__file__))
KEYS_FILE = os.path.join(BASE, "keys.json")
USAGE_FILE = os.path.join(BASE, "usage.json")
PORT = int(os.environ.get("PORT", 8080))  # Render/dll. menyuntik PORT lewat env


def _load_json(path, default):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def _save_json(path, data):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)


def _today():
    return date.today().isoformat()


def _proxy_secrets():
    """Kumpulan proxy secret RapidAPI yang diterima (satu per listing —
    RapidAPI menerbitkan secret berbeda untuk tiap listing, UUID 36
    karakter). Diambil dari env RAPIDAPI_PROXY_SECRET (satu, lama) dan/
    atau RAPIDAPI_PROXY_SECRETS (daftar dipisah koma). Kosong bila tak
    di-set — artinya mode X-API-Key (lokal/demo)."""
    secrets = set()
    single = os.environ.get("RAPIDAPI_PROXY_SECRET")
    if single:
        secrets.add(single.strip())
    multi = os.environ.get("RAPIDAPI_PROXY_SECRETS")
    if multi:
        secrets.update(s.strip() for s in multi.split(",") if s.strip())
    return secrets


def _auth(h):
    """Cek auth untuk endpoint /v1/*. Kembalikan (True, key) bila lolos,
    atau (False, status, payload) bila ditolak. Aturan sama seperti
    /v1/parse: proxy secret bila di-set, kalau tidak X-API-Key."""
    secrets = _proxy_secrets()
    if secrets:
        if h.get("x-rapidapi-proxy-secret") not in secrets:
            return False, 401, {"error": "missing or invalid proxy secret"}
        return True, "rapidapi"
    key = h.get("x-api-key")
    keys = _load_json(KEYS_FILE, {})
    if not key or key not in keys:
        return False, 401, {"error": "missing or invalid X-API-Key"}
    return True, key


def _parse_date(s):
    """'YYYY-MM-DD' -> datetime.date, atau None bila tidak valid."""
    try:
        y, m, d = (int(x) for x in s.split("-"))
        return date(y, m, d)
    except (ValueError, AttributeError):
        return None


def _dispatch_get(path, query):
    """Tangani GET /v1/* (auth sudah dicek pemanggil)."""
    if path == "/v1/sholat":
        day = None
        if query.get("tanggal"):
            day = _parse_date(query["tanggal"])
            if day is None:
                return 400, {"error": "tanggal tidak valid, pakai YYYY-MM-DD"}, {}
        result = sholat.get_schedule(query.get("kota") or "jakarta", day)
        if result is None:
            return 400, {
                "error": "kota tidak dikenal: %s" % query.get("kota"),
                "kota_didukung": sholat.supported_cities()}, {}
        return 200, result, {}

    if path == "/v1/cuaca":
        status, payload = bmkg.get_cuaca(city=query.get("kota"),
                                         adm4=query.get("adm4"))
        return status, payload, {}

    if path == "/v1/gempa":
        status, payload = bmkg.get_gempa("terbaru")
        return status, payload, {}
    if path == "/v1/gempa/terkini":
        status, payload = bmkg.get_gempa("terkini")
        return status, payload, {}
    if path == "/v1/gempa/dirasakan":
        status, payload = bmkg.get_gempa("dirasakan")
        return status, payload, {}

    if path == "/v1/horoskop":
        birthday = None
        if query.get("tanggal"):
            birthday = _parse_date(query["tanggal"])
            if birthday is None:
                return 400, {"error": "tanggal tidak valid, pakai YYYY-MM-DD"}, {}
        day = None
        if query.get("hari"):
            day = _parse_date(query["hari"])
            if day is None:
                return 400, {"error": "hari tidak valid, pakai YYYY-MM-DD"}, {}
        status, payload = horoskop.get_horoscope(
            sign=query.get("zodiak"), birthday=birthday, day=day)
        return status, payload, {}

    return 404, {"error": "not found"}, {}


def handle(method, path, headers, body):
    """Tangani satu request, kembalikan (status, payload_dict, extra_headers).

    method: "GET"/"POST". path: "/health", "/v1/parse", "/v1/sholat",
    "/v1/cuaca", "/v1/gempa[/terkini|/dirasakan]", "/v1/horoskop"
    (query string boleh ikut, mis. "/v1/sholat?kota=Jakarta").
    headers: mapping nama-header -> nilai (besar-kecil huruf diabaikan).
    body: bytes body request (b"" kalau tidak ada).
    Dipakai handler http.server dan aplikasi WSGI (wsgi.py) — satu perilaku.
    """
    h = {str(k).lower(): v for k, v in dict(headers).items()}
    parsed = urlparse(path)
    path_only = parsed.path
    query = {k: v[0] for k, v in parse_qs(parsed.query).items()}

    if method == "GET":
        if path_only == "/health":
            return 200, {"status": "ok"}, {}
        if path_only.startswith("/v1/"):
            authed = _auth(h)
            if not authed[0]:
                return authed[1], authed[2], {}
            return _dispatch_get(path_only, query)
        return 404, {"error": "not found"}, {}

    if method != "POST" or path_only != "/v1/parse":
        return 404, {"error": "not found"}, {}

    # Kalau proxy secret RapidAPI di-set (deploy produksi), HANYA
    # request lewat proxy RapidAPI yang diterima — ini mencegah orang
    # memanggil server langsung tanpa bayar. RapidAPI yang mengatur
    # key & limit per plan; server hanya mencatat pemakaian.
    secrets = _proxy_secrets()
    if secrets:
        if h.get("x-rapidapi-proxy-secret") not in secrets:
            return 401, {"error": "missing or invalid proxy secret"}, {}
        key = "rapidapi"
        keys = {"rapidapi": {"daily_limit": 1000000}}
    else:
        key = h.get("x-api-key")
        keys = _load_json(KEYS_FILE, {})
        if not key or key not in keys:
            return 401, {"error": "missing or invalid X-API-Key"}, {}

    try:
        parsed = json.loads(body.decode("utf-8")) if body else None
    except (ValueError, UnicodeDecodeError):
        return 400, {"error": "body harus JSON yang valid"}, {}
    if (not isinstance(parsed, dict) or not isinstance(parsed.get("text"), str)
            or not parsed["text"].strip()):
        return 400, {"error":
                     'body harus JSON {"text": "..."} dengan text tidak kosong'}, {}

    limit = int(keys[key].get("daily_limit", 100))
    usage = _load_json(USAGE_FILE, {})
    today = _today()
    used = int(usage.get(key, {}).get(today, 0))
    if used >= limit:
        return 429, {"error": "kuota harian key ini habis (%d/hari)" % limit}, {
            "X-RateLimit-Limit": limit, "X-RateLimit-Remaining": 0}

    try:
        result = parse_receipt(parsed["text"])
    except Exception as exc:  # server tetap jalan, balas 422
        return 422, {"error": "gagal mem-parse teks: %s" % exc}, {}

    usage.setdefault(key, {})[today] = used + 1
    _save_json(USAGE_FILE, usage)
    return 200, result, {"X-RateLimit-Limit": limit,
                         "X-RateLimit-Remaining": limit - used - 1}


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):  # log ringkas ke stderr
        sys.stderr.write("%s - %s\n" % (self.address_string(), fmt % args))

    def _send(self, code, payload, extra=None):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        if extra:
            for k, v in extra.items():
                self.send_header(k, str(v))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        code, payload, extra = handle("GET", self.path, self.headers, b"")
        self._send(code, payload, extra)

    def do_POST(self):
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            length = 0
        raw = self.rfile.read(length) if length > 0 else b""
        code, payload, extra = handle("POST", self.path, self.headers, raw)
        self._send(code, payload, extra)


if __name__ == "__main__":
    server = ThreadingHTTPServer(("0.0.0.0", PORT), Handler)
    print("StrukParse ID jalan di http://localhost:%d" % PORT)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.shutdown()
