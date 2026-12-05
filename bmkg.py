"""Cuaca & gempa dari data terbuka BMKG (stdlib saja, tanpa key).

Sumber (semua gratis, tanpa API key):
  - Cuaca per kelurahan/desa:
    https://api.bmkg.go.id/publik/prakiraan-cuaca?adm4=<kode adm4>
    (3 hari, tiap 3 jam; limit BMKG 60 req/menit/IP)
  - Gempa terbaru:   https://data.bmkg.go.id/DataMKG/TEWS/autogempa.json
  - Gempa M5+ terbaru: https://data.bmkg.go.id/DataMKG/TEWS/gempaterkini.json
  - Gempa dirasakan: https://data.bmkg.go.id/DataMKG/TEWS/gempadirasakan.json

Ketentuan data terbuka BMKG: wajib mencantumkan BMKG sebagai sumber —
setiap respons membawa "sumber": "BMKG".

PERINGATAN HOSTING: api.bmkg.go.id ADA di allowlist PythonAnywhere gratis
(cek 5 Des 2026), jadi /v1/cuaca jalan dari PA. Sebaliknya
data.bmkg.go.id TIDAK ada di allowlist — /v1/gempa kemungkinan besar
GAGAL dari PA sampai domain itu diizinkan; lihat HANDOFF.md untuk tes &
fallback. Dari VM ini (internet penuh) semuanya jalan.

Cache in-memory: cuaca TTL 15 menit, gempa TTL 60 detik. Bila fetch gagal
tapi cache lama masih ada, kembalikan cache lama dengan penanda
"data_cache": "stale" agar API tidak mati total.
"""

import json
import time
import urllib.error
import urllib.request

CUACA_URL = ("https://api.bmkg.go.id/publik/prakiraan-cuaca"
             "?adm4=%s")
GEMPA_URLS = {
    "terbaru": "https://data.bmkg.go.id/DataMKG/TEWS/autogempa.json",
    "terkini": "https://data.bmkg.go.id/DataMKG/TEWS/gempaterkini.json",
    "dirasakan": "https://data.bmkg.go.id/DataMKG/TEWS/gempadirasakan.json",
}
SHAKEMAP_BASE = "https://data.bmkg.go.id/DataMKG/TEWS/"

# Mirror feed gempa (fallback bila data.bmkg.go.id tidak bisa dijangkau
# dari hosting — domain itu TIDAK ada di allowlist internet gratis
# PythonAnywhere, dicek 5 Des 2026). GitHub Action
# docs/mirror-bmkg-workflow.yml mengambil 3 feed BMKG tiap 5 menit
# dan commit ke repo di data-bmkg/ bila berubah; server mengambilnya
# lewat api.github.com (ADA di allowlist PA). File Action disimpan di
# docs/ (bukan .github/workflows/) karena token gh CLI tidak punya scope
# `workflow` — salin ke .github/workflows/ lewat web UI GitHub untuk
# mengaktifkannya. Rate limit GitHub tanpa auth 60 req/jam — karena itu
# cache mirror 5 menit (maks 12 req/jam).
GEMPA_MIRROR_API = ("https://api.github.com/repos/rendik28/strukparse-id"
                    "/contents/data-bmkg/%s")
GEMPA_MIRROR_TTL = 300  # 5 menit

CUACA_TTL = 900   # 15 menit
GEMPA_TTL = 60    # 60 detik
TIMEOUT = 10      # detik per request ke BMKG

