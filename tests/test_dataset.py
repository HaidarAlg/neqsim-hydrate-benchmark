"""Integrity checks for the hydrate data files and the scope tracker (no NeqSim needed)."""
import re
from pathlib import Path

import pandas as pd
import pytest

KIT = Path(__file__).resolve().parents[1] / "project_kit"
FILES = ["methane-water.csv", "methane-water-MEG.csv"]
HEADER = ["id", "temperature_K", "pressure_bar", "component_1", "component_2", "component_3",
          "inhibitor", "inhibitor_wt_frac", "phases", "reference", "doi", "scope_id",
          "uncertainty_T_K", "uncertainty_P_bar", "quality_flag", "notes"]


@pytest.fixture(scope="module")
def tracker():
    return pd.read_csv(KIT / "scope_methane_and_MEG.csv")


@pytest.fixture(scope="module", params=FILES)
def data(request):
    return request.param, pd.read_csv(KIT / "data" / "hydrate" / request.param)


def test_header_follows_template(data):
    _, df = data
    assert list(df.columns) == HEADER


def test_values_are_physical(data):
    _, df = data
    assert df.id.is_unique and (df.id.to_numpy() == list(range(1, len(df) + 1))).all()
    assert df.temperature_K.between(230, 330).all()
    assert df.pressure_bar.between(5, 2000).all()
    assert df.component_1.eq("methane").all() and df.component_2.eq("water").all()
    assert df.quality_flag.isin(["A", "B", "C"]).all()
    assert df.phases.isin(["Lw-H-V", "I-H-V"]).all()
    assert not df.duplicated(["temperature_K", "pressure_bar", "scope_id", "inhibitor_wt_frac"]).any()


def test_ice_phase_label_matches_temperature(data):
    _, df = data
    pure = df[df.inhibitor.isna()]
    assert (pure[pure.phases == "I-H-V"].temperature_K < 273.2).all()
    assert (pure[pure.phases == "Lw-H-V"].temperature_K >= 272.9).all()  # quadruple point ~272.9 K


def test_dois_are_well_formed(data):
    _, df = data
    dois = df.doi.dropna()
    assert dois.map(lambda d: bool(re.fullmatch(r"10\.\d{4,9}/\S+", d))).all()


def test_reference_is_author_year(data):
    _, df = data
    assert df.reference.str.fullmatch(r"[A-Za-z]+\d{4}[a-z]?").all()


def test_meg_file(data):
    name, df = data
    if "MEG" in name:
        assert df.inhibitor.eq("MEG").all() and df.inhibitor_wt_frac.between(0, 1).all()
    else:
        assert df.inhibitor.isna().all() and df.inhibitor_wt_frac.isna().all()


def test_tracker_statuses_are_complete(tracker):
    assert tracker.id.is_unique
    assert tracker.status.isin(["entered", "excluded", "to collect"]).all()
    excluded = tracker[tracker.status == "excluded"]
    assert excluded.exclusion_reason.fillna("").str.len().gt(20).all()
    collect = tracker[tracker.status == "to collect"]
    assert collect.notes.fillna("").str.len().gt(0).all(), "say what is needed for every row left to collect"


def test_every_point_links_to_an_entered_row(tracker):
    t = tracker.set_index("id")
    counts = {}
    for name in FILES:
        df = pd.read_csv(KIT / "data" / "hydrate" / name)
        for sid, grp in df.groupby("scope_id"):
            assert t.loc[sid, "status"] == "entered", sid
            assert t.loc[sid, "data_file"] == f"data/hydrate/{name}"
            if "MEG" in name:
                assert (grp.inhibitor_wt_frac * 100 - t.loc[sid, "meg_wt_pct"]).abs().max() < 1e-6
            counts[sid] = len(grp)
    entered = t[t.status == "entered"]
    assert set(entered.index) == set(counts)
    for sid, row in entered.iterrows():
        assert row.n_entered == counts[sid], sid


def test_points_lie_inside_the_si_ranges(tracker):
    """Entered points must fall inside the T/P range Zhu et al. report for that data set, unless
    the tracker notes explain a difference."""
    t = tracker.set_index("id")
    for name in FILES:
        df = pd.read_csv(KIT / "data" / "hydrate" / name)
        for sid, grp in df.groupby("scope_id"):
            row = t.loc[sid]
            inside = (grp.temperature_K.between(row.Tmin_K - 0.15, row.Tmax_K + 0.15)
                      & (grp.pressure_bar / 10).between(row.Pmin_MPa * 0.995, row.Pmax_MPa * 1.005))
            if not inside.all():
                assert isinstance(row.notes, str) and ("NIST holds" in row.notes or "PARTIAL" in row.notes), sid
