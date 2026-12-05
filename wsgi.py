"""StrukParse ID — aplikasi WSGI untuk PythonAnywhere (stdlib only).

PythonAnywhere menjalankan web app lewat WSGI: file
/var/www/<username>_pythonanywhere_com_wsgi.py cukup berisi:

    import sys
    sys.path.insert(0, '/home/<username>/strukparse-id')
    from wsgi import application

Logika request-nya sama persis dengan server.py (handle()) — satu perilaku
di semua hosting. Jalankan lokal untuk tes:
    python3 -c "from wsgiref.simple_server import make_server; \
from wsgi import application; make_server('127.0.0.1', 8082, application).serve_forever()"
"""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from server import handle  # noqa: E402

_REASONS = {
    200: "OK", 400: "Bad Request", 401: "Unauthorized",
    404: "Not Found", 422: "Unprocessable Entity", 429: "Too Many Requests",
    502: "Bad Gateway",
}


def application(environ, start_response):
    method = environ.get("REQUEST_METHOD", "GET")
    path = environ.get("PATH_INFO", "/") or "/"
    # QUERY_STRING tidak termasuk di PATH_INFO — teruskan ke handle()
    # supaya ?kota=... & ?tanggal=... sampai (dipakai /v1/sholat dll).
    qs = environ.get("QUERY_STRING", "")
    if qs:
        path = path + "?" + qs

    headers = {}
    for k, v in environ.items():
        if k.startswith("HTTP_"):
            headers[k[5:].replace("_", "-")] = v
    if environ.get("CONTENT_LENGTH"):
        headers["Content-Length"] = environ["CONTENT_LENGTH"]
    if environ.get("CONTENT_TYPE"):
        headers["Content-Type"] = environ["CONTENT_TYPE"]

    try:
        length = int(environ.get("CONTENT_LENGTH") or 0)
    except ValueError:
        length = 0
    body = environ["wsgi.input"].read(length) if length > 0 else b""

    code, payload, extra = handle(method, path, headers, body)
    body_bytes = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    status = "%d %s" % (code, _REASONS.get(code, ""))
    response_headers = [
        ("Content-Type", "application/json"),
        ("Content-Length", str(len(body_bytes))),
    ]
    for k, v in (extra or {}).items():
        response_headers.append((k, str(v)))
    start_response(status, response_headers)
    return [body_bytes]
