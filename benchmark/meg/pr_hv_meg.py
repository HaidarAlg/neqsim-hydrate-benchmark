"""PR-HV (SystemPrEos, mixing rule 4) water-MEG pair fitted to binary water + MEG data only.

Follows EvenSol's suggestion on equinor/neqsim#5621. Uses the same binary data and weights as the SRK-CPA fit
(cpa_meg.py / fit_cpa_meg.py) and varies the same two water -> MEG coordinates (HVGIJ_PR, HVGIJT_PR) that #5618
fitted to hydrate + ice data, keeping MEG -> water (HVGJI_PR, HVGJIT_PR) and HVALPHA_PR at the shipped values.

Usage:
  python pr_hv_meg.py fit                 # binary-only fit, writes fit_pr_hv_binary.json
  python pr_hv_meg.py evaluate out.csv    # legacy, #5618 database and binary-only pairs on all data
"""
import csv
import json
import math
import os
import sys
from collections import defaultdict
from pathlib import Path

import jpype
import numpy as np

import cpa_meg as m

HERE = Path(__file__).resolve().parent
LEGACY = (1506.3, 4.11)  # shared SRK/PR family before #5618
DATABASE = (841.24, 7.13137)  # PR family shipped in #5618
FIXED = {"HVTYPE_PR": "HV", "HVALPHA_PR": "-0.0145", "HVGJI_PR": "-863.3", "HVGJIT_PR": "-0.603"}
T0 = 273.15
SIGMA = {"freezing": 0.3, "fujita": 0.015, "boiling": 1.0}

_LINES = None
_CURRENT = None


def set_pair(gij, gijt):
    """Load INTER with the PR-specific water -> MEG Huron-Vidal pair (tau = HVGIJ/T + HVGIJT)."""
    global _LINES, _CURRENT
    gij, gijt = float(gij), float(gijt)
    if _CURRENT == (gij, gijt):
        return
    if _LINES is None:
        _LINES = m.INTER.read_text(encoding="utf-8").splitlines()
    col = {n: i for i, n in enumerate(_LINES[0].split(","))}
    out = []
    for line in _LINES:
        if line.startswith("7227,water,MEG,"):
            f = line.split(",")
            for k, v in FIXED.items():
                f[col[k]] = v
            f[col["HVGIJ_PR"]] = repr(gij)
            f[col["HVGIJT_PR"]] = repr(gijt)
            line = ",".join(f)
        out.append(line)
    path = Path(os.environ.get("TEMP", ".")) / f"INTER_prhv_{os.getpid()}.csv"
    path.write_text("\n".join(out) + "\n", encoding="utf-8")
    jpype.JClass("neqsim.util.database.NeqSimDataBase").replaceTable("INTER", str(path))
    _CURRENT = (gij, gijt)


def pr_fluid(temperature, pressure, amounts):
    f = jpype.JClass("neqsim.thermo.system.SystemPrEos")(temperature, pressure)
    for name, n in amounts.items():
        if n:
            f.addComponent(name, n)
    f.setMixingRule(4)
    return f


def hydrate_temperature(temperature, pressure, amounts):
    """Qualified liquid-water / sI result, as in devtools/assess_pr_hv_meg_hydrates.py."""
    f = pr_fluid(temperature, pressure, amounts)
    f.setMultiPhaseCheck(True)
    f.setHydrateCheck(True)
    try:
        r = m.ops(f).hydrateFormationTemperatureWithDiagnostics()
    except Exception:
        return float("nan")
    if not r.isConverged() or str(r.getWaterReference()) != "AQUEOUS_WATER":
        return float("nan")
    return r.getTemperature()


def residuals(pair, data):
    set_pair(*pair)
    groups = [
        [(m.freezing_point(w, T0 + t) - T0 - t) / SIGMA["freezing"] for w, t in m.FREEZING_ASHRAE],
        [m.fujita_activity_error(w, T, P) / SIGMA["fujita"] for w, T, P in data["fujita"]],
        [(m.bubble_temperature(x, P, T)[0] - T) / SIGMA["boiling"] for x, P, T, y in data["boiling"]],
    ]
    return np.concatenate([np.array([9.0 if math.isnan(v) else v for v in g]) / math.sqrt(len(g)) for g in groups])


