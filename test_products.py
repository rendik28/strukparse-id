"""Tes 4 produk baru: sholat, cuaca BMKG, gempa BMKG, horoskop.

Juga tes auth (X-API-Key & RAPIDAPI_PROXY_SECRET), /health publik, dan
regresi /v1/parse. Cuaca & gempa dites dengan fetch LIVE ke BMKG
(dari VM ini internet penuh; dari PythonAnywhere gratis, api.bmkg.go.id
ada di allowlist, data.bmkg.go.id TIDAK — lihat HANDOFF.md).

Jalankan: python3 test_products.py   (exit 0 = semua lolos)
"""

import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bmkg  # noqa: E402
import horoskop  # noqa: E402
import sholat  # noqa: E402
from datetime import date, timedelta  # noqa: E402
from server import handle  # noqa: E402

PASS = []
FAIL = []


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print("%-58s %s %s" % (name, "OK" if ok else "GAGAL", detail))


def mins(s):
    h, m = s.split(":")
    return int(h) * 60 + int(m)


# ------------------------------------------------------------------ sholat
def test_sholat():
    print("=== sholat (metode Kemenag RI) ===")
    # Jadwal RESMI Kemenag Jakarta 2026-12-05 (bimasislam.kemenag.go.id,
    # diambil via api.myquran.com/v2/sholat/jadwal/1301/2026/12/05).
    official = {"imsak": "03:57", "subuh": "04:07", "terbit": "05:26",
                "dzuhur": "11:47", "ashar": "15:12", "maghrib": "18:00",
                "isya": "19:15"}
    got = sholat.get_schedule("jakarta", date(2026, 12, 5))
    worst = 0
    details = []
    for k, v in official.items():
        diff = mins(got["jadwal"][k]) - mins(v)
        worst = max(worst, abs(diff))
        details.append("%s%+d" % (k, diff))
    check("sholat Jakarta 05-12-2026 vs resmi Kemenag (<=2 mnt)",
          worst <= 2, "selisih maks %d mnt [%s]" % (worst, " ".join(details)))
    check("sholat kota tidak dikenal -> None",
          sholat.get_schedule("atlantis") is None)
    # Urutan waktu masuk akal untuk semua 30 kota, 2 tanggal.
    sane = True
    for city in sholat.supported_cities():
        for d in (date(2026, 12, 5), date(2026, 6, 21)):
            j = sholat.get_schedule(city, d)["jadwal"]
            order = ["imsak", "subuh", "terbit", "dzuhur", "ashar",
                     "maghrib", "isya"]
            vals = [mins(j[k]) for k in order]
            if vals != sorted(vals):
                sane = False
    check("sholat 30 kota x 2 tanggal: urutan waktu masuk akal", sane)
    check("sholat 30 kota didukung", len(sholat.supported_cities()) == 30)


# ------------------------------------------------------------------- cuaca
def test_cuaca():
    print("=== cuaca (BMKG live) ===")
    status, payload = bmkg.get_cuaca(city="jakarta")
    ok = status == 200 and payload.get("sumber") == "BMKG" \
        and payload.get("jumlah_slot", 0) >= 8
    check("cuaca jakarta live dari BMKG", ok,
          "status=%s slot=%s kota=%s" % (status, payload.get("jumlah_slot"),
                                         payload.get("kota")))
    if ok:
        slot = payload["prakiraan"][0]
        check("cuaca slot berisi suhu/cuaca/kelembapan",
              slot.get("suhu_c") is not None
              and slot.get("cuaca") and slot.get("kelembapan_pct") is not None,
              str(slot)[:120])
    status, payload = bmkg.get_cuaca(adm4="35.78.01.1001")
    check("cuaca via adm4 langsung (surabaya)", status == 200
          and payload.get("kota", "").lower().find("surabaya") >= 0,
          "kota=%s" % payload.get("kota"))
    status, payload = bmkg.get_cuaca(city="atlantis")
    check("cuaca kota tidak dikenal -> 400 + daftar kota",
          status == 400 and len(payload.get("kota_didukung", [])) == 30)
    status, payload = bmkg.get_cuaca(adm4="99.99.99.9999")
    check("cuaca adm4 tidak valid -> 400", status == 400)
    # Cache: panggilan kedua untuk kota yang sama harus dari cache
    # (tidak menambah fetch baru — dicek lewat waktu: nyaris instan).
    t0 = time.time()
    bmkg.get_cuaca(city="jakarta")
    dt = time.time() - t0
    check("cuaca cache 15 menit (panggilan ke-2 cepat)", dt < 1.0,
          "%.2fs" % dt)


# ------------------------------------------------------------------- gempa
def test_gempa():
    print("=== gempa (BMKG live) ===")
    for kind in ("terbaru", "terkini", "dirasakan"):
        status, payload = bmkg.get_gempa(kind)
        ok = status == 200 and payload.get("sumber") == "BMKG" \
            and payload.get("jumlah", 0) >= 1
        check("gempa/%s live dari BMKG" % kind, ok,
              "status=%s jumlah=%s" % (status, payload.get("jumlah")))
        if ok:
            g = payload["gempa"][0]
            check("gempa/%s item berisi magnitudo/wilayah" % kind,
                  g.get("magnitudo") and g.get("wilayah"),
                  "M%s %s" % (g.get("magnitudo"), (g.get("wilayah") or "")[:60]))


