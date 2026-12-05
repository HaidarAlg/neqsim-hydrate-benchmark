"""NeqSim hydrate temperatures at representative measured points.

Two checks per point:
  * regression: the CPA result must stay within 0.02 K of the baseline recorded with neqsim 3.30.0,
    so a code change that moves the hydrate curve is noticed;
  * accuracy: the result must be within the stated tolerance of the measurement (1 K for methane +
    water, 1.5 K with MEG, reflecting the known cold bias with MEG).
Skipped when neqsim or a Java runtime is not available.
"""
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "benchmark"))
neqsim = pytest.importorskip("neqsim")

import hydrate_benchmark as hb  # noqa: E402

POINTS = pd.read_csv(Path(__file__).parent / "data" / "regression_points.csv")
CPA = next(m for m in hb.MODELS if m.key == "cpa")


@pytest.mark.parametrize("row", POINTS.to_dict("records"),
                         ids=lambda r: f"{r['reference']}-{r['P_bar']}bar-MEG{r['meg_wt_frac']}")
def test_cpa_hydrate_temperature(row):
    T, converged, structure, _ = hb.hydrate_temperature(CPA, row["T_exp_K"], row["P_bar"], row["meg_wt_frac"])
    assert converged
    assert structure == 1  # methane forms structure I
    assert T == pytest.approx(row["T_neqsim_cpa_K"], abs=0.02)
    tolerance = 1.5 if row["meg_wt_frac"] > 0 else 1.0
    assert abs(T - row["T_exp_K"]) < tolerance


def test_result_does_not_depend_on_starting_temperature():
    row = POINTS.iloc[1]
    a = hb.hydrate_temperature(CPA, row.T_exp_K, row.P_bar)[0]
    b = hb.hydrate_temperature(CPA, row.T_exp_K + 10, row.P_bar)[0]
    assert a == pytest.approx(b, abs=1e-3)


def test_ice_region_is_not_modelled():
    """Documents a known limitation: below 273 K NeqSim returns the metastable liquid-water branch.
    If this test starts failing, NeqSim has gained ice-hydrate-vapour equilibrium: update the benchmark."""
    T = hb.hydrate_temperature(CPA, 244.2, 9.71)[0]  # Yasuda and Ohmura (2008), I-H-V, measured 244.2 K
    assert T - 244.2 > 10
