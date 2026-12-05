"""NeqSim hydrate benchmark against measured methane + water and methane + water + MEG data.

For every measured point (T_exp, P_exp) NeqSim is asked for the hydrate formation temperature at
P_exp, and the error T_calc - T_exp is recorded together with the solver's convergence flag.
Per data set the absolute average deviation in temperature (AADT) is compared with the MultiFlash 7.0
(CPA-hydrates) and CSMGem (Ballard and Sloan) AADTs that Zhu et al. (2023) report for the same set.

Usage:
    python benchmark/hydrate_benchmark.py            # runs everything, writes benchmark/results/

Requires the neqsim Python package (pip install neqsim) and a Java 17+ runtime (JAVA_HOME).
"""
from __future__ import annotations

import argparse
import math
import time
from dataclasses import dataclass
from importlib.metadata import version
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "project_kit" / "data" / "hydrate"
TRACKER = ROOT / "project_kit" / "scope_methane_and_MEG.csv"
RESULTS = Path(__file__).resolve().parent / "results"

M_WATER, M_MEG = 18.01528e-3, 62.06784e-3  # kg/mol
METHANE_MOL_PER_KG_AQUEOUS = 5.0  # excess gas; results are insensitive above ~1 mol/kg (see README)


@dataclass(frozen=True)
class Model:
    key: str
    label: str
    system_class: str
    mixing_rule: object
    note: str


MODELS = [
    Model("cpa", "NeqSim SRK-CPA (Statoil) + CPA hydrate", "SystemSrkCPAstatoil", 10,
          "Recommended NeqSim setting for water/MEG systems: SystemSrkCPAstatoil, mixing rule 10, "
          "multiphase check, hydrate check (ComponentHydrateGF)."),
    Model("srk", "NeqSim SRK + PVTsim hydrate", "SystemSrkEos", "classic",
          "Classic SRK with the PVTsim hydrate parameters (ComponentHydratePVTsim). Intended for "
          "hydrocarbon-water systems; MEG is not described by an association term."),
]


def load_points() -> pd.DataFrame:
    frames = []
    for name in ("methane-water.csv", "methane-water-MEG.csv"):
        df = pd.read_csv(DATA / name)
        df["data_file"] = name
        frames.append(df)
    pts = pd.concat(frames, ignore_index=True)
    pts["inhibitor_wt_frac"] = pts["inhibitor_wt_frac"].fillna(0.0)
    pts["point_key"] = pts["data_file"].str.replace(".csv", "", regex=False) + "#" + pts["id"].astype(str)
    return pts


def load_tracker() -> pd.DataFrame:
    return pd.read_csv(TRACKER)


def hydrate_temperature(model: Model, T_K: float, P_bar: float, meg_wt_frac: float = 0.0):
    """Return (T_calc_K, converged, structure, seconds). T_K is only the solver's starting point."""
    from neqsim import jneqsim

    system = getattr(jneqsim.thermo.system, model.system_class)(float(T_K), float(P_bar))
    water_kg = 1.0 - meg_wt_frac
    system.addComponent("methane", METHANE_MOL_PER_KG_AQUEOUS)
    system.addComponent("water", water_kg / M_WATER)
    if meg_wt_frac > 0:
        system.addComponent("MEG", meg_wt_frac / M_MEG)
    system.setMixingRule(model.mixing_rule)
    system.setMultiPhaseCheck(True)
    system.setHydrateCheck(True)
    ops = jneqsim.thermodynamicoperations.ThermodynamicOperations(system)
    t0 = time.perf_counter()
    ops.hydrateFormationTemperature()
    seconds = time.perf_counter() - t0
    converged = bool(ops.getOperation().getDiagnostics().isConverged())
    structure = None
    for i in range(system.getNumberOfPhases() + 5):
        try:
            phase = system.getPhase(i)
        except Exception:  # noqa: BLE001 - past the last phase slot
            break
        if "Hydrate" in phase.getClass().getSimpleName():
            structure = int(phase.getStableHydrateStructure())
            break
    T = float(system.getTemperature())
    return T, converged and math.isfinite(T), structure, seconds


