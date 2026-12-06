"""Before/after comparison of the SRK-CPA water-MEG pair on fitted and independent data.

Usage: python evaluate_cpa_meg.py <output.csv>
Writes one row per observation and prints a summary per group.
"""
import csv
import math
import sys
from collections import defaultdict

import cpa_meg as m

import json

PAIRS = {"current": (-0.115, 0.0, 0)}


def rows_for(label, pair):
    m.set_pair(*pair)
    for w, t in m.FREEZING_ASHRAE:
        exp = 273.15 + t
        yield label, "fit: freezing point (ASHRAE)", w, exp, 1.01325, exp, m.freezing_point(w, exp), "K"
    for w, T, P in m.fujita():
        yield (label, "fit: water activity (Fujita 1989)", w, T, P, 0.0,
               100 * m.fujita_activity_error(w, T, P), "% ln a_w")
    for x, P, T, y in m.kamihama():
        w = (1 - x) * m.MW_MEG / ((1 - x) * m.MW_MEG + x * m.MW_WATER)
        Tc, yc = m.bubble_temperature(x, P, T)
        yield label, "check: boiling T at 101.3 kPa (Kamihama 2012)", w, T, P, T, Tc, "K"
    for ref, T, P, amounts, w in m.zhu_meg_points():
        yield label, f"check: methane hydrate, {ref}", w, T, P, T, m.hydrate_temperature(T, P, amounts), "K"
    for sample, T, P, amounts, w in m.semenov_points():
        yield label, f"check: methane hydrate, Semenov 2023 {sample}", w, T, P, T, m.hydrate_temperature(T, P, amounts), "K"


def main(out, fits=()):
    for path in fits:
        with open(path) as f:
            r = json.load(f)
        PAIRS[path.replace("fit_", "").replace(".json", "")] = (r["cpakij_SRK"], r["cpakijT_SRK"], r["KIJTType"],
                                                                     r.get("cpakjix_SRK"))
    m.start()
    results = []
    for label, pair in PAIRS.items():
        results.extend(rows_for(label, pair))
    with open(out, "w", newline="") as f:
        wr = csv.writer(f)
        wr.writerow(["pair", "group", "meg_mass_fraction", "T_K", "P_bar", "observed", "calculated", "unit"])
        wr.writerows(results)
    summary = defaultdict(list)
    for label, group, w, T, P, obs, calc, unit in results:
        key = group.split(",")[0] if group.startswith("check: methane hydrate") else group
        summary[(key, label)].append(calc - obs)
        if group.startswith("check: methane hydrate"):
            summary[(group, label)].append(calc - obs)
    for (group, label), d in sorted(summary.items()):
        good = [v for v in d if not math.isnan(v)]
        print(f"{group:52s} {label:16s} n={len(good):3d}/{len(d):3d} "
              f"MAE={sum(abs(v) for v in good)/len(good):.3f} bias={sum(good)/len(good):+.3f} "
              f"max={max(abs(v) for v in good):.2f}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
