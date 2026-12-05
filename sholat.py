"""Jadwal sholat harian per kota Indonesia — dihitung astronomis (stdlib saja).

Metode Kementerian Agama RI (Kemenag), dirangkum dari panduan Kemenag 1994
dan sumber-sumber yang mengutipnya:
  - Subuh (Fajr): Matahari 20 derajat di bawah ufuk timur.
  - Isya: Matahari 18 derajat di bawah ufuk barat.
  - Ashar: mazhab Syafi'i — bayangan sama dengan panjang benda (faktor 1).
  - Maghrib: saat Matahari terbenam; Dzuhur: tengah hari Matahari.
  - Terbit: Matahari terbit (sudut -0,833 derajat: refraksi + jari-jari Matahari).
  - Imsak: 10 menit sebelum Subuh (bukan waktu sholat, pengingat sahur).
  - Ihtiyat: margin pengaman beberapa menit per waktu (lihat IHTIYAT di bawah),
    lalu tiap waktu dibulatkan KE ATAS ke menit berikutnya (cara Kemenag).

Validasi: Jakarta 2026-12-05 harus cocok dengan jadwal resmi Kemenag
(bimasislam.kemenag.go.id, via myQuran API): Imsak 03:57, Subuh 04:07,
Terbit 05:26, Dzuhur 11:47, Ashar 15:12, Maghrib 18:00, Isya 19:15
(selisih toleransi <= 2 menit per waktu; lihat test_products.py).
"""

import math
from datetime import date, timedelta

# Sudut Matahari (derajat). Negatif = di bawah ufuk.
FAJR_ANGLE = -20.0
ISHA_ANGLE = -18.0
SUNRISE_ANGLE = -0.833
ASR_FACTOR = 1.0  # Syafi'i

# Ihtiyat Kemenag (menit). Literatur mengutip rentang: Fajr +1..+3,
# terbit -2, Dzuhur +2..+4, Ashar +2..+3, Maghrib +2..+3, Isya +2..+3
# (dev.to mengukur Fajr +1, Dzuhur +2, Ashar +2, Maghrib +3, Isya +2;
# qurangallery mengutip Fajr +3, Dzuhur +4, Ashar +3, Maghrib +2, Isya +3).
# Nilai di bawah ini DIKALIBRASI agar Jakarta 2026-12-05 cocok dengan tabel
# resmi Kemenag (bimasislam, via myQuran): selisih maks 1 menit.
IHTIYAT = {
    "subuh": 2, "terbit": -3, "dzuhur": 3,
    "ashar": 2, "maghrib": 3, "isya": 2,
}
IMSAK_OFFSET = 10  # menit sebelum Subuh

# Kota: (lintang, bujur, offset UTC dalam jam). Zona: WIB +7, WITA +8, WIT +9.
CITIES = {
    "jakarta": (-6.2088, 106.8456, 7),
    "surabaya": (-7.2575, 112.7521, 7),
    "bandung": (-6.9175, 107.6191, 7),
    "medan": (3.5952, 98.6722, 7),
    "semarang": (-6.9667, 110.4167, 7),
    "makassar": (-5.1477, 119.4327, 8),
    "palembang": (-2.9909, 104.7567, 7),
    "tangerang": (-6.1702, 106.6403, 7),
    "depok": (-6.4025, 106.7942, 7),
    "bekasi": (-6.2383, 106.9756, 7),
    "yogyakarta": (-7.7956, 110.3695, 7),
    "malang": (-7.9666, 112.6326, 7),
    "denpasar": (-8.6705, 115.2126, 8),
    "balikpapan": (-1.2379, 116.8529, 8),
    "pontianak": (-0.0263, 109.3425, 7),
    "banjarmasin": (-3.3186, 114.5944, 8),
    "manado": (1.4748, 124.8421, 8),
    "padang": (-0.9471, 100.4172, 7),
    "pekanbaru": (0.5071, 101.4478, 7),
    "batam": (1.0456, 104.0305, 7),
    "bandar lampung": (-5.3971, 105.2668, 7),
    "samarinda": (-0.5022, 117.1536, 8),
    "jayapura": (-2.5337, 140.7181, 9),
    "kupang": (-10.1772, 123.6070, 8),
    "banda aceh": (5.5483, 95.3238, 7),
    "bogor": (-6.5971, 106.8060, 7),
    "solo": (-7.5755, 110.8243, 7),
    "jambi": (-1.6101, 103.6131, 7),
    "mataram": (-8.5833, 116.1167, 8),
    "cirebon": (-6.7320, 108.5523, 7),
}

ZONE_NAME = {7: "WIB", 8: "WITA", 9: "WIT"}


def _julian_day(y, m, d):
    """Hari Julian untuk tanggal y-m-d jam 12:00 UTC (algoritma standar)."""
    if m <= 2:
        y -= 1
        m += 12
    a = y // 100
    b = 2 - a + a // 4
    return (int(365.25 * (y + 4716)) + int(30.6001 * (m + 1)) + d + b
            - 1524.5)