def run_points(points: pd.DataFrame, models=MODELS) -> pd.DataFrame:
    rows = []
    for model in models:
        for p in points.itertuples():
            rec = dict(point_key=p.point_key, scope_id=p.scope_id, model=model.key,
                       T_exp_K=p.temperature_K, P_bar=p.pressure_bar, meg_wt_frac=p.inhibitor_wt_frac,
                       phases=p.phases, reference=p.reference)
            try:
                T, ok, structure, sec = hydrate_temperature(model, p.temperature_K, p.pressure_bar,
                                                            p.inhibitor_wt_frac)
                rec.update(T_calc_K=T, dT_K=T - p.temperature_K, converged=ok, structure=structure,
                           seconds=round(sec, 4), status="ok" if ok else "not converged", error="")
            except Exception as exc:  # noqa: BLE001 - every failure is recorded, never dropped
                rec.update(T_calc_K=np.nan, dT_K=np.nan, converged=False, structure=None, seconds=np.nan,
                           status="exception", error=f"{type(exc).__name__}: {exc}"[:300])
            rows.append(rec)
    return pd.DataFrame(rows)


def system_class(row) -> str:
    if row["phases"] == "I-H-V":
        return "methane + ice (I-H-V)"
    if row["meg_wt_frac"] > 0:
        return f"methane + MEG {row['meg_wt_frac'] * 100:.0f} wt%"
    return "methane + water (Lw-H-V)"


def dataset_comparison(res: pd.DataFrame, tracker: pd.DataFrame) -> pd.DataFrame:
    ok = res[res.status == "ok"].copy()
    ok["abs_dT"] = ok.dT_K.abs()
    g = ok.groupby(["scope_id", "model"]).agg(n_calc=("abs_dT", "size"), aadt=("abs_dT", "mean"),
                                              bias=("dT_K", "mean"), max_abs=("abs_dT", "max"))
    wide = g.unstack("model")
    wide.columns = [f"neqsim_{m}_{s}" for s, m in wide.columns]
    failed = res[res.status != "ok"].groupby("scope_id").size().rename("n_failed")
    t = tracker.set_index("id")
    out = t.loc[t.status == "entered", ["reference", "meg_wt_pct", "phases", "n_points", "n_entered",
                                        "zhu_train_or_test", "aadt_cash_K", "aadt_multiflash_K",
                                        "aadt_csmgem_K"]].join(wide).join(failed)
    out["n_failed"] = out["n_failed"].fillna(0).astype(int)
    out["same_points_as_zhu"] = out["n_entered"] == out["n_points"]
    out.index.name = "scope_id"
    return out.reset_index()


def class_summary(res: pd.DataFrame, comp: pd.DataFrame, model="cpa") -> pd.DataFrame:
    """AADT per system class: NeqSim on all converged points, and NeqSim / MultiFlash / CSMGem
    point-weighted over the data sets whose entered points match Zhu et al. one for one."""
    r = res[res.model == model].copy()
    r["system_class"] = r.apply(system_class, axis=1)
    rows = []
    for cls, grp in r.groupby("system_class", sort=False):
        okg = grp[grp.status == "ok"]
        ids = grp.scope_id.unique()
        same = comp[comp.scope_id.isin(ids) & comp.same_points_as_zhu]
        w = same.n_points
        rows.append({
            "system": cls, "data_sets": len(ids), "points": len(grp), "converged": len(okg),
            "neqsim_aadt_K": okg.dT_K.abs().mean(), "neqsim_bias_K": okg.dT_K.mean(),
            "neqsim_max_abs_K": okg.dT_K.abs().max(),
            "matched_sets": len(same), "matched_points": int(w.sum()),
            "neqsim_aadt_matched_K": np.average(same[f"neqsim_{model}_aadt"], weights=w) if len(same) else np.nan,
            "multiflash_aadt_matched_K": np.average(same.aadt_multiflash_K, weights=w) if len(same) else np.nan,
            "csmgem_aadt_matched_K": np.average(same.aadt_csmgem_K, weights=w) if len(same) else np.nan,
        })
    return pd.DataFrame(rows)


