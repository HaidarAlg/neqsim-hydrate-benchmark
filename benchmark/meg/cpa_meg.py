"""SRK-CPA water-MEG diagnostics: binary freezing points, binary total pressure and methane hydrates.

Shared helpers for the diagnostic and the fit. A trial water-MEG pair is applied by rewriting row 7227
of NeqSim's INTER table (cpakij_SRK, cpakijT_SRK, cpakijx_SRK, cpakjix_SRK) and replacing the table in
the running database, so every fluid is built exactly as a user would build it.
"""

import csv
import math
import os
from pathlib import Path

import jpype

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
NEQSIM = PROJECT / "repos" / "neqsim"
INTER = NEQSIM / "src" / "main" / "resources" / "data" / "INTER.csv"
MW_WATER = 0.01801528
MW_MEG = 0.06206784

# ASHRAE Handbook 2017, Fundamentals, ch. 31, Table 4 (as used in devtools/assess_pr_hv_meg_hydrates.py).
FREEZING_ASHRAE = ((0.10, -3.2), (0.20, -7.8), (0.30, -14.1), (0.40, -22.3), (0.50, -33.8), (0.60, -48.3))


def start(classpath=None):
    if jpype.isJVMStarted():
        return
    if classpath is None:
        cp = (NEQSIM / "target" / "cp.txt").read_text().strip()
        classpath = str(NEQSIM / "target" / "classes") + os.pathsep + cp
    jpype.startJVM(classpath=classpath.split(os.pathsep), convertStrings=True)
    jpype.JClass("org.apache.logging.log4j.core.config.Configurator").setRootLevel(
        jpype.JClass("org.apache.logging.log4j.Level").OFF)


