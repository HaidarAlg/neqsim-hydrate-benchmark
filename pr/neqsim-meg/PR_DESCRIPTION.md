# SRK-CPA water–MEG pair fitted to binary water + MEG data

Refs #5608. Follows the suggestion there to check the aqueous phase first: "an independent check of water
activity or freezing-point depression for binary water + MEG ... before considering a parameter change".

## What the binary data show

With the shipped symmetric SRK-CPA pair (`kij = −0.115`), SRK-CPA rule 10 puts the water + MEG freezing point
0.4–2.4 K too low (ASHRAE, 10–60 mass%). Ice is pure water, so that is the water activity of the liquid alone, and
the error has the same pattern as the hydrate bias in #5608 (−0.3 K at 10 %, about −1 K at 30–50 %). Two other
binary sets agree once the model's own pure-component errors are removed:

- Fujita and Kikuchi (1989) total pressures, 20–51 mass%, −10 to 60 °C. The SRK-CPA pure-water vapour pressure is
  itself +4.6 % at −10 °C to −1.0 % at 60 °C against IAPWS / Murphy and Koop. After removing that, the water
  activity is 1.4 % low on average.
- Kamihama et al. (2012), bubble temperatures at 101.3 kPa (NIST ThermoML): an S-shaped error, too high on the
  water-rich side and too low on the MEG-rich side (0.89 K MAE).

A single temperature-dependent `kij(T)` cannot fix both sides of the boiling curve. Fitted to the freezing and
Fujita data alone, it took the boiling error to 2.23 K. NeqSim's existing composition-dependent CPA pair
(`cpakijx_SRK`/`cpakjix_SRK`, `classic-CPA_Tx`, already used for water–TEG, MEG–methane and TEG–methane) fits
all three sets with two numbers.

## Change

- `INTER.csv` row 7227: `cpakijx_SRK = −0.1101` (water-rich), `cpakjix_SRK = −0.1386` (MEG-rich). `cpakij_SRK`
  stays −0.115. The fit uses the six freezing points, 36 Fujita activities and 19 Kamihama bubble temperatures,
  each group equally weighted. **No hydrate data in the fit.**
- `EosMixingRuleHandler`: `PhaseElectrolyteCPA` now reads the two composition limits as SRK-CPA and CPA-MM
  already did. Without this, ion-free `SystemElectrolyteCPAstatoil` gave 282.70 K against 283.10 K for SRK-CPA
  (`ElectrolyteCPAVolumeSolverPerformanceTest`).

## Results, 5–6 December 2026 (SRK-CPA, rule 10)

| Comparison | Points | Before MAE | After MAE | After bias |
|---|---:|---:|---:|---:|
| Freezing point, ASHRAE (fitted, K) | 6 | 1.131 | 0.327 | −0.110 |
| Water activity from Fujita (fitted, % ln a_w) | 36 | 1.60 | 1.18 | −0.73 |
| Bubble T at 101.3 kPa, Kamihama (fitted, K) | 19 | 0.885 | 0.350 | +0.170 |
| **Methane hydrate, the 61 points of #5608 (K)** | 61 | 0.719 | **0.442** | −0.206 |
| **Methane hydrate, Semenov et al. 2023 (K)** | 25 | 0.938 | **0.492** | −0.460 |

On the 61 points MultiFlash 7.0 gives 0.419 K and CSMGem 0.940 K (Zhu et al. 2023). The hydrate bias by MEG
concentration goes from −0.36/−0.84/−1.12/−1.22/−1.01 K to −0.31/−0.63/−0.65/−0.54/−0.03 K at
10/20/30/40/50 mass%.

**What is not fixed:**
- **20–40 mass%:** a −0.5 to −0.7 K bias remains. The binary water–MEG term does not explain it.
- **65 mass% (Mohammadi and Richon 2011, three points):** these move from +0.43 to +1.49 K. No binary data cover
  65 % at their 247–251 K.
- **Holdout status:** I evaluated the hydrate sets for every candidate form, so they are a diagnostic, not an
  untouched holdout.

Partition (mean absolute relative error, before → after):

| Data | Dissolved methane | Vapour MEG | Vapour water |
|---|---|---|---|
| Kruger 2018 | 11.2 → 9.8 % | 8.0 → 7.8 % | 9.5 → 10.3 % |
| Folas 2007 | 31.1 → 31.5 % | 19.9 → 20.8 % | 9.8 → 11.2 % |

## Changed regression values

All are numerical baselines, and the measured comparisons only improve. `MethaneHydrateMeasuredDataTest` now holds
the MEG points to 1.0 K of measurement, tightened from 1.5 K.