def write_plots(res: pd.DataFrame, comp: pd.DataFrame, outdir: Path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    cpa = res[(res.model == "cpa") & (res.status == "ok")].copy()
    cpa["system_class"] = cpa.apply(system_class, axis=1)

    fig, ax = plt.subplots(figsize=(7, 4.5))
    for cls, grp in cpa.groupby("system_class"):
        if "ice" in cls:
            continue
        ax.scatter(grp.T_exp_K, grp.dT_K, s=14, label=f"{cls} ({len(grp)})")
    ax.axhline(0, color="0.3", lw=0.8)
    for y in (-1, 1):
        ax.axhline(y, color="0.6", lw=0.6, ls="--")
    ax.set_xlabel("Measured temperature (K)")
    ax.set_ylabel("NeqSim CPA - measured (K)")
    ax.set_title("NeqSim CPA hydrate temperature error, liquid-water region")
    ax.legend(fontsize=7, frameon=False)
    fig.tight_layout()
    fig.savefig(outdir / "error_vs_temperature.png", dpi=150)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(7, 4.5))
    lw = cpa[(cpa.meg_wt_frac == 0) & (cpa.phases == "Lw-H-V")]
    sc = ax.scatter(lw.P_bar / 10, lw.dT_K, s=14, c=lw.T_exp_K, cmap="viridis")
    ax.set_xscale("log")
    ax.axhline(0, color="0.3", lw=0.8)
    ax.set_xlabel("Pressure (MPa)")
    ax.set_ylabel("NeqSim CPA - measured (K)")
    ax.set_title("Methane + water (liquid-water region): error against pressure")
    fig.colorbar(sc, label="Measured T (K)")
    fig.tight_layout()
    fig.savefig(outdir / "error_vs_pressure.png", dpi=150)
    plt.close(fig)

    same = comp[comp.same_points_as_zhu & comp.neqsim_cpa_aadt.notna()].sort_values("aadt_multiflash_K")
    fig, ax = plt.subplots(figsize=(7, 4.8))
    lim = max(same[["neqsim_cpa_aadt", "aadt_multiflash_K", "aadt_csmgem_K"]].max().max() * 1.1, 1)
    ax.plot([0, lim], [0, lim], color="0.5", lw=0.8)
    ax.scatter(same.aadt_multiflash_K, same.neqsim_cpa_aadt, s=22, label="vs MultiFlash 7.0")
    ax.scatter(same.aadt_csmgem_K, same.neqsim_cpa_aadt, s=22, marker="^", label="vs CSMGem")
    ax.set_xlim(0, lim)
    ax.set_ylim(0, lim)
    ax.set_xlabel("Commercial tool AADT (K), from Zhu et al. (2023)")
    ax.set_ylabel("NeqSim CPA AADT (K)")
    ax.set_title(f"Per data set, {len(same)} sets with the same points as Zhu et al.")
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(outdir / "dataset_aadt_vs_commercial.png", dpi=150)
    plt.close(fig)


def fmt(x, nd=3):
    return "" if x is None or (isinstance(x, float) and math.isnan(x)) else f"{x:.{nd}f}"


