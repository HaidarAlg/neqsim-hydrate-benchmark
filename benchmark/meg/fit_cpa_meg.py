"""Fit the SRK-CPA water-MEG kij(T) to binary water-MEG data only (no hydrate data).

Groups (equal weight, each residual divided by a nominal uncertainty):
  freezing  ASHRAE freezing points, sigma 0.3 K (water activity at the ice line, 225-270 K)
  fujita    Fujita and Kikuchi (1989) total pressures as water-activity errors, sigma 1.5 % (263-333 K)
  boiling   Kamihama et al. (2012) bubble temperatures at 101.3 kPa, sigma 1.0 K (376-463 K)

Forms: asym        water-rich and MEG-rich limits (cpakijx_SRK, cpakjix_SRK), no T term
       asym_linear the same plus kijT*T
       constant kij = a
       linear  kij = a + b*T  (INTER KIJTType 0)
       inverse kij = a + b/T  (INTER KIJTType 1)
The two fitted coordinates are kij at 273.15 K and its temperature derivative there.

Usage: python fit_cpa_meg.py constant|linear|inverse freezing,fujita[,boiling]
"""
import json
import math
import sys

import numpy as np
from scipy.optimize import least_squares

import cpa_meg as m

SIGMA = {"freezing": 0.3, "fujita": 0.015, "boiling": 1.0}
T0 = 273.15


def to_inter(x, form):
    if form == "asym":
        return float(x[0]), 0.0, 0, float(x[1])
    if form == "asym_linear":
        return float(x[0]) - T0 * float(x[2]), float(x[2]), 0, float(x[1]) - T0 * float(x[2])
    k0, slope = float(x[0]), float(x[1])
    if form == "constant":
        return k0, 0.0, 0
    if form == "linear":
        return k0 - T0 * slope, slope, 0
    b = -slope * T0 * T0  # d(b/T)/dT = -b/T^2
    return k0 - b / T0, b, 1


def residuals(pair, groups, data):
    m.set_pair(*pair)
    out = []
    if "freezing" in groups:
        r = [(m.freezing_point(w, T0 + t) - (T0 + t)) / SIGMA["freezing"] for w, t in m.FREEZING_ASHRAE]
        out.append(np.array([9.0 if math.isnan(v) else v for v in r]) / math.sqrt(len(r)))
    if "fujita" in groups:
        r = [m.fujita_activity_error(w, T, P) / SIGMA["fujita"] for w, T, P in data["fujita"]]
        out.append(np.array(r) / math.sqrt(len(r)))
    if "boiling" in groups:
        r = [(m.bubble_temperature(x, P, T)[0] - T) / SIGMA["boiling"] for x, P, T, y in data["boiling"]]
        out.append(np.array(r) / math.sqrt(len(r)))
    return np.concatenate(out)


def fit(form, groups):
    data = {"fujita": list(m.fujita()), "boiling": list(m.kamihama())}
    steps = np.array([2e-4, 2e-6])
    start = np.array([-0.115, 0.0])
    scale = [0.01, 1e-4]
    if form == "asym":
        steps, start, scale = np.array([2e-4, 2e-4]), np.array([-0.115, -0.115]), [0.01, 0.01]
    elif form == "asym_linear":
        steps, start, scale = np.array([2e-4, 2e-4, 2e-6]), np.array([-0.115, -0.115, 0.0]), [0.01, 0.01, 1e-4]
    def fun(x):
        return residuals(to_inter(x, form), groups, data)

    if form == "constant":
        from scipy.optimize import minimize_scalar
        f1 = lambda k: 0.5 * float(np.sum(fun(np.array([k, 0.0])) ** 2))
        r = minimize_scalar(f1, bounds=(-0.125, -0.095), method="bounded", options={"xatol": 1e-5})
        return {"form": form, "groups": groups, "cpakij_SRK": r.x, "cpakijT_SRK": 0.0, "KIJTType": 0,
                "cost_start": f1(-0.115), "cost": r.fun, "nfev": r.nfev}


    def jac(x):
        cols = []
        for i, h in enumerate(steps):
            e = np.zeros(len(steps))
            e[i] = h
            cols.append((fun(x + e) - fun(x - e)) / (2 * h))
        return np.column_stack(cols)

    cost0 = 0.5 * float(fun(start) @ fun(start))
    res = least_squares(fun, start, jac=jac, x_scale=scale, xtol=1e-6, ftol=1e-8)
    p = to_inter(res.x, form)
    a, b, ttype = p[:3]
    kji = p[3] if len(p) > 3 else a
    return {"form": form, "groups": groups, "x": list(res.x),
            "cpakij_SRK": a, "cpakijT_SRK": b, "KIJTType": ttype, "cpakjix_SRK": kji, "cost_start": cost0, "cost": res.cost,
            "nfev": res.nfev}


if __name__ == "__main__":
    m.start()
    print(json.dumps(fit(sys.argv[1], sys.argv[2].split(",")), indent=1))