# Kota -> kode adm4 (kelurahan/gampong wakil kota). Semua 30 kode DIVERIFIKASI
# langsung ke api.bmkg.go.id pada 5 Des 2026 (lihat HANDOFF.md).
# Sumber kode: data Kepmendagri 2025 (indonesia-region.caturseptian.site).
CITY_ADM4 = {
    "jakarta": "31.71.01.1001",
    "surabaya": "35.78.01.1001",
    "bandung": "32.73.01.1001",
    "medan": "12.71.01.1001",
    "semarang": "33.74.01.1001",
    "makassar": "73.71.01.1001",
    "palembang": "16.71.01.1001",
    "tangerang": "36.71.01.1001",
    "depok": "32.76.01.1006",
    "bekasi": "32.75.01.1001",
    "yogyakarta": "34.71.01.1001",
    "malang": "35.73.01.1001",
    "denpasar": "51.71.01.1001",
    "balikpapan": "64.71.01.1001",
    "pontianak": "61.71.01.1002",
    "banjarmasin": "63.71.01.1001",
    "manado": "71.71.01.1001",
    "padang": "13.71.01.1001",
    "pekanbaru": "14.71.01.1002",
    "batam": "21.71.01.1002",
    "bandar lampung": "18.71.01.1003",
    "samarinda": "64.72.01.1001",
    "jayapura": "91.71.01.1001",
    "kupang": "53.71.01.1001",
    "banda aceh": "11.71.01.2001",
    "bogor": "32.71.01.1001",
    "solo": "33.72.01.1001",
    "jambi": "15.71.01.1001",
    "mataram": "52.71.01.1004",
    "cirebon": "32.74.01.1001",
}

_CACHE = {}  # kunci -> (waktu_simpan, payload)


def _fetch_json(url):
    """GET JSON dengan timeout. Kembalikan dict, atau raise."""
    req = urllib.request.Request(url, headers={"User-Agent": "strukparse/1.0"})
    with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _cached(key, ttl, loader):
    """Ambil dari cache bila masih segar; bila fetch gagal dan ada cache
    lama, kembalikan cache lama dengan penanda stale; bila tidak ada cache
    sama sekali, raise."""
    now = time.time()
    if key in _CACHE:
        saved_at, payload = _CACHE[key]
        if now - saved_at < ttl:
            return payload, "fresh"
    try:
        payload = loader()
    except Exception:
        if key in _CACHE:
            return _CACHE[key][1], "stale"
        raise
    _CACHE[key] = (now, payload)
    return payload, "fresh"


def _norm_cuaca_slot(slot):
    return {
        "waktu_lokal": slot.get("local_datetime"),
        "waktu_utc": slot.get("utc_datetime"),
        "suhu_c": slot.get("t"),
        "cuaca": slot.get("weather_desc"),
        "cuaca_en": slot.get("weather_desc_en"),
        "kode_cuaca": slot.get("weather"),
        "kelembapan_pct": slot.get("hu"),
        "angin_kmj": slot.get("ws"),
        "arah_angin": slot.get("wd"),
        "tutupan_awan_pct": slot.get("tcc"),
        "potensi_hujan_mm": slot.get("tp"),
    }


def get_cuaca(city=None, adm4=None):
    """Prakiraan cuaca BMKG. city = nama kota (lihat CITY_ADM4) atau
    adm4 = kode adm4 langsung. Kembalikan (status, payload_dict)."""
    code = None
    if adm4:
        code = adm4.strip()
    elif city:
        code = CITY_ADM4.get(city.strip().lower())
        if not code:
            return 400, {
                "error": "kota tidak dikenal: %s" % city,
                "kota_didukung": sorted(CITY_ADM4),
                "sumber": "BMKG",
            }
    else:
        code = CITY_ADM4["jakarta"]

    try:
        raw, cache_state = _cached(
            "cuaca:" + code, CUACA_TTL,
            lambda: _fetch_json(CUACA_URL % code))
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return 400, {
                "error": "kode adm4 tidak dikenal BMKG: %s" % code,
                "sumber": "BMKG",
            }
        return 502, {
            "error": "BMKG tidak dapat dijangkau (HTTP %d)" % e.code,
            "sumber": "BMKG",
        }
    except Exception as e:
        return 502, {
            "error": "BMKG tidak dapat dijangkau: %s" % e,
            "sumber": "BMKG",
            "catatan": "Dari hosting gratis PythonAnywhere, api.bmkg.go.id "
                       "ada di allowlist; bila error ini muncul dari PA, "
                       "periksa allowlist / jaringan PA.",
        }

    lokasi = raw.get("lokasi") or {}
    slots = []
    for day_block in (raw.get("data") or []):
        for day_slots in day_block.get("cuaca") or []:
            for slot in day_slots:
                slots.append(_norm_cuaca_slot(slot))
    payload = {
        "kota": lokasi.get("kotkab"),
        "provinsi": lokasi.get("provinsi"),
        "kecamatan": lokasi.get("kecamatan"),
        "desa_kelurahan": lokasi.get("desa"),
        "adm4": lokasi.get("adm4") or code,
        "lintang": lokasi.get("lat"),
        "bujur": lokasi.get("lon"),
        "zona_waktu": lokasi.get("timezone"),
        "prakiraan": slots,
        "jumlah_slot": len(slots),
        "sumber": "BMKG",
    }
    if cache_state == "stale":
        payload["data_cache"] = "stale"
        payload["catatan"] = ("Data dari cache karena BMKG tidak dapat "
                              "dijangkau saat ini.")
    return 200, payload