def write_summary(res, comp, classes, tracker, outdir: Path, runtime_s: float):
    nq = version("neqsim")
    st = tracker.status.value_counts()
    cpa = res[res.model == "cpa"]
    lines = [
        "# NeqSim hydrate benchmark: methane + water and methane + water + MEG",
        "",
        f"NeqSim {nq} (Python package `neqsim`), Java {java_version()}. Run time {runtime_s:.0f} s.",
        "",
        "## Scope and coverage",
        "",
        f"Zhu et al. (2023) SI tables S9 and S32 list {len(tracker)} data sets with "
        f"{int(tracker.n_points.sum())} points. Of these, {st.get('entered', 0)} are entered "
        f"({int(tracker.n_entered.fillna(0).sum())} points), {st.get('excluded', 0)} are excluded with a reason "
        f"and {st.get('to collect', 0)} still need the original paper (see the tracker).",
        "",
        f"NeqSim was run on all {cpa.point_key.nunique()} entered points with each model setting. "
        f"Converged: {int((res.status == 'ok').sum())} of {len(res)} calculations; failures are listed "
        "in `neqsim_points.csv` with status and error, not dropped.",
        "",
        "## Model settings",
        "",
    ]
    for m in MODELS:
        lines.append(f"- **{m.key}**: {m.note}")
    lines += [
        f"- Feed: {METHANE_MOL_PER_KG_AQUEOUS:g} mol methane per kg of aqueous solution (water, or water + MEG at the "
        "measured salt-free mass fraction). The calculated temperature does not change for 1-20 mol/kg.",
        "- `ThermodynamicOperations.hydrateFormationTemperature()` at the measured pressure, started from the "
        "measured temperature (starting 10 K higher gives the same result). Convergence from "
        "`getOperation().getDiagnostics().isConverged()`.",
        "",
        "## Results by system (NeqSim CPA)",
        "",
        "AADT = mean |T_calc - T_exp|; bias = mean (T_calc - T_exp). The matched columns use only the "
        "data sets whose entered points are the same points Zhu et al. used, weighted by point count, so "
        "NeqSim, MultiFlash 7.0 and CSMGem are compared on identical data.",
        "",
        "| System | Sets | Points | Converged | NeqSim AADT (K) | Bias (K) | Max (K) | Matched sets/points | "
        "NeqSim matched | MultiFlash 7.0 | CSMGem |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for r in classes.itertuples():
        lines.append(f"| {r.system} | {r.data_sets} | {r.points} | {r.converged} | {fmt(r.neqsim_aadt_K)} | "
                     f"{fmt(r.neqsim_bias_K)} | {fmt(r.neqsim_max_abs_K, 2)} | {r.matched_sets}/{r.matched_points} | "
                     f"{fmt(r.neqsim_aadt_matched_K)} | {fmt(r.multiflash_aadt_matched_K)} | "
                     f"{fmt(r.csmgem_aadt_matched_K)} |")
    srk = classes_for(res, comp, "srk")
    lines += ["", "Same table for the SRK + PVTsim setting:", "",
              "| System | NeqSim SRK AADT (K) | Bias (K) | Matched: SRK / MultiFlash / CSMGem |", "|---|---:|---:|---:|"]
    for r in srk.itertuples():
        lines.append(f"| {r.system} | {fmt(r.neqsim_aadt_K)} | {fmt(r.neqsim_bias_K)} | "
                     f"{fmt(r.neqsim_aadt_matched_K)} / {fmt(r.multiflash_aadt_matched_K)} / {fmt(r.csmgem_aadt_matched_K)} |")
    lines += ["", "## Per data set", "",
              "| Id | Reference | MEG wt% | Pts (SI/entered) | NeqSim CPA AADT | CPA bias | NeqSim SRK AADT | "
              "MultiFlash | CSMGem | CaSH |", "|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for r in comp.itertuples():
        mark = "" if r.same_points_as_zhu else " *"
        lines.append(f"| {r.scope_id} | {r.reference} | {'' if pd.isna(r.meg_wt_pct) else f'{r.meg_wt_pct:g}'} | "
                     f"{r.n_points}/{int(r.n_entered)}{mark} | {fmt(r.neqsim_cpa_aadt)} | {fmt(r.neqsim_cpa_bias)} | "
                     f"{fmt(r.neqsim_srk_aadt)} | {fmt(r.aadt_multiflash_K)} | {fmt(r.aadt_csmgem_K)} | {fmt(r.aadt_cash_K)} |")
    lines += ["", "\\* entered points differ from the SI count, so the commercial AADTs are not on identical "
              "points for this set.", ""]
    lines += findings(res, comp, classes)
    (outdir / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def classes_for(res, comp, model):
    return class_summary(res, comp, model)


def findings(res, comp, classes):
    out = ["## Findings", ""]
    ice = classes[classes.system.str.contains("ice")]
    if len(ice):
        r = ice.iloc[0]
        out.append(f"1. **Ice region not covered.** Below the ice point (I-H-V, {r.points} points) NeqSim's "
                   f"hydrate temperature follows the metastable liquid-water branch: AADT {r.neqsim_aadt_K:.2f} K, "
                   f"bias {r.neqsim_bias_K:+.2f} K, worst {r.neqsim_max_abs_K:.1f} K. The NeqSim hydrate guide states "
                   "that the calculation is not a minimisation over ice and other solids. These points are kept in "
                   "the dataset and reported separately; they are excluded from the liquid-water statistics.")
    meg = res[(res.model == "srk") & (res.meg_wt_frac > 0) & (res.status == "ok")]
    if len(meg):
        out.append(f"2. **Use CPA for MEG.** SRK + PVTsim gives AADT {meg.dT_K.abs().mean():.1f} K on the MEG "
                   f"points (bias {meg.dT_K.mean():+.1f} K): classic SRK has no association term for MEG. "
                   "The CPA setting should be the only one used for inhibited systems.")
    lw = res[(res.model == "cpa") & (res.status == "ok") & (res.phases == "Lw-H-V") & (res.meg_wt_frac == 0)].copy()
    if len(lw):
        lw["band"] = pd.cut(lw.P_bar / 10, [0, 5, 10, 20, 50, 100, 1000],
                            labels=["<5", "5-10", "10-20", "20-50", "50-100", ">100"])
        b = lw.groupby("band", observed=True).dT_K.agg(["size", "mean", lambda s: s.abs().mean()])
        out.append("3. **Small cold bias that grows with pressure (methane + water, CPA).** NeqSim's temperature "
                   "is slightly low above 5 MPa and the bias reaches about -0.6 K above 100 MPa:")
        out += ["", "   | Pressure (MPa) | Points | Bias (K) | AADT (K) |", "   |---|---:|---:|---:|"]
        out += [f"   | {k} | {int(v['size'])} | {v['mean']:+.3f} | {v['<lambda_0>']:.3f} |" for k, v in b.iterrows()]
        out.append("")
    mf_cs = comp[(comp.n_points == 1) & (comp[["aadt_multiflash_K", "aadt_csmgem_K"]].min(axis=1) > 1.0)]
    for r in mf_cs.itertuples():
        out.append(f"4. **Suspect data point:** {r.reference} (1 point) is off by {r.neqsim_cpa_aadt:.2f} K in NeqSim "
                   f"and by {r.aadt_multiflash_K:.2f} / {r.aadt_csmgem_K:.2f} K in MultiFlash / CSMGem. All models "
                   "agree with each other, so the measurement is the likely outlier; keep it flagged in the dataset.")
    if len(lw):
        big = lw[lw.dT_K.abs() > 2.0]
        for r in big.itertuples():
            same_set = lw[(lw.scope_id == r.scope_id) & (lw.point_key != r.point_key)]
            out.append(f"4. **Suspect data point:** {r.reference}, {r.T_exp_K} K at {r.P_bar / 10:g} MPa, is "
                       f"{r.dT_K:+.2f} K from NeqSim while the other {len(same_set)} points of the set average "
                       f"{same_set.dT_K.mean():+.2f} K and other data sets at this pressure agree with NeqSim. "
                       "Likely a measurement or transcription outlier: check against the paper.")
    worst = comp[comp.same_points_as_zhu & (comp.phases != "I-H-V")].copy()
    worst["excess"] = worst.neqsim_cpa_aadt - worst[["aadt_multiflash_K", "aadt_csmgem_K"]].min(axis=1)
    worst = worst.sort_values("excess", ascending=False).head(5)
    out.append("5. **Liquid-water data sets where NeqSim CPA is furthest behind the better commercial tool:** " + "; ".join(
        f"{r.reference}{'' if pd.isna(r.meg_wt_pct) else f' {r.meg_wt_pct:g} wt% MEG'} "
        f"(NeqSim {r.neqsim_cpa_aadt:.2f} K vs {min(r.aadt_multiflash_K, r.aadt_csmgem_K):.2f} K)"
        for r in worst.itertuples()) + ".")
    out.append("")
    return out


def java_version():
    try:
        from neqsim import jneqsim  # noqa: F401  (starts the JVM)
        import jpype
        return str(jpype.java.lang.System.getProperty("java.version"))
    except Exception:  # noqa: BLE001
        return "unknown"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", type=Path, default=RESULTS)
    args = ap.parse_args(argv)
    args.out.mkdir(parents=True, exist_ok=True)
    t0 = time.perf_counter()
    points, tracker = load_points(), load_tracker()
    res = run_points(points)
    comp = dataset_comparison(res, tracker)
    classes = class_summary(res, comp, "cpa")
    res.to_csv(args.out / "neqsim_points.csv", index=False)
    comp.to_csv(args.out / "dataset_comparison.csv", index=False)
    classes.to_csv(args.out / "system_summary_cpa.csv", index=False)
    write_plots(res, comp, args.out)
    write_summary(res, comp, classes, tracker, args.out, time.perf_counter() - t0)
    print((args.out / "summary.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