def test_gempa_mirror():
    print("=== gempa mirror fallback (data.bmkg.go.id diblokir) ===")
    real_fetch = bmkg._fetch_json

    def blocked(url):
        if "data.bmkg.go.id" in url:
            raise ConnectionError("simulasi: data.bmkg.go.id diblokir")
        return real_fetch(url)

    bmkg._fetch_json = blocked
    bmkg._CACHE.pop("gempa:terbaru", None)
    try:
        status, payload = bmkg.get_gempa("terbaru")
        check("gempa mirror: direct diblokir -> 200 dari GitHub",
              status == 200 and payload.get("data_cache") == "mirror",
              "status=%s cache=%s jumlah=%s" % (
                  status, payload.get("data_cache"), payload.get("jumlah")))
    finally:
        bmkg._fetch_json = real_fetch
        bmkg._CACHE.pop("gempa:terbaru", None)


# ---------------------------------------------------------------- horoskop
def test_horoskop():
    print("=== horoskop ===")
    d1, d2 = date(2026, 12, 5), date(2026, 12, 6)
    s1, p1 = horoskop.get_horoscope(sign="aries", day=d1)
    s2, p2 = horoskop.get_horoscope(sign="aries", day=d1)
    check("horoskop deterministik (tanggal sama -> teks sama)",
          s1 == 200 and p1["horoskop"] == p2["horoskop"])
    seen = set()
    for i in range(30):
        _s, p = horoskop.get_horoscope(
            sign="aries", day=date(2026, 12, 1) + timedelta(days=i))
        seen.add(p["horoskop"]["umum"])
    check("horoskop berganti antar tanggal (30 hari -> >=4 varian umum)",
          len(seen) >= 4, "%d varian" % len(seen))
    ok = True
    for sign in horoskop.supported_signs():
        s, p = horoskop.get_horoscope(sign=sign, day=d1)
        if s != 200:
            ok = False
        cats = p.get("horoskop", {})
        if set(cats) != {"umum", "karier", "cinta", "keuangan"}:
            ok = False
    check("horoskop 12 zodiak + 4 kategori", ok)
    check("horoskop alias: cancer -> Kanker",
          horoskop.get_horoscope(sign="cancer", day=d1)[1]["zodiak"] == "Kanker")
    check("horoskop alias: pises -> Pises",
          horoskop.get_horoscope(sign="pises", day=d1)[1]["zodiak"] == "Pises")
    check("horoskop tgl lahir 1990-04-15 -> Aries",
          horoskop.get_horoscope(birthday=date(1990, 4, 15), day=d1)[1]["zodiak"] == "Aries")
    check("horoskop tgl lahir 1990-01-15 -> Kaprikornus",
          horoskop.get_horoscope(birthday=date(1990, 1, 15), day=d1)[1]["zodiak"] == "Kaprikornus")
    s, p = horoskop.get_horoscope(sign="atlantis", day=d1)
    check("horoskop zodiak tidak dikenal -> 400", s == 400)
    check("horoskop 7 varian umum per zodiak",
          all(len(horoskop.TEXTS[s]["umum"]) >= 7
              for s in horoskop.supported_signs()))


