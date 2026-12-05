"""StrukParse ID — HTTP server (Python stdlib only, tanpa framework).

Jalankan: python3 server.py  (port 8080)
Endpoint:
  GET  /health    -> {"status": "ok"}
  POST /v1/parse  header X-API-Key, body {"text": "..."} -> JSON hasil parser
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

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from parser import parse_receipt  # noqa: E402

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


def handle(method, path, headers, body):
    """Tangani satu request, kembalikan (status, payload_dict, extra_headers).

    method: "GET"/"POST". path: "/health" atau "/v1/parse" (query diabaikan).
    headers: mapping nama-header -> nilai (besar-kecil huruf diabaikan).
    body: bytes body request (b"" kalau tidak ada).
    Dipakai handler http.server dan aplikasi WSGI (wsgi.py) — satu perilaku.
    """
    h = {str(k).lower(): v for k, v in dict(headers).items()}
    path = path.split("?", 1)[0]

    if method == "GET":
        if path == "/health":
            return 200, {"status": "ok"}, {}
        return 404, {"error": "not found"}, {}

    if method != "POST" or path != "/v1/parse":
        return 404, {"error": "not found"}, {}

    # Kalau RAPIDAPI_PROXY_SECRET di-set (deploy produksi), HANYA
    # request lewat proxy RapidAPI yang diterima — ini mencegah orang
    # memanggil server langsung tanpa bayar. RapidAPI yang mengatur
    # key & limit per plan; server hanya mencatat pemakaian.
    proxy_secret = os.environ.get("RAPIDAPI_PROXY_SECRET")
    if proxy_secret:
        if h.get("x-rapidapi-proxy-secret") != proxy_secret:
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