def _norm_gempa(g):
    shakemap = g.get("Shakemap")
    return {
        "tanggal": g.get("Tanggal"),
        "jam": g.get("Jam"),
        "datetime": g.get("DateTime"),
        "lintang": g.get("Lintang"),
        "bujur": g.get("Bujur"),
        "koordinat": g.get("Coordinates"),
        "magnitudo": g.get("Magnitude"),
        "kedalaman": g.get("Kedalaman"),
        "wilayah": g.get("Wilayah"),
        "potensi_tsunami": g.get("Potensi"),
        "dirasakan": g.get("Dirasakan"),
        "peta_guncangan": (SHAKEMAP_BASE + shakemap) if shakemap else None,
    }


def _fetch_gempa(kind):
    """Ambil feed gempa: langsung dari BMKG dulu; bila gagal, dari mirror
    GitHub (api.github.com). Kembalikan (payload_dict, sumber) dengan
    sumber 'live' / 'mirror'. Raise bila keduanya gagal."""
    fname = {"terbaru": "autogempa.json", "terkini": "gempaterkini.json",
             "dirasakan": "gempadirasakan.json"}[kind]
    try:
        return _fetch_json(GEMPA_URLS[kind]), "live"
    except Exception:
        pass
    # Fallback mirror: GitHub contents API -> base64 "content".
    import base64
    raw = _fetch_json(GEMPA_MIRROR_API % fname)
    content = raw.get("content", "")
    return json.loads(base64.b64decode("".join(content.split())).decode(
        "utf-8")), "mirror"


def get_gempa(kind):
    """Gempa BMKG. kind: 'terbaru' (1 gempa), 'terkini' (M5+, 15),
    'dirasakan' (15). Kembalikan (status, payload_dict)."""
    key = "gempa:" + kind
    now = time.time()
    cached = _CACHE.get(key)
    if cached:
        saved_at, payload, source = cached
        ttl = GEMPA_TTL if source == "live" else GEMPA_MIRROR_TTL
        if now - saved_at < ttl:
            return 200, payload
    try:
        raw, source = _fetch_gempa(kind)
    except Exception as e:
        if cached:
            payload = dict(cached[1])
            payload["data_cache"] = "stale"
            payload["catatan"] = ("Data dari cache karena BMKG dan mirror "
                                  "tidak dapat dijangkau saat ini.")
            return 200, payload
        return 502, {
            "error": "BMKG tidak dapat dijangkau: %s" % e,
            "sumber": "BMKG",
            "catatan": "Feed gempa tinggal di data.bmkg.go.id, yang TIDAK "
                       "ada di allowlist internet gratis PythonAnywhere "
                       "(dicek 5 Des 2026), dan mirror GitHub juga gagal — "
                       "endpoint ini kemungkinan besar gagal dari PA sampai "
                       "domain itu diizinkan atau mirror diperbaiki. "
                       "Dari server dengan internet penuh, endpoint ini jalan.",
        }
    items = (raw.get("Infogempa") or {}).get("gempa")
    if isinstance(items, dict):
        items = [items]
    elif not isinstance(items, list):
        items = []
    payload = {
        "jenis": kind,
        "jumlah": len(items),
        "gempa": [_norm_gempa(g) for g in items],
        "sumber": "BMKG",
    }
    if source == "mirror":
        payload["data_cache"] = "mirror"
        payload["catatan"] = ("Data dari mirror GitHub (diperbarui tiap "
                              "5 menit) karena data.bmkg.go.id tidak dapat "
                              "dijangkau langsung dari hosting ini.")
    _CACHE[key] = (now, payload, source)
    return 200, payload


def supported_cities():
    return sorted(CITY_ADM4)