def fit():
    from scipy.optimize import least_squares

    data = {"fujita": list(m.fujita()), "boiling": list(m.kamihama())}

    # Same centring as #5618: shifts of the forward interaction evaluated at 273.15 K.
    def coefficients(s):
        return LEGACY[0] + s[0] - T0 * s[1], LEGACY[1] + s[1]

    def fun(s):
        return residuals(coefficients(s), data)

    def jac(s):
        cols = []
        for step in (np.array([1.0, 0.0]), np.array([0.0, 0.03])):
            cols.append((fun(s + step) - fun(s - step)) / (2 * max(step)))
        return np.column_stack(cols)

    cost = {}
    for label, pair in (("legacy", LEGACY), ("database_5618", DATABASE)):
        r = residuals(pair, data)
        cost[label] = 0.5 * float(r @ r)
    res = least_squares(fun, [80.0, 2.0], jac=jac, bounds=([-1500.0, -8.0], [1500.0, 8.0]), ftol=1e-6, xtol=1e-5)
    gij, gijt = coefficients(res.x)
    out = {"HVGIJ_PR": gij, "HVGIJT_PR": gijt, "cost": res.cost, "cost_legacy": cost["legacy"],
           "cost_database_5618": cost["database_5618"], "nfev": res.nfev, "success": bool(res.success)}
    (HERE / "fit_pr_hv_binary.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


def evaluate(out_path):
    fitted = json.loads((HERE / "fit_pr_hv_binary.json").read_text())
    pairs = {"legacy": LEGACY, "database_5618": DATABASE, "binary_fit": (fitted["HVGIJ_PR"], fitted["HVGIJT_PR"])}
    rows = []
    for label, pair in pairs.items():
        set_pair(*pair)
        for w, t in m.FREEZING_ASHRAE:
            rows.append((label, "freezing", w, T0 + t, m.freezing_point(w, T0 + t)))
        for w, T, P in m.fujita():
            rows.append((label, "fujita_ln_aw", w, 0.0, m.fujita_activity_error(w, T, P)))
            rows.append((label, "fujita_total_p_rel", w, P, m.total_pressure(w, T)))
        for x, P, T, y in m.kamihama():
            w = (1 - x) * m.MW_MEG / ((1 - x) * m.MW_MEG + x * m.MW_WATER)
            rows.append((label, "boiling", w, T, m.bubble_temperature(x, P, T)[0]))
        for ref, T, P, amounts, w in m.zhu_meg_points():
            rows.append((label, f"hydrate {ref}", w, T, hydrate_temperature(T, P, amounts)))
        for s, T, P, amounts, w in m.semenov_points():
            rows.append((label, "hydrate Semenov2023", w, T, hydrate_temperature(T, P, amounts)))
        for src, T, P, am, ends in m.partition_cases():
            for ph, sp, o, c in m.partition(T, P, am, ends):
                rows.append((label, f"partition {src} {ph} {sp}", None, o, c))
    with open(out_path, "w", newline="") as f:
        wr = csv.writer(f)
        wr.writerow(["pair", "group", "meg_mass_fraction", "observed", "calculated"])
        wr.writerows(rows)
    summarize(rows, pairs)


def summarize(rows, pairs):
    g = defaultdict(list)
    for label, group, w, obs, calc in rows:
        if group == "fujita_ln_aw":
            g[("water activity, Fujita (% ln a_w)", label)].append(100 * calc)
        elif group == "fujita_total_p_rel":
            g[("total pressure, Fujita (% rel)", label)].append(100 * (calc - obs) / obs)
        elif group.startswith("partition"):
            g[(group.replace("partition ", "") + " (% rel)", label)].append(100 * (calc - obs) / obs)
        elif group.startswith("hydrate"):
            key = "hydrate Semenov (K)" if "Semenov" in group else "hydrate 61 points of #5608 (K)"
            g[(key, label)].append(calc - obs)
            if "Semenov" not in group:
                band = round(w * 100)
                band = {7: "6.9", 10: "10", 19: "19-20", 20: "19-20", 30: "30", 35: "35-40", 40: "35-40", 50: "50",
                        65: "65"}[band]
                g[(f"  hydrate {band} wt% (K)", label)].append(calc - obs)
        else:
            g[(group + " (K)", label)].append(calc - obs)
    for (group, label), d in sorted(g.items()):
        ok = [v for v in d if not math.isnan(v)]
        print(f"{group:42s} {label:14s} n={len(ok):3d}/{len(d):3d} MAE={sum(map(abs, ok)) / len(ok):8.3f} "
              f"bias={sum(ok) / len(ok):+8.3f} max={max(map(abs, ok)):7.2f}")


if __name__ == "__main__":
    m.start()
    m.fluid = pr_fluid  # every cpa_meg helper now builds PR-HV rule-4 fluids
    if sys.argv[1] == "fit":
        fit()
    else:
        evaluate(sys.argv[2])