def read_csv(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


_INTER_LINES = None
_CURRENT = None


def set_pair(kij, kijT=0.0, ttype=0, kji=None, tmp_dir=None):
    """Load INTER with the water-MEG CPA pair.

    kij is the water-rich limit (cpakijx_SRK) and kji the MEG-rich limit (cpakjix_SRK, default kij);
    NeqSim mixes them by the pair mole fractions and adds kijT*T (ttype 0) or kijT/T (ttype 1).
    """
    global _INTER_LINES, _CURRENT
    kij, kijT, ttype = float(kij), float(kijT), int(ttype)
    kji = kij if kji is None else float(kji)
    if _CURRENT == (kij, kijT, ttype, kji):
        return
    if _INTER_LINES is None:
        _INTER_LINES = INTER.read_text(encoding="utf-8").splitlines()
    header = _INTER_LINES[0].split(",")
    col = {name: i for i, name in enumerate(header)}
    out = []
    for line in _INTER_LINES:
        if line.startswith("7227,water,MEG,"):
            f = line.split(",")
            f[col["cpakij_SRK"]] = repr(kij)
            f[col["cpakijT_SRK"]] = repr(kijT)
            f[col["cpakijx_SRK"]] = repr(kij)
            f[col["cpakjix_SRK"]] = repr(kji)
            f[col["KIJTType"]] = str(ttype)
            line = ",".join(f)
        out.append(line)
    tmp_dir = Path(tmp_dir or os.environ.get("TEMP", "."))
    path = tmp_dir / f"INTER_trial_{os.getpid()}.csv"
    path.write_text("\n".join(out) + "\n", encoding="utf-8")
    jpype.JClass("neqsim.util.database.NeqSimDataBase").replaceTable("INTER", str(path))
    _CURRENT = (kij, kijT, ttype, kji)


def aqueous(w):
    return {"water": (1 - w) / MW_WATER, "MEG": w / MW_MEG}


def fluid(temperature, pressure, amounts):
    f = jpype.JClass("neqsim.thermo.system.SystemSrkCPAstatoil")(temperature, pressure)
    for name, n in amounts.items():
        if n:
            f.addComponent(name, n)
    f.setMixingRule(10)
    return f


def ops(f):
    return jpype.JClass("neqsim.thermodynamicoperations.ThermodynamicOperations")(f)


def freezing_point(w, guess):
    f = fluid(guess, 1.01325, aqueous(w))
    f.setMultiPhaseCheck(True)
    f.setSolidPhaseCheck("water")
    r = ops(f).freezingPointTemperatureFlashResult()
    if not r.isConverged():
        return float("nan")
    return r.getTemperature("K")


def water_activity(w, temperature):
    """Water activity of the liquid relative to pure liquid water at T (liquid roots, 1 bar)."""
    f = fluid(temperature, 1.0, aqueous(w))
    f.init(0)
    f.init(1)
    phase = f.getPhase(1)
    f.setPhaseType(0, jpype.JClass("neqsim.thermo.phase.PhaseType").LIQUID)
    f.init(1)
    x = phase.getComponent("water").getx()
    phi = phase.getComponent("water").getFugacityCoefficient()
    p = fluid(temperature, 1.0, {"water": 1.0})
    p.init(0)
    p.setPhaseType(0, jpype.JClass("neqsim.thermo.phase.PhaseType").LIQUID)
    p.init(1)
    phi0 = p.getPhase(0).getComponent("water").getFugacityCoefficient()
    return x * phi / phi0


def total_pressure(w, temperature):
    f = fluid(temperature, 0.01, aqueous(w))
    o = ops(f)
    o.bubblePointPressureFlash()
    o.bubblePointPressureFlash()
    return f.getPressure()


def hydrate_temperature(temperature, pressure, amounts):
    f = fluid(temperature, pressure, amounts)
    f.setMultiPhaseCheck(True)
    f.setHydrateCheck(True)
    o = ops(f)
    try:
        o.hydrateFormationTemperature()
    except Exception:
        return float("nan")
    return f.getTemperature()


def fujita():
    rows = read_csv(NEQSIM / "src/test/resources/neqsim/thermo/mixingrule/hv-meg-aqueous/fujita-1989.csv")
    for r in rows:
        w = float(r["MEG_mass_percent"]) / 100
        if w > 0:
            yield w, 273.15 + float(r["t_degC"]), float(r["p_Torr"]) * 1.01325 / 760


def zhu_meg_points():
    path = PROJECT / "project_kit" / "data" / "hydrate" / "methane-water-MEG.csv"
    for r in read_csv(path):
        w = float(r["inhibitor_wt_frac"])
        yield (r["reference"], float(r["temperature_K"]), float(r["pressure_bar"]),
               {"methane": 5.0, **aqueous_kg(1 - w, w)}, w)


def aqueous_kg(water_kg, meg_kg):
    return {"water": water_kg / MW_WATER, "MEG": meg_kg / MW_MEG}


def semenov_points():
    charges = {r["sample"]: r for r in read_csv(NEQSIM / "src/test/resources/data/hydrate/semenov_2023_charges.csv")}
    for r in read_csv(NEQSIM / "docs/thermo/data/semenov_2023_srk_cpa.csv"):
        if r["component"] != "MEG" or float(r["methane_factor"]) != 1.0:
            continue
        c = charges[r["sample"]]
        water, meg = float(c["water_g"]) / 1000, float(c["inhibitor_g"]) / 1000
        observed = float(r["calculated_K"]) - float(r["residual_K"])
        yield (r["sample"], observed, 10 * float(r["pressure_MPa_abs"]),
               {"methane": float(r["methane_mol"]), **aqueous_kg(water, meg)}, meg / (water + meg))


def mean(values):
    values = [v for v in values if not math.isnan(v)]
    return sum(values) / len(values) if values else float("nan")


def bubble_temperature(x_water, pressure_bar, guess):
    """Bubble temperature (K) and vapour water mole fraction of a water-MEG liquid."""
    f = fluid(guess, pressure_bar, {"water": x_water, "MEG": 1 - x_water})
    o = ops(f)
    o.bubblePointTemperatureFlash()
    return f.getTemperature(), f.getPhase(0).getComponent("water").getx()


def kamihama():
    for r in read_csv(HERE / "kamihama_2012_water_meg_101kPa.csv"):
        yield float(r["x_water"]), float(r["P_kPa"]) / 100, float(r["T_K"]), float(r["y_water"])


def psat_reference(temperature):
    """Liquid-water vapour pressure (Pa): IAPWS 1992 above 273.16 K, Murphy and Koop (2005) eq. 10 below."""
    t_k = temperature
    if t_k < 273.16:
        return math.exp(54.842763 - 6763.22 / t_k - 4.210 * math.log(t_k) + 0.000367 * t_k
                        + math.tanh(0.0415 * (t_k - 218.8))
                        * (53.878 - 1331.22 / t_k - 9.44523 * math.log(t_k) + 0.014025 * t_k))
    tc, pc = 647.096, 22.064e6
    t = 1 - t_k / tc
    a = (-7.85951783, 1.84408259, -11.7866497, 22.6807411, -15.9618719, 1.80122502)
    return pc * math.exp(tc / t_k * (a[0] * t + a[1] * t ** 1.5 + a[2] * t ** 3 + a[3] * t ** 3.5
                                     + a[4] * t ** 4 + a[5] * t ** 7.5))


_PSAT_CACHE = {}


def psat_model(temperature):
    """Pure-water vapour pressure (Pa) of SRK-CPA, by equal liquid and vapour fugacity."""
    if temperature in _PSAT_CACHE:
        return _PSAT_CACHE[temperature]
    phase_type = jpype.JClass("neqsim.thermo.phase.PhaseType")

    def phi(p, kind):
        f = fluid(temperature, p, {"water": 1.0})
        f.init(0)
        f.setPhaseType(0, kind)
        f.init(1)
        return f.getPhase(0).getComponent(0).getFugacityCoefficient()

    p = psat_reference(temperature) / 1e5
    for _ in range(60):
        p_new = p * phi(p, phase_type.LIQUID) / phi(p, phase_type.GAS)
        if abs(p_new / p - 1) < 1e-11:
            break
        p = p_new
    _PSAT_CACHE[temperature] = p_new * 1e5
    return p_new * 1e5


def fujita_activity_error(w, temperature, pressure_bar):
    """ln of calculated/measured water activity: total-pressure error less the pure-water vapour-pressure error."""
    p = total_pressure(w, temperature)
    return math.log(p / pressure_bar) - math.log(psat_model(temperature) / psat_reference(temperature))


def partition_cases():
    """Kruger et al. (2018) and Folas et al. (2007) methane-water-MEG phase compositions."""
    q = NEQSIM / "src/test/resources/neqsim/thermo/mixingrule/hv-meg-qualification"
    for r in read_csv(q / "kruger-2018.csv"):
        amounts = {"MEG": float(r["z1"]), "water": float(r["z2"]), "methane": float(r["z3"])}
        ends = [("gas", "water", 1e-6 * float(r["y2_ppm"])), ("aqueous", "methane", float(r["x3"]))]
        if r["y1_ppm"] != "-":
            ends.append(("gas", "MEG", 1e-6 * float(r["y1_ppm"])))
        yield "Kruger 2018", float(r["T_K"]), 10 * float(r["p_MPa"]), amounts, ends
    for r in read_csv(q / "folas-2007-ternary.csv"):
        x, mm, y, v = (float(r[k]) for k in ("xMEG", "xMethane", "yMEG", "yWater"))
        amounts = {"MEG": (x + y) / 2, "water": (1 - x - mm + v) / 2, "methane": (mm + 1 - y - v) / 2}
        ends = [("gas", "MEG", y), ("gas", "water", v), ("aqueous", "methane", mm)]
        yield "Folas 2007", float(r["T_K"]), float(r["P_kPa"]) / 100, amounts, ends


def partition(temperature, pressure, amounts, ends):
    f = fluid(temperature, pressure, amounts)
    f.setMultiPhaseCheck(True)
    ops(f).TPflash()
    out = []
    for phase, species, observed in ends:
        calc = f.getPhase(phase).getComponent(species).getx() if f.hasPhaseType(phase) else float("nan")
        out.append((phase, species, observed, calc))
    return out