def _sun_position(jd):
    """Posisi Matahari: (deklinasi derajat, equation of time dalam jam)."""
    d = jd - 2451545.0
    g = math.radians(357.529 + 0.98560028 * d)   # anomali rata-rata
    q = math.radians(280.459 + 0.98564736 * d)   # bujur rata-rata
    lam = q + math.radians(1.915) * math.sin(g) \
        + math.radians(0.020) * math.sin(2 * g)  # bujur ekliptika
    eps = math.radians(23.439 - 0.00000036 * d)  # kemiringan ekliptika
    ra = math.atan2(math.cos(eps) * math.sin(lam), math.cos(lam))
    decl = math.asin(math.sin(eps) * math.sin(lam))
    eqt = (q - ra) / math.radians(15)  # jam; q dan ra dalam radian
    # q - ra bisa melompat +-24 jam di sekitar 0h; normalkan ke [-12, 12]
    while eqt > 12:
        eqt -= 24
    while eqt < -12:
        eqt += 24
    return math.degrees(decl), eqt


def _hour_angle(lat, decl, angle_deg):
    """Sudut jam (derajat) saat Matahari di ketinggian angle_deg."""
    lat_r = math.radians(lat)
    decl_r = math.radians(decl)
    ang_r = math.radians(angle_deg)
    cos_h = (math.sin(ang_r) - math.sin(lat_r) * math.sin(decl_r)) / (
        math.cos(lat_r) * math.cos(decl_r))
    cos_h = max(-1.0, min(1.0, cos_h))
    return math.degrees(math.acos(cos_h))


def _asr_angle(lat, decl, factor=ASR_FACTOR):
    """Ketinggian Matahari saat Ashar: bayangan = faktor + tan(|lat-decl|)."""
    alt = math.degrees(math.atan(
        1.0 / (factor + math.tan(math.radians(abs(lat - decl))))))
    return alt


def _fmt(minutes):
    """Menit sejak tengah malam -> 'HH:MM', dibulatkan KE ATAS (ceil)."""
    total = int(math.ceil(minutes - 1e-9))
    total %= 24 * 60
    return "%02d:%02d" % (total // 60, total % 60)


def prayer_times(day, lat, lon, tz_offset):
    """Hitung jadwal sholat untuk satu tanggal & lokasi.

    day: datetime.date. lat/lon derajat, tz_offset jam dari UTC.
    Kembalikan dict menit-sejak-tengah-malam (float) per waktu.
    """
    jd = _julian_day(day.year, day.month, day.day)
    decl, eqt = _sun_position(jd)
    # Tengah hari Matahari (jam lokal): 12 + tz - bujur/15 - equation of time
    noon = 12.0 + tz_offset - lon / 15.0 - eqt

    def time_for(angle, after_noon):
        h = _hour_angle(lat, decl, angle) / 15.0
        return (noon + h) * 60 if after_noon else (noon - h) * 60

    fajr = time_for(FAJR_ANGLE, False)
    sunrise = time_for(SUNRISE_ANGLE, False)
    asr = (noon + _hour_angle(lat, decl, _asr_angle(lat, decl)) / 15.0) * 60
    sunset = time_for(SUNRISE_ANGLE, True)
    isha = time_for(ISHA_ANGLE, True)
    dhuhr = noon * 60
    subuh = fajr + IHTIYAT["subuh"]
    return {
        # Imsak = 10 menit sebelum Subuh YANG SUDAH diberi ihtiyat
        # (tabel resmi: Imsak = Subuh resmi - 10 menit).
        "imsak": subuh - IMSAK_OFFSET,
        "subuh": subuh,
        "terbit": sunrise + IHTIYAT["terbit"],
        "dzuhur": dhuhr + IHTIYAT["dzuhur"],
        "ashar": asr + IHTIYAT["ashar"],
        "maghrib": sunset + IHTIYAT["maghrib"],
        "isya": isha + IHTIYAT["isya"],
    }


def get_schedule(city, day=None):
    """Jadwal sholat satu kota & tanggal. day None = hari ini (UTC+7 acuan).

    Kembalikan dict siap-JSON, atau None bila kota tidak dikenal.
    """
    key = (city or "").strip().lower()
    if key not in CITIES:
        return None
    if day is None:
        day = date.today()
    lat, lon, tz = CITIES[key]
    raw = prayer_times(day, lat, lon, tz)
    jadwal = {k: _fmt(v) for k, v in raw.items()}
    return {
        "kota": key.title(),
        "tanggal": day.isoformat(),
        "zona": ZONE_NAME[tz],
        "metode": "Kemenag RI (Subuh 20 derajat, Isya 18 derajat, "
                  "Ashar Syafi'i, ihtiyat)",
        "jadwal": jadwal,
        "sumber": "Dihitung astronomis dengan metode Kemenag RI; "
                  "bukan jadwal resmi bimasislam.kemenag.go.id",
    }


def supported_cities():
    return sorted(CITIES)
