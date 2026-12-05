"""StrukParse ID — HTTP server (Python stdlib only, tanpa framework).

Jalankan: python3 server.py  (port 8080)
Endpoint:
  GET  /health    -> {"status": "ok"}
  POST /v1/parse  header X-API-Key, body {"text": "..."} -> JSON hasil parser
  401 key hilang/salah, 400 body bukan JSON / text kosong,
  429 kuota harian key habis, 422 parser gagal (server tetap jalan).
Kunci di keys.json, pemakaian harian di usage.json (dibuat otomatis).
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
        if self.path == "/health":
            self._send(200, {"status": "ok"})
        else:
            self._send(404, {"error": "not found"})

    def do_POST(self):
        if self.path != "/v1/parse":
            self._send(404, {"error": "not found"})
            return

        # Kalau RAPIDAPI_PROXY_SECRET di-set (deploy produksi), HANYA
        # request lewat proxy RapidAPI yang diterima — ini mencegah orang
        # memanggil server langsung tanpa bayar. RapidAPI yang mengatur
        # key & limit per plan; server hanya mencatat pemakaian.
        proxy_secret = os.environ.get("RAPIDAPI_PROXY_SECRET")
        if proxy_secret:
            if self.headers.get("X-RapidAPI-Proxy-Secret") != proxy_secret:
                self._send(401, {"error": "missing or invalid proxy secret"})
                return
            key = "rapidapi"
            keys = {"rapidapi": {"daily_limit": 1000000}}
        else:
            key = self.headers.get("X-API-Key")
            keys = _load_json(KEYS_FILE, {})
            if not key or key not in keys:
                self._send(401, {"error": "missing or invalid X-API-Key"})
                return

        try:
            length = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            length = 0
        try:
            raw = self.rfile.read(length) if length > 0 else b""
            body = json.loads(raw.decode("utf-8")) if raw else None
        except (ValueError, UnicodeDecodeError):
            self._send(400, {"error": "body harus JSON yang valid"})
            return
        if (not isinstance(body, dict) or not isinstance(body.get("text"), str)
                or not body["text"].strip()):
            self._send(400, {"error":
                             'body harus JSON {"text": "..."} dengan text tidak kosong'})
            return

        limit = int(keys[key].get("daily_limit", 100))
        usage = _load_json(USAGE_FILE, {})
        today = _today()
        used = int(usage.get(key, {}).get(today, 0))
        if used >= limit:
            self._send(429, {"error": "kuota harian key ini habis (%d/hari)" % limit},
                       {"X-RateLimit-Limit": limit,
                        "X-RateLimit-Remaining": 0})
            return

        try:
            result = parse_receipt(body["text"])
        except Exception as exc:  # server tetap jalan, balas 422
            self._send(422, {"error": "gagal mem-parse teks: %s" % exc})
            return

        usage.setdefault(key, {})[today] = used + 1
        _save_json(USAGE_FILE, usage)
        self._send(200, result,
                   {"X-RateLimit-Limit": limit,
                    "X-RateLimit-Remaining": limit - used - 1})


if __name__ == "__main__":
    server = ThreadingHTTPServer(("0.0.0.0", PORT), Handler)
    print("StrukParse ID jalan di http://localhost:%d" % PORT)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.shutdown()
