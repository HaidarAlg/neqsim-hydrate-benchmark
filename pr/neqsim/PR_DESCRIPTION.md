# Methane hydrate benchmark against 510 measured points, with MultiFlash and CSMGem comparison

## Summary

Adds a benchmark of NeqSim's hydrate formation temperature against measured methane + water and
methane + water + MEG data, compared data set by data set with the MultiFlash 7.0 and CSMGem errors that
Zhu et al. (2023, PCCP 25, 16807) report on the same data. All 76 data sets that Zhu et al. index for these
systems are accounted for (66 entered, 10 excluded with a reason). The dataset itself is in
equinor/neqsim-parameterfitting (https://github.com/equinor/neqsim-parameterfitting/pull/20).

Discussion: https://github.com/equinor/neqsim/discussions/5610. Related issues: #5608 (MEG cold bias), #5609 (ice region).

## Changes

- `examples/notebooks/methane_hydrate_benchmark.ipynb`: runs NeqSim on every point (SRK-CPA + CPA hydrate,
  and classic SRK + PVTsim for comparison), records convergence, tabulates AADT and bias by system and per
  data set, and plots. Reads the data from a local checkout of neqsim-parameterfitting or from GitHub.
- `src/test/java/neqsim/thermodynamicoperations/flashops/saturationops/MethaneHydrateMeasuredDataTest.java`:
  10 representative measured points (2.9-138 MPa, 0-50 wt% MEG) with a 0.02 K regression baseline and an
  accuracy bound against the measurement (1 K, 1.5 K with MEG), plus one test documenting that the ice
  region is not modelled.
- `docs/benchmarks/methane_hydrate_benchmark.md` (+ images, per data set CSV): the benchmark summary.
- `docs/benchmarks/index.md`: dashboard row and a link to the new page, a Known Limitations row for the ice
  region, and a corrected methane row in the hydrate table. The previous row gave 14.0 °C (Sloan) and
  14.2 °C (NeqSim) at 100 bar; measured data give about 12.9 °C, and NeqSim gives 12.76 °C (as the hydrate
  guide also states). The row now uses a measured point.

## Results (NeqSim 3.30.0, SRK-CPA)

| System | Points | NeqSim AADT (K) | Same points: NeqSim / MultiFlash 7.0 / CSMGem |
|---|---:|---:|---|
| Methane + water (Lw-H-V) | 430 | 0.207 | 0.206 / 0.235 / 0.166 (419 points) |
| Methane + MEG, 6.9-65 wt% | 61 | 0.719 | 0.719 / 0.419 / 0.940 |
| Ice region (I-H-V) | 19 | 6.44 | not modelled (MultiFlash 0.73, CSMGem 0.53) |

Findings, each with evidence in the notebook: a cold bias with MEG that grows with concentration (−0.3 K at
10 wt%, −0.9 to −1.3 K at 20-50 wt%, consistent across five papers); no ice-hydrate-vapour equilibrium; a
small cold bias at high pressure (about −0.6 K above 100 MPa). Issues are opened separately for the first two.

## Testing

- `MethaneHydrateMeasuredDataTest`: 11/11 pass in the Maven build on current master
  (`./mvnw test -Dtest=MethaneHydrateMeasuredDataTest`, Java 21); `./mvnw spotless:check` passes.
- Notebook executes top to bottom (`jupyter nbconvert --execute`); all 1020 NeqSim calculations converge.
- The Python benchmark that produced the numbers has its own tests (data integrity and regression): 27 pass.
