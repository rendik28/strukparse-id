"""StrukParse ID — parser struk & invoice Bahasa Indonesia (stdlib only).

parse_receipt(text) -> dict:
  merchant, date (ISO YYYY-MM-DD), items [{name, qty, unit_price, line_total}],
  subtotal, tax, service_charge, total, cash_paid, change,
  payment_method, currency "IDR", confidence (0-1).

Konvensi: angka terakhir pada baris item adalah LINE TOTAL
(unit_price = line_total / qty). Harga boleh "Rp15.000", "25.000",
"5.000.000", atau "15.000,00".
"""

import re
import sys
import json

MONTHS = {
    "jan": 1, "januari": 1, "feb": 2, "februari": 2, "mar": 3, "maret": 3,
    "apr": 4, "april": 4, "mei": 5, "jun": 6, "juni": 6, "jul": 7, "juli": 7,
    "agu": 8, "agustus": 8, "sep": 9, "september": 9, "okt": 10, "oktober": 10,
    "nov": 11, "november": 11, "des": 12, "desember": 12,
}

# Kata label yang aman dicek sebagai substring (jarang jadi nama item).
# "service"/"servis"/"layanan" dan "tunai"/"cash"/"bayar" TIDAK di sini:
# mereka dicek posisional di _is_label_line, supaya nama item seperti
# "Jasa Service" atau "Tarik Tunai" tidak ikut terbuang.
LABEL_KEYWORDS = (
    "subtotal", "total", "ppn", "pajak", "tax", "kembali", "kembalian",
    "diskon", "ongkir", "terima kasih", "kasir", "tanggal", "telp",
    "npwp", "invoice", "struk", "pelanggan", "kepada",
    "pembayaran", "polisi", "alamat",
)

AMOUNT_RE = r"(?:Rp\s*)?([\d][\d\.,]*)"


def parse_amount(token):
    """'Rp15.000' / '25.000' / '5.000.000' / '15.000,00' -> int rupiah."""
    if token is None:
        return None
    t = str(token).replace("Rp", "").replace("rp", "").strip().replace(" ", "")
    if not t:
        return None
    m = re.search(r",\d{2}$", t)  # buang desimal ",00" di akhir
    if m:
        t = t[:m.start()]
    t = t.replace(".", "").replace(",", "")
    if not t.isdigit():
        return None
    return int(t)


def _last_amount(line):
    """Angka terakhir di baris (untuk baris label/total)."""
    found = re.findall(r"Rp\s*[\d][\d\.,]*|[\d][\d\.,]*", line)
    if not found:
        return None
    return parse_amount(found[-1])


def _parse_merchant(text):
    for ln in text.splitlines():
        s = ln.strip()
        if not s:
            continue
        if set(s) <= set("-=*_ "):
            continue
        low = s.lower()
        if low in ("struk", "invoice", "nota", "kwitansi"):
            continue
        if low.startswith(("struk ", "invoice ", "nota ")):
            continue
        return re.sub(r"\s+", " ", s)
    return None


def _parse_date(text):
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    ordered = [ln for ln in lines
               if "tanggal" in ln.lower() or "date" in ln.lower()]
    ordered += [ln for ln in lines if ln not in ordered]
    month_alt = "|".join(sorted(MONTHS, key=len, reverse=True))
    pat_named = re.compile(
        r"(\d{1,2})\s+(" + month_alt + r")\s+(\d{4})", re.IGNORECASE)
    pat_num = re.compile(r"(\d{1,2})[/-](\d{1,2})[/-](\d{2,4})")
    for ln in ordered:
        m = pat_named.search(ln)
        if m:
            day = int(m.group(1))
            mon = MONTHS[m.group(2).lower()]
            year = int(m.group(3))
            if 1 <= day <= 31:
                return "%04d-%02d-%02d" % (year, mon, day)
        m = pat_num.search(ln)
        if m:
            day, mon, year = int(m.group(1)), int(m.group(2)), int(m.group(3))
            if year < 100:
                year += 2000
            if 1 <= day <= 31 and 1 <= mon <= 12:
                return "%04d-%02d-%02d" % (year, mon, day)
    return None


def _is_label_line(line):
    low = line.strip().lower()
    if not low or set(low) <= set("-=*_ "):
        return True
    if re.match(r"^(no\.|nomor|kasir|telp|npwp|alamat|jl\.|jalan)", low):
        return True
    # baris metode bayar ("QRIS 88.578", "GoPay 65.490", "Debit 55.500")
    first = low.split()[0].strip(".,:") if low.split() else ""
    if first in ("qris", "gopay", "ovo", "dana", "debit", "transfer",
                 "tunai", "cash", "kartu", "bayar"):
        return True
    # baris tanggal ("5 Des 2026", "05/12/2026 14:32")
    if re.search(
            r"\d{1,2}\s+(jan|feb|mar|apr|mei|jun|jul|agu|sep|okt|nov|des)"
            r"\w*\s+\d{4}", low):
        return True
    if re.search(r"\d{1,2}[/-]\d{1,2}[/-]\d{2,4}", low):
        return True
    # "service"/"servis"/"layanan" hanya label bila memang baris biaya:
    # diawali kata itu, diawali "biaya", atau ada persen ("Service 10%").
    # Nama item seperti "Jasa Service" bukan label.
    if re.search(r"\b(service|servis|layanan)\b", low):
        if (low.startswith(("service", "servis", "layanan", "biaya"))
                or "%" in low):
            return True
    if any(k in low for k in LABEL_KEYWORDS):
        return True
    return False


