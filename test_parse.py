"""Uji parser.py ke 10 sampel di samples/.

Per field utama (merchant, date, items, total) dihitung akurasinya
per sampel; overall = field benar / (10 sampel x 4 field).
Field sekunder (subtotal, tax, service_charge, payment_method)
dilaporkan terpisah, tidak masuk overall.
"""

import glob
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from parser import parse_receipt  # noqa: E402

BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "samples")
MAIN_FIELDS = ("merchant", "date", "items", "total")
EXTRA_FIELDS = ("subtotal", "tax", "service_charge", "payment_method")


def norm_name(name):
    return " ".join(str(name).lower().split())


def items_match(got, exp):
    if len(got) != len(exp):
        return False
    for g, e in zip(got, exp):
        if norm_name(g.get("name")) != norm_name(e.get("name")):
            return False
        if g.get("qty") != e.get("qty"):
            return False
        if g.get("unit_price") != e.get("unit_price"):
            return False
        if g.get("line_total") != e.get("line_total"):
            return False
    return True


def field_ok(field, got, exp):
    if field == "merchant":
        return (got or "").strip().lower() == (exp or "").strip().lower()
    if field == "items":
        return items_match(got or [], exp or [])
    return got == exp


def main():
    txt_files = sorted(glob.glob(os.path.join(BASE, "*.txt")))
    if not txt_files:
        print("tidak ada sampel di", BASE)
        sys.exit(1)

    correct = {f: 0 for f in MAIN_FIELDS}
    extra_correct = {f: 0 for f in EXTRA_FIELDS}
    n = len(txt_files)
    failures = []

    print("=== Hasil per sampel ===")
    for path in txt_files:
        name = os.path.basename(path)
        with open(path, encoding="utf-8") as f:
            got = parse_receipt(f.read())
        with open(path.replace(".txt", ".expected.json"),
                  encoding="utf-8") as f:
            exp = json.load(f)

        row = []
        for field in MAIN_FIELDS:
            ok = field_ok(field, got.get(field), exp.get(field))
            correct[field] += 1 if ok else 0
            row.append("%s:%s" % (field, "OK" if ok else "GAGAL"))
        for field in EXTRA_FIELDS:
            ok = got.get(field) == exp.get(field)
            extra_correct[field] += 1 if ok else 0
        print("%-24s %s" % (name, "  ".join(row)))
        bad = [f for f in MAIN_FIELDS
               if not field_ok(f, got.get(f), exp.get(f))]
        if bad:
            failures.append((name, bad, got, exp))

    print()
    print("=== Akurasi per field (n=%d) ===" % n)
    for field in MAIN_FIELDS:
        print("  %-12s %d/%d = %.0f%%" % (field, correct[field], n,
                                           100 * correct[field] / n))
    print("  --- sekunder (tidak masuk overall) ---")
    for field in EXTRA_FIELDS:
        print("  %-12s %d/%d = %.0f%%" % (field, extra_correct[field], n,
                                           100 * extra_correct[field] / n))

    total_correct = sum(correct.values())
    total_fields = n * len(MAIN_FIELDS)
    overall = 100 * total_correct / total_fields
    print()
    print("OVERALL: %d/%d = %.1f%%  (target >= 80%%)" %
          (total_correct, total_fields, overall))
    print("Sampel merchant+date+total benar semua: %d/%d" %
          (sum(1 for p in txt_files
               if all(field_ok(f, parse_receipt(open(p, encoding='utf-8').read()).get(f),
                               json.load(open(p.replace('.txt', '.expected.json'), encoding='utf-8')).get(f))
                      for f in ("merchant", "date", "total"))), n))

    if failures:
        print()
        print("=== Sampel gagal ===")
        for name, bad, got, exp in failures:
            print("- %s gagal: %s" % (name, ", ".join(bad)))
            for field in bad:
                print("    %s: dapat=%s | harap=%s" %
                      (field, json.dumps(got.get(field), ensure_ascii=False),
                       json.dumps(exp.get(field), ensure_ascii=False)))
    else:
        print("Semua sampel lolos semua field utama.")

    sys.exit(0 if overall >= 80 else 1)


if __name__ == "__main__":
    main()
