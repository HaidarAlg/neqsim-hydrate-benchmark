"""Check the NIST SRD 156 values entered for one tracker row against the text of the original paper.

For each entered point (T in K, P in bar) the script looks for the temperature and the pressure in the PDF
text layer, in the units papers commonly use (K, degC, degF; MPa, kPa, bar, atm, psia). It prints which
points are found, so the rest can be checked against the page image.

Usage:  python check_nist_against_pdf.py SCOPE_ID path/to/paper.pdf
"""
import re
import sys
from pathlib import Path

import pandas as pd
import pymupdf

KIT = Path(__file__).resolve().parents[1]


def numbers(text):
    return {float(x) for x in re.findall(r"(?<![\d.])-?\d+\.?\d*(?![\d.])", text.replace(",", ""))}


def candidates_T(T):
    c = T - 273.15
    return {round(T, 2), round(T, 1), round(c, 2), round(c, 1), round(c * 9 / 5 + 32, 1), round(c * 9 / 5 + 32)}


def candidates_P(P_bar):
    mpa = P_bar / 10
    return {round(mpa, 3), round(mpa, 2), round(mpa, 1), round(mpa * 1000), round(mpa * 1000, 1), round(P_bar, 2),
            round(P_bar, 1), round(P_bar / 1.01325, 1), round(mpa * 145.0377), round(mpa * 145.0377, 1),
            round(mpa * 1000 / 101.325, 1)}


def match(value, found, tol):
    return any(abs(value - f) <= tol for f in found)


def main(scope_id, pdf):
    doc = pymupdf.open(pdf)
    found = numbers("\n".join(p.get_text() for p in doc))
    pts = pd.concat([pd.read_csv(KIT / "data" / "hydrate" / f) for f in ("methane-water.csv", "methane-water-MEG.csv")])
    pts = pts[pts.scope_id == int(scope_id)]
    ok = 0
    for r in pts.itertuples():
        t_ok = any(match(v, found, 0.006) for v in candidates_T(r.temperature_K))
        p_ok = any(match(v, found, max(abs(v) * 1e-4, 0.0006)) for v in candidates_P(r.pressure_bar))
        ok += t_ok and p_ok
        print(f"  {r.temperature_K:8.2f} K {r.pressure_bar:9.2f} bar  T {'found' if t_ok else 'MISSING'}  "
              f"P {'found' if p_ok else 'MISSING'}")
    print(f"scope {scope_id}: {ok}/{len(pts)} points found in the text of {Path(pdf).name}")
    return ok == len(pts)


if __name__ == "__main__":
    sys.exit(0 if main(sys.argv[1], sys.argv[2]) else 1)
