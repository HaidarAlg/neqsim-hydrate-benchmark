"""Assemble the two pull-request payloads under pr/, mirroring each target repository's layout.

  pr/neqsim-parameterfitting/   -> equinor/neqsim-parameterfitting (dataset)
  pr/neqsim/                    -> equinor/neqsim (notebook, JUnit test, benchmark page)

Run after project_kit/tools/build_dataset.py and benchmark/hydrate_benchmark.py.
"""
import shutil
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent
KIT = ROOT / "project_kit"
PF = ROOT / "pr" / "neqsim-parameterfitting" / "data" / "thermodynamics" / "hydrate"
NQ = ROOT / "pr" / "neqsim"

INDEX_COLS = ["scope_id", "reference", "doi", "system", "source_table", "meg_wt_pct", "phases", "Tmin_K",
              "Tmax_K", "Pmin_MPa", "Pmax_MPa", "n_points", "n_entered", "zhu_train_or_test",
              "aadt_cash_K", "aadt_multiflash_K", "aadt_csmgem_K", "status", "exclusion_reason", "notes"]


def dataset_index():
    t = pd.read_csv(KIT / "scope_methane_and_MEG.csv").rename(columns={"id": "scope_id"})
    t["n_entered"] = t["n_entered"].fillna(0).astype(int)
    out = t[INDEX_COLS]
    out.to_csv(KIT / "data" / "hydrate" / "zhu2023-methane-datasets.csv", index=False)
    return out


def main():
    idx = dataset_index()
    PF.mkdir(parents=True, exist_ok=True)
    for f in ("methane-water.csv", "methane-water-MEG.csv", "zhu2023-methane-datasets.csv"):
        shutil.copy2(KIT / "data" / "hydrate" / f, PF / f)
    nb_dir = NQ / "examples" / "notebooks"
    nb_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(ROOT / "benchmark" / "methane_hydrate_benchmark.ipynb", nb_dir / "methane_hydrate_benchmark.ipynb")
    img = NQ / "docs" / "benchmarks" / "images"
    img.mkdir(parents=True, exist_ok=True)
    for f in ("error_vs_pressure.png", "dataset_aadt_vs_commercial.png", "error_vs_temperature.png"):
        shutil.copy2(ROOT / "benchmark" / "results" / f, img / f"methane_hydrate_{f}")
    data = NQ / "docs" / "benchmarks" / "data"
    data.mkdir(parents=True, exist_ok=True)
    shutil.copy2(ROOT / "benchmark" / "results" / "dataset_comparison.csv", data / "methane_hydrate_dataset_comparison.csv")
    print(f"index: {len(idx)} data sets -> {PF}")
    print(f"neqsim payload -> {NQ}")


if __name__ == "__main__":
    main()
