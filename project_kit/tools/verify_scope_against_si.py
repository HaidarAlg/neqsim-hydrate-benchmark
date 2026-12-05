"""Check every row of scope_methane_and_MEG.csv against Tables S9 and S32 of the Zhu et al. (2023)
supporting information, read directly from the PDF with PyMuPDF (no pdftotext needed).

It reports rows whose numbers differ from the SI and SI rows that are missing from the tracker.

Usage:  python verify_scope_against_si.py [path/to/d3cp01465g1_suppl.pdf]
"""
import csv
import re
import sys
from pathlib import Path

import pymupdf

KIT = Path(__file__).resolve().parents[1]
NUM = re.compile(r"^-?\d+(\.\d+)?$")
PHASE = re.compile(r"^(Lw|I)-H-V$")
# Deliberate corrections to the SI, documented in the tracker notes (tracker id -> column).
KNOWN_CORRECTIONS = {("16", "phases")}  # Hachikubo et al. (2002): 268-271 K points are ice-hydrate-vapour


def si_lines(pdf):
    doc = pymupdf.open(pdf)
    text = "\n".join(page.get_text() for page in doc)
    return [ln.strip() for ln in text.split("\n")]


def parse_s9(lines):
    """S9 is laid out one cell per line: ref, phases, CaSH, MF, B&S, Tmin, Tmax, Pmin, Pmax, N, type."""
    start = next(i for i, l in enumerate(lines) if l.startswith("Table S9:"))
    end = next(i for i, l in enumerate(lines) if l.startswith("Table S10:"))
    rows, ref, i = [], None, start
    while i < end:
        l = lines[i]
        if PHASE.match(l) and i + 9 < end and all(NUM.match(lines[i + k]) for k in range(1, 9)):
            vals = [float(lines[i + k]) for k in range(1, 9)]
            typ = lines[i + 9] if lines[i + 9] in ("Tr", "Te") else ""
            rows.append(dict(table="S9", reference=ref, phases=l, cash=vals[0], mf=vals[1], bs=vals[2],
                             Tmin=vals[3], Tmax=vals[4], Pmin=vals[5], Pmax=vals[6], n=int(vals[7]),
                             type=typ, meg=None))
            i += 10
            continue
        if re.search(r"\(\d{4}[a-z]?\)|\d{4}[a-z]?\d+$|et al\.", l) and not l.startswith(("Table", "Figure")):
            ref = l
        i += 1
    return rows


def parse_s32(lines):
    """S32 cells: [ref] MEG-wt%, 'Lw-H-V <CaSH>', MF, B&S, Tmin, Tmax, Pmin, Pmax, N."""
    start = next(i for i, l in enumerate(lines) if l.startswith("Table S32:"))
    end = next(i for i, l in enumerate(lines) if l.startswith("Table S33:"))
    rows, ref = [], None
    for i in range(start, end):
        m = re.match(r"^Lw-H-V\s+(\S+)$", lines[i])
        if not m:
            continue
        prev = lines[i - 1]
        mref = re.match(r"^(.*\(\d{4}[a-z]?\))\s*\d+\s+(\S+)$", prev)   # "Ref (2011a)195 65"
        if mref:
            ref, meg = mref.group(1), float(mref.group(2))
        else:
            meg = float(prev)
            if re.search(r"\(\d{4}[a-z]?\)", lines[i - 2]):
                ref = re.sub(r"\d+$", "", lines[i - 2]).strip()
        v = [float(m.group(1))] + [float(lines[i + k]) for k in range(1, 8)]
        rows.append(dict(table="S32", reference=ref, phases="Lw-H-V", cash=v[0], mf=v[1], bs=v[2],
                         Tmin=v[3], Tmax=v[4], Pmin=v[5], Pmax=v[6], n=int(v[7]), type="", meg=meg))
    return rows


def main(pdf):
    lines = si_lines(pdf)
    si = parse_s9(lines) + parse_s32(lines)
    tracker = list(csv.DictReader(open(KIT / "scope_methane_and_MEG.csv", encoding="utf-8")))
    print(f"SI: {len(si)} rows ({sum(r['n'] for r in si)} points); tracker: {len(tracker)} rows "
          f"({sum(int(r['n_points']) for r in tracker)} points)")
    used, problems = set(), 0
    for t in tracker:
        key = lambda s: (abs(s["Tmin"] - float(t["Tmin_K"])) < 1e-6 and abs(s["Tmax"] - float(t["Tmax_K"])) < 1e-6
                         and abs(s["Pmin"] - float(t["Pmin_MPa"])) < 1e-6 and s["n"] == int(t["n_points"])
                         and s["table"] == t["source_table"])
        cands = [k for k, s in enumerate(si) if key(s) and k not in used]
        if not cands:
            print(f"  tracker id {t['id']} ({t['reference']}): no matching SI row"); problems += 1
            continue
        k = cands[0]; used.add(k); s = si[k]
        diffs = []
        for col, scol in (("Pmax_MPa", "Pmax"), ("aadt_cash_K", "cash"), ("aadt_multiflash_K", "mf"),
                          ("aadt_csmgem_K", "bs")):
            if abs(float(t[col]) - s[scol]) > 1e-6:
                diffs.append(f"{col} tracker={t[col]} SI={s[scol]}")
        if t["phases"] != s["phases"] and (t["id"], "phases") not in KNOWN_CORRECTIONS:
            diffs.append(f"phases tracker={t['phases']} SI={s['phases']}")
        if s["meg"] is not None and abs(float(t["meg_wt_pct"] or 0) - s["meg"]) > 1e-6:
            diffs.append(f"MEG tracker={t['meg_wt_pct']} SI={s['meg']}")
        if diffs:
            problems += 1
            print(f"  tracker id {t['id']} ({t['reference']}): " + "; ".join(diffs))
    for k, s in enumerate(si):
        if k not in used:
            problems += 1
            print(f"  SI row missing from tracker: {s['table']} {s['reference']} {s['phases']} "
                  f"T {s['Tmin']}-{s['Tmax']} K, P {s['Pmin']}-{s['Pmax']} MPa, N={s['n']}, "
                  f"CaSH/MF/B&S = {s['cash']}/{s['mf']}/{s['bs']} {s['type']}")
    print("OK: tracker agrees with the SI" if problems == 0 else f"{problems} discrepancies")
    return problems


if __name__ == "__main__":
    pdf = sys.argv[1] if len(sys.argv) > 1 else KIT.parent / "d3cp01465g1_suppl.pdf"
    sys.exit(1 if main(pdf) else 0)