# -------------------------------------------------------------------- auth
def test_auth_and_parse_regression():
    print("=== auth + regresi /v1/parse ===")
    os.environ.pop("RAPIDAPI_PROXY_SECRET", None)
    code, _p, _e = handle("GET", "/health", {}, b"")
    check("/health publik tanpa auth", code == 200)
    code, _p, _e = handle("GET", "/v1/sholat?kota=jakarta", {}, b"")
    check("/v1/sholat tanpa key -> 401", code == 401)
    code, p, _e = handle("GET", "/v1/sholat?kota=jakarta",
                         {"X-API-Key": "demo-12345"}, b"")
    check("/v1/sholat demo key -> 200", code == 200
          and p["jadwal"]["subuh"] != "")
    code, _p, _e = handle("GET", "/v1/cuaca?kota=jakarta",
                          {"X-API-Key": "salah"}, b"")
    check("/v1/cuaca key salah -> 401", code == 401)
    code, _p, _e = handle("GET", "/v1/sholat?kota=atlantis",
                          {"X-API-Key": "demo-12345"}, b"")
    check("/v1/sholat kota tidak dikenal -> 400", code == 400)
    code, _p, _e = handle("GET", "/v1/horoskop?zodiak=leo",
                          {"X-API-Key": "demo-12345"}, b"")
    check("/v1/horoskop demo key -> 200", code == 200)
    code, _p, _e = handle("GET", "/v1/gempa",
                          {"X-API-Key": "demo-12345"}, b"")
    check("/v1/gempa demo key -> 200", code == 200)
    # Mode proxy secret
    os.environ["RAPIDAPI_PROXY_SECRET"] = "rahasia-tes"
    try:
        code, _p, _e = handle("GET", "/health", {}, b"")
        check("/health tetap publik saat proxy secret aktif", code == 200)
        code, _p, _e = handle("GET", "/v1/sholat?kota=jakarta", {}, b"")
        check("proxy mode: tanpa secret -> 401", code == 401)
        code, _p, _e = handle(
            "GET", "/v1/sholat?kota=jakarta",
            {"X-RapidAPI-Proxy-Secret": "salah"}, b"")
        check("proxy mode: secret salah -> 401", code == 401)
        code, _p, _e = handle(
            "GET", "/v1/sholat?kota=jakarta",
            {"X-RapidAPI-Proxy-Secret": "rahasia-tes"}, b"")
        check("proxy mode: secret cocok -> 200", code == 200)
        code, _p, _e = handle(
            "POST", "/v1/parse",
            {"X-RapidAPI-Proxy-Secret": "rahasia-tes",
             "Content-Type": "application/json"},
            b'{"text": "KOPI SENJA\\nTOTAL 18000\\n"}')
        check("proxy mode: /v1/parse tetap jalan", code == 200)
    finally:
        os.environ.pop("RAPIDAPI_PROXY_SECRET", None)
    # Regresi /v1/parse mode key biasa
    code, p, _e = handle(
        "POST", "/v1/parse",
        {"X-API-Key": "demo-12345", "Content-Type": "application/json"},
        b'{"text": "KOPI SENJA\\nKOPI SUSU GULA AREN 18000\\nTOTAL 18000\\n"}')
    check("regresi /v1/parse demo key -> 200 total 18000",
          code == 200 and p.get("total") == 18000, "total=%s" % p.get("total"))


# ------------------------------------------------------- HTTP server nyata
def _http_battery(port, starter, label, env=None):
    """Jalankan server di port, curl endpoint kunci, matikan."""
    proc = subprocess.Popen(
        starter, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        env=env)
    try:
        def get(path, headers=None):
            req = urllib.request.Request(
                "http://127.0.0.1:%d%s" % (port, path),
                headers=headers or {})
            try:
                with urllib.request.urlopen(req, timeout=15) as r:
                    return r.status, json.loads(r.read().decode())
            except urllib.error.HTTPError as e:
                return e.code, json.loads(e.read().decode())

        for _ in range(50):
            try:
                s, _ = get("/health")
                if s == 200:
                    break
            except Exception:
                time.sleep(0.2)
        s, p = get("/health")
        check("%s GET /health -> 200" % label, s == 200)
        s, p = get("/v1/sholat?kota=jakarta&tanggal=2026-12-05",
                   {"X-API-Key": "demo-12345"})
        check("%s GET /v1/sholat (query sampai) -> 200 subuh 04:07" % label,
              s == 200 and p.get("jadwal", {}).get("subuh") == "04:07",
              "subuh=%s" % p.get("jadwal", {}).get("subuh"))
        s, p = get("/v1/horoskop?zodiak=aries",
                   {"X-API-Key": "demo-12345"})
        check("%s GET /v1/horoskop -> 200" % label,
              s == 200 and p.get("zodiak") == "Aries")
        s, p = get("/v1/cuaca?kota=bandung", {"X-API-Key": "demo-12345"})
        check("%s GET /v1/cuaca (live BMKG) -> 200" % label,
              s == 200 and p.get("sumber") == "BMKG",
              "kota=%s slot=%s" % (p.get("kota"), p.get("jumlah_slot")))
        s, p = get("/v1/gempa/terkini", {"X-API-Key": "demo-12345"})
        check("%s GET /v1/gempa/terkini -> 200" % label,
              s == 200 and p.get("sumber") == "BMKG")
        s, p = get("/v1/sholat?kota=jakarta")
        check("%s GET /v1/sholat tanpa key -> 401" % label, s == 401)
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()


def test_http_servers():
    print("=== HTTP lokal: http.server + wsgiref ===")
    base = os.path.dirname(os.path.abspath(__file__))
    _http_battery(
        18081,
        [sys.executable, os.path.join(base, "server.py")],
        "http.server",
        env=dict(os.environ, PORT="18081"))
    # server.py membaca PORT dari env
    _http_battery(
        18082,
        [sys.executable, "-c",
         "import sys; sys.path.insert(0, %r); "
         "from wsgiref.simple_server import make_server; "
         "from wsgi import application; "
         "make_server('127.0.0.1', 18082, application).serve_forever()"
         % base],
        "wsgiref",
        env=dict(os.environ, PORT="18082"))


def main():
    test_sholat()
    test_cuaca()
    test_gempa()
    test_gempa_mirror()
    test_horoskop()
    test_auth_and_parse_regression()
    test_http_servers()
    print()
    print("LOLOS: %d   GAGAL: %d" % (len(PASS), len(FAIL)))
    if FAIL:
        print("Gagal:", ", ".join(FAIL))
    sys.exit(0 if not FAIL else 1)


if __name__ == "__main__":
    main()