| Test | Before | After |
|---|---:|---:|
| `MethaneHydrateMeasuredDataTest`, MEG at 10 / 30 / 50 mass% (K) | 279.516 / 273.307 / 265.034 | 279.570 / 273.745 / 266.029 |
| Measured values for those points (K) | 280.19 / 274.36 / 266.32 | |
| `HydrateLatticeSelectionTest`, Semenov MEG10 (K) | 277.006 | 277.060 |
| `HydrateAutomaticWaterReferenceTest`, inhibited gas (K) | 266.526 / 263.743 | 266.717 / 263.946 |
| `HydrateAutomaticWaterReferenceTest`, mixed salts (K) | 264.041 / 263.861 | 264.242 / 264.062 |
| `CO2BrineMegHydrateTest` (°C) | 2.708 / 1.903 / 5.675 | 2.728 / 1.925 / 5.692 |
| `HydrateInhibitorwtFlashTest`, MEG wt% | 98.547 | 98.624 |
| `MegVacuumRegenerationTest`, overhead flow (kg/h) | 1120.26 / 1095.04 | 1115.75 / 1090.50 |
| `MegVacuumRegenerationTest`, vapour MEG | 0.001308 / 5.20e-5 | 0.001272 / 5.29e-5 |
| `PipelineDryingTwoFluidComparisonTest`, 92 wt% MEG film, water in gas (ppm) | 199 | 188 |
| `ElectrolyteCpaMmGuideDocumentationTest`, guide example (°C) | 7.2 | 7.6 |

## Tests

- New `CpaWaterMegInteractionTest` covers:
  - rule-10 selection of `classic-CPA_Tx`;
  - four ASHRAE freezing points and four Kamihama bubble temperatures, each as a regression and against
    measurement;
  - the 30 mass% / 78.6 bara hydrate point.
- 1,275 MEG-related tests and 788 electrolyte-CPA tests were run before the baseline updates; the failures were
  exactly the values above. After the updates, the hydrate, TEG, glycol, MEG and electrolyte suites pass with
  `-DexcludedTestGroups=benchmark`: 2,397 tests, 0 failures.
- `devtools/assess_srk_cpa_meg.py --refit` reproduces the fit (−0.11013, −0.13862) and writes the pointwise
  comparison now in `docs/thermo/data/srk_cpa_meg_assessment.csv`.
- `devtools/assess_semenov_hydrates.py` was rerun on the pinned JATS XML: the MEG rows of
  `semenov_2023_srk_cpa.csv` changed, all points converged and passed the lattice check, and water and methanol
  are unchanged.
- Spotless, Ruff (lint and format), the documentation search audit and code health (source, PMD and SpotBugs with the pinned
  Temurin 17.0.21+9: 0 new finding groups).

## Docs, skills, agents

- `docs/thermo/hydrate_models.md`: new section with the fit, the evidence and the reproduction command; Semenov
  MEG row updated.
- `docs/thermo/inter_table_guide.md`: how the composition limits are mixed.
- `docs/thermo/electrolyte_cpa_mm.md`: model-comparison table and Pitzer-grid statement recomputed.
- `docs/benchmarks/methane_hydrate_benchmark.md`, `automatic_hydrate_boundary.md` and `index.md`.
- `docs/process/pipeline-dewatering-and-drying.md`: dated note on the shifted results.
- Skill `neqsim-flow-assurance` (MEG accuracy, `last_verified`), `flow-assurance.agent.md`,
  `CHANGELOG_AGENT_NOTES.md`.
- New data: `src/test/resources/neqsim/thermo/mixingrule/cpa-meg-water/kamihama-2012.csv`, with its source and
  ThermoML digest.

## Review follow-up (6 December 2026, commit 69d4524)

- **Component order:** results do not depend on it (new test `resultsDoNotDependOnComponentOrder`).
- **e-CPA vs SRK-CPA:** ion-free e-CPA equals SRK-CPA and CPA-MM for MEG and TEG (new test
  `ionFreeElectrolyteCpaMatchesSrkCpa`).
- **Existing asymmetric pairs:** SRK-CPA and CPA-MM TEG results are unchanged. e-CPA now uses the TEG–water and
  TEG–methane pairs, which changes its TEG contactor results by 7 % for water in the gas and 13 % for dissolved
  methane. On the 11 water-rich points of the water + TEG bubble temperatures at 85 kPa (Mostafazadeh et al. 2009,
  added; not fitted), the e-CPA error falls from 3.84 to 1.59 K.
- **#5406:** the 40 frozen states give a byte-identical CSV on master and this branch. The 57 CO2 hydrate controls
  are unchanged at every point.
- **Reactive brines and MEG process tests:** 48 reactive classes and 15 MEG process classes, 542 tests, 0 failures
  on both builds.
