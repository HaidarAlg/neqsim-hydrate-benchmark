# Ice + hydrate + vapour equilibrium in the hydrate formation-temperature flash

Closes #5609. Follows up the review of #5606 (this branch is stacked on it: until #5606 merges, its three
commits also show here).

## Problem

Below 0 °C without inhibitor, `HydrateFormationTemperatureFlash` compared hydrate water with the aqueous
liquid, which below its freezing point is metastable with respect to ice. The result followed the
supercooled-liquid hydrate curve: 263.5 K instead of the measured 244.2 K at 0.971 MPa (Yasuda and Ohmura
2008), and 6.44 K AADT over the 19 methane I-H-V points of the benchmark in #5606.

## Change

- The water reference is now `min(f_water(fluid), f_ice)`. Ice has the lower chemical potential below the
  freezing point, so free water is ice and the equilibrium is I-H-V. With MEG or salt the aqueous water
  fugacity is lower, so ice takes over only below the depressed freezing point.
- `f_ice` = pure liquid water in the fluid model (liquid root of a one-component phase of the same class, as
  `ComponentSolid` builds its reference) × `ComponentSolid.waterIceToLiquidFugacityRatio(T, P, Δh_fus)`.
  This is the ice description the freezing-point flash already used, extracted into a public static helper;
  `fugcoef2` calls it with no numerical change (the solid/freezing tests are unchanged).
- The ice reference also applies when the gas is the water reference: a gas between its frost point and its
  liquid dew point is supersaturated with respect to ice. Without this the residual changed definition at
  the dew point and a trace-water case had two roots.
- `isIceReference()` on the flash and on `HydrateEquilibriumDiagnostics` reports when ice set the reference.
- The secant iteration now aims at a 1e-7 residual; acceptance is unchanged at 1e-6. The hydrate-ice
  residual changes more slowly with temperature, and the 1e-6 limit alone left 1e-4 K start dependence.

## Results (SRK-CPA, mixing rule 10), measured 5 December 2026

| Methane I-H-V, 19 points, 244-273 K | AADT (K) | Bias (K) | Largest (K) |
|---|---:|---:|---:|
| Before (supercooled liquid) | 6.44 | +6.44 | 19.3 |
| After (ice when stable) | **0.55** | +0.54 | 1.85 |
| MultiFlash 7.0 / CSMGem on the same data (Zhu et al. 2023) | 0.73 / 0.53 | | |

The two points above the calculated quadruple point (272.80 and 272.90 K; measured quadruple point
272.9 ± 0.2 K) stay liquid-water equilibria. Liquid-water and MEG results are unchanged (regression
baselines of `MethaneHydrateMeasuredDataTest` to 1e-4 K).

## Tests

- New `HydrateIceEquilibriumTest`: the ice/liquid fugacity ratio against the ice/supercooled-water vapour
  pressure ratio at 263.15 K (0.907), four measured I-H-V points (regression ±0.02 K, measurement ±1.5 K),
  start independence, and unchanged liquid-water and MEG results.
- `MethaneHydrateMeasuredDataTest.iceRegionIsNotYetModelled` becomes `iceRegionUsesIceReference`.
- `HydrateTemperatureRobustnessTest`: the independent residual uses the same reference definition (water-rich
  phase or ice), so the 5 bar / 1000 ppm case now checks the ice equilibrium.
- `HydrateModelsGuideDocumentationTest` compiles and runs the new ice example in the hydrate guide.
- All 449 tests that touch hydrate, freezing, solid or ice code pass, including the slow ones
  (`-DexcludedTestGroups=`). `spotless:check`, `checkstyle:check` and `javadoc:javadoc` pass.
  Code health (`devtools/code_health.py`, source + PMD + SpotBugs with the workflow-pinned Temurin 17.0.21+9)
  passes with 0 new finding groups.

## Docs and skills

- `docs/thermo/hydrate_models.md`: new section "Ice + hydrate + vapour below the freezing point" with the
  equation, the measurement and a test-compiled example.
- `docs/benchmarks/methane_hydrate_benchmark.md` and `docs/benchmarks/index.md`: ice row and Known
  Limitations updated.
- `.github/skills/neqsim-flow-assurance/SKILL.md`: when the result is I-H-V, how to check it, and the
  measurement; `last_verified` bumped. The flow-assurance agent does not mention sub-zero hydrates, so it
  needed no change.

The Pitzer route has no ice reference and is unchanged.