_ITEM_PATTERNS = [
    # 2x Mie Goreng 25.000
    re.compile(r"^(\d{1,3})\s*[xX]\s*(.+?)\s+" + AMOUNT_RE + r"\s*$"),
    # Mie Goreng 2x 5.400
    re.compile(r"^(.+?)\s+(\d{1,3})\s*[xX]\s+" + AMOUNT_RE + r"\s*$"),
    # Nasi Rendang 2 50000
    re.compile(r"^(.+?)\s+(\d{1,3})\s+" + AMOUNT_RE + r"\s*$"),
    # Nasi Goreng Rp15.000
    re.compile(r"^(.+?)\s+" + AMOUNT_RE + r"\s*$"),
]


def _parse_items(lines):
    items = []
    for raw in lines:
        line = raw.strip()
        if _is_label_line(line):
            continue
        for idx, pat in enumerate(_ITEM_PATTERNS):
            m = pat.match(line)
            if not m:
                continue
            if idx == 0:
                qty, name, price = int(m.group(1)), m.group(2), m.group(3)
            elif idx in (1, 2):
                name, qty, price = m.group(1), int(m.group(2)), m.group(3)
            else:
                name, qty, price = m.group(1), 1, m.group(2)
            amount = parse_amount(price)
            if amount is None or amount <= 0:
                break
            name = re.sub(r"\s+", " ", name).strip(" -.,")
            if len(name) < 2 or qty <= 0 or qty > 999:
                break
            line_total = amount
            unit_price = round(amount / qty) if qty else amount
            items.append({
                "name": name, "qty": qty,
                "unit_price": unit_price, "line_total": line_total,
            })
            break
    return items


def _labeled_amount(lines, keywords):
    found = None
    for ln in lines:
        if not _is_label_line(ln):
            continue  # jangan ambil angka dari baris item
        low = ln.lower()
        if any(k in low for k in keywords):
            amt = _last_amount(ln)
            if amt is not None:
                found = amt
    return found


def _parse_total(lines):
    found = None
    for ln in lines:
        low = ln.strip().lower()
        if "subtotal" in low or "sub total" in low:
            continue
        if (low.startswith("total") or "grand total" in low
                or "total bayar" in low or "total belanja" in low):
            amt = _last_amount(ln)
            if amt is not None:
                found = amt
    return found


def _labeled_amount_start(lines, prefixes):
    for ln in lines:
        low = ln.strip().lower()
        if low.startswith(prefixes):
            amt = _last_amount(ln)
            if amt is not None:
                return amt
    return None


def _parse_payment(text):
    low = text.lower()
    for key, label in (
        ("qris", "QRIS"), ("gopay", "GoPay"), ("ovo", "OVO"),
        ("dana", "DANA"), ("debit", "Debit"),
        ("kartu kredit", "Kartu Kredit"), ("credit card", "Kartu Kredit"),
        ("transfer", "Transfer"), ("tunai", "Tunai"), ("cash", "Tunai"),
    ):
        if key in low:
            return label
    return None


def parse_receipt(text):
    """Parse teks struk/invoice Indonesia -> dict terstruktur."""
    if not text or not text.strip():
        return {
            "merchant": None, "date": None, "items": [],
            "subtotal": None, "tax": None, "service_charge": None,
            "total": None, "cash_paid": None, "change": None,
            "payment_method": None, "currency": "IDR", "confidence": 0.0,
        }
    lines = text.splitlines()
    merchant = _parse_merchant(text)
    date = _parse_date(text)
    items = _parse_items(lines)
    subtotal = _labeled_amount(lines, ("subtotal", "sub total"))
    tax = _labeled_amount(lines, ("ppn", "pajak", "tax"))
    service = _labeled_amount(lines, ("service", "servis", "layanan"))
    total = _parse_total(lines)
    cash_paid = _labeled_amount_start(lines, ("tunai", "cash", "bayar"))
    change = _labeled_amount_start(lines, ("kembali", "kembalian", "change"))
    payment = _parse_payment(text)

    score = 0.0
    if merchant:
        score += 0.2
    if date:
        score += 0.2
    if items:
        score += 0.3
    if total is not None:
        score += 0.3

    return {
        "merchant": merchant, "date": date, "items": items,
        "subtotal": subtotal, "tax": tax, "service_charge": service,
        "total": total, "cash_paid": cash_paid, "change": change,
        "payment_method": payment, "currency": "IDR",
        "confidence": round(score, 2),
    }


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("usage: python3 parser.py <file.txt>")
        sys.exit(1)
    with open(sys.argv[1], encoding="utf-8") as f:
        print(json.dumps(parse_receipt(f.read()),
                         ensure_ascii=False, indent=2))
