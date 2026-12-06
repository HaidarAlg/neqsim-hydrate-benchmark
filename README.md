# NeqSim methane hydrate benchmark

An open, point-level dataset of methane hydrate equilibria (methane + water and methane + water + MEG) and
a benchmark of [NeqSim](https://github.com/equinor/neqsim)'s hydrate model against it, compared data set by
data set with the MultiFlash 7.0 and CSMGem errors reported by Zhu et al. (2023).

By [@HaidarAlg](https://github.com/HaidarAlg).

## Contributions upstream

| What | Where |
|---|---|
| Dataset: 510 measured points with reference, DOI, uncertainty and quality flag | [equinor/neqsim-parameterfitting#20](https://github.com/equinor/neqsim-parameterfitting/pull/20) |
| Benchmark notebook, JUnit test, benchmark page, gallery correction | [equinor/neqsim#5606](https://github.com/equinor/neqsim/pull/5606) |
| Issue: hydrate temperature with MEG is too low | [equinor/neqsim#5608](https://github.com/equinor/neqsim/issues/5608) |
| Issue: ice-hydrate-vapour equilibrium not modelled | [equinor/neqsim#5609](https://github.com/equinor/neqsim/issues/5609) |
| Discussion | [equinor/neqsim#5610](https://github.com/equinor/neqsim/discussions/5610) |
| Ice + hydrate + vapour: my model (#5616, 0.55 K) was superseded by the maintainers' solver in #5607 (0.345 K); my tests and the gas-only frost-point case are kept in #5617 | [equinor/neqsim#5617](https://github.com/equinor/neqsim/pull/5617) |
| SRK-CPA water–MEG pair fitted to binary water + MEG data (MEG cold bias, #5608): 0.719 K to 0.442 K | [equinor/neqsim#5621](https://github.com/equinor/neqsim/pull/5621) |
| CI fix for the dataset repository | [equinor/neqsim-parameterfitting#22](https://github.com/equinor/neqsim-parameterfitting/pull/22) |

## Scope

Zhu, Norris, Aman and May (2023), *A cage-specific hydrate equilibrium model for robust predictions of
industrially-relevant mixtures*, PCCP 25, 16807 ([doi:10.1039/D3CP01465G](https://doi.org/10.1039/D3CP01465G)),
index 76 published data sets for these systems in supporting-information tables S9 and S32 (593 points),
with the AADT of MultiFlash 7.0 and CSMGem on each. They do not list the points. Every data set is
accounted for here:

- **66 entered (510 points).** 64 contain exactly the points Zhu et al. used; two are incomplete (Thakore
  and Holder 1987, 6 of 7; Verma 1974, 5 of 7).
- **10 excluded with a reason.** Not equilibrium measurements (Xiao et al. 2019 tabulates CSMHYD output;
  Clarke and Bishnoi 2001 and Ohmura et al. 2002 report kinetic or formation conditions), duplicates in the
  SI (Guo et al. 1992, Hu et al. 2017b), a methanol system outside scope, and three sources that are not
  obtainable (a trade-magazine article, an ISOPE paper sold per paper, and a paper whose tables were
  deposited and never printed).

Quality flags: A 42 points, B 397, C 71. Points come from the original papers (39 data sets) or from NIST
SRD 156, the [Clathrate Hydrate Physical Property Database](https://gashydrates.nist.gov/) (27 data sets;
15 of them checked value by value against the papers). Every transcribed value records the table it came
from in `project_kit/data/sources/direct_transcriptions.csv`.

## Results (NeqSim 3.30.0, SRK-CPA + CPA hydrate model, mixing rule 10)

| System | Points | NeqSim AADT (K) | Same points: NeqSim / MultiFlash 7.0 / CSMGem |
|---|---:|---:|---|
| Methane + water (Lw-H-V), 2.5-150 MPa | 430 | 0.207 | 0.206 / 0.235 / 0.166 (419 points) |
| Methane + MEG, 6.9-65 wt% | 61 | 0.719 (0.442 with [#5621](https://github.com/equinor/neqsim/pull/5621)) | 0.719 / 0.419 / 0.940 |
| Methane + ice (I-H-V), 244-273 K | 19 | 6.44 (0.345 on current master, #5607) | 6.44 / 0.73 / 0.53 |

1. For methane + water NeqSim is better than MultiFlash on these data and a little behind CSMGem, with a
   cold bias that grows to about −0.6 K above 100 MPa.
2. With MEG NeqSim 3.30.0 is too cold: about −0.3 K at 10 wt% and −0.9 to −1.3 K at 20-50 wt%, across five papers.
   The cause is mostly the water activity of the water + MEG liquid (its freezing point is 0.4-2.4 K too low);
   the pair fitted to binary data in [#5621](https://github.com/equinor/neqsim/pull/5621) gives 0.442 K. See
   [`benchmark/meg/`](benchmark/meg/README.md).
3. Below 0 °C without inhibitor NeqSim 3.30.0 follows the metastable liquid-water branch (errors up to 19 K).
   Current master (automatic water reference, #5607) brings these 19 points to 0.345 K.
4. Classic SRK with the PVTsim hydrate parameters is not usable with MEG (errors of several kelvin).
5. NeqSim's benchmark gallery listed 14.0 °C at 100 bar for methane; measured data give about 12.9 °C.

Full tables, per data set results and plots: [`benchmark/results/summary.md`](benchmark/results/summary.md)
and the notebook [`benchmark/methane_hydrate_benchmark.ipynb`](benchmark/methane_hydrate_benchmark.ipynb).

## Layout

| Path | What it is |
|---|---|
| `project_kit/scope_methane_and_MEG.csv` | Tracker: one row per published data set, with status, exclusion reason, DOI and source. |
| `project_kit/data/hydrate/` | The point data (`methane-water.csv`, `methane-water-MEG.csv`) and the data set index. |
| `project_kit/data/sources/direct_transcriptions.csv` | Every value transcribed from a paper, with its table. |
| `project_kit/tools/verify_scope_against_si.py` | Checks every tracker row against SI tables S9/S32. |
| `project_kit/tools/build_dataset.py` | Builds the data files and the tracker; every decision is written down there. |
| `project_kit/tools/check_nist_against_pdf.py` | Checks NIST-derived values against a paper's text. |
| `benchmark/hydrate_benchmark.py` | Runs NeqSim on every point and writes `benchmark/results/`. |
| `tests/` | Data-integrity tests and NeqSim regression/accuracy tests (pytest). |
| `pr/` | The files submitted upstream, the PR descriptions, the issue texts and the Discussion text. |

The source PDFs (papers, the Zhu et al. paper, SI and thesis) are not included for copyright reasons.
`verify_scope_against_si.py` needs the SI PDF from the article page.

## Reproducing

```bash
python -m venv .venv && .venv/Scripts/pip install neqsim pandas numpy matplotlib pytest pymupdf nbformat nbconvert ipykernel
# Java 17+ on JAVA_HOME
python project_kit/tools/build_dataset.py        # data files + tracker (downloads the NIST JSON once)
python benchmark/hydrate_benchmark.py            # NeqSim on every point -> benchmark/results/
python -m pytest                                 # tests
python benchmark/make_notebook.py && jupyter nbconvert --to notebook --execute --inplace benchmark/methane_hydrate_benchmark.ipynb
```

On Windows with the Microsoft Store Python, install into a venv with a short path: `pip install neqsim`
into the user site fails with "filename too long".

## Possible extensions

- The 12 data sets still sourced only from NIST (65 points, quality C) need their original papers
  (conference proceedings, pre-1950 reports, SPE papers).
- The same workflow applies to the other 300 data sets in the Zhu et al. index
  (`project_kit/zhu2023_dataset_index.csv`): CO2, natural-gas mixtures, methanol and salts.
