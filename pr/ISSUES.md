# Issue drafts for equinor/neqsim

Open these after the Discussion, linking the benchmark PR. Each states the evidence and how to reproduce.

---

## Issue 1: Hydrate temperature with MEG is too low, increasingly with MEG concentration (SRK-CPA)

**Summary.** With `SystemSrkCPAstatoil` + mixing rule 10, the methane hydrate formation temperature with MEG
is systematically too low between 10 and 50 wt% MEG, by 0.3 K at 10 wt% and 0.9-1.2 K at 20-50 wt%, across
five independent papers (61 points in all, 6.9-65 wt%).

| MEG (wt%) | Points | Data sets | Mean T_calc − T_exp (K) | MultiFlash 7.0 AADT (K) | CSMGem AADT (K) |
|---:|---:|---:|---:|---:|---:|
| 6.9 | 10 | 1 | +0.16 | 0.17 | 0.35 |
| 10 | 12 | 3 | −0.29 | 0.27 | 0.16 |
| 19.2-20 | 10 | 3 | −0.88 | 0.71 | 0.35 |
| 30 | 8 | 2 | −0.95 | 0.48 | 0.19 |
| 35-40 | 8 | 2 | −1.22 | 0.61 | 0.51 |
| 50 | 10 | 3 | −1.07 | 0.25 | 2.03 |
| 65 | 3 | 1 | +0.43 | 0.75 | 7.52 |

Data: Robinson and Ng (1986), doi:10.2118/86-04-01; Haghighi et al. (2009), doi:10.1016/j.fluid.2008.10.006;
Mohammadi and Richon (2010), doi:10.1021/ie901357m, and (2011), doi:10.1021/je2005038; Eichholz et al. (2004),
doi:10.1021/je034179f. MultiFlash and CSMGem errors on the same data sets: Zhu et al. (2023), PCCP 25, 16807,
SI table S32. This agrees with the −0.94 K mean error for MEG on Semenov et al. (2023) in
`docs/thermo/hydrate_models.md`. Pure water at the same pressures is within about 0.2 K, so the deviation
appears to come from the water activity in the MEG solution (water-MEG CPA interaction), not from the
hydrate parameters. (The sign change at 65 wt% is worth checking too: the error there is only 3 points.)

**Reproduce.** `examples/notebooks/methane_hydrate_benchmark.ipynb`, or

```java
SystemInterface f = new SystemSrkCPAstatoil(274.36, 78.6);   // measured 274.36 K at 7.86 MPa, 30 wt% MEG
f.addComponent("methane", 5.0);
f.addComponent("water", 0.7 / 0.01801528);
f.addComponent("MEG", 0.3 / 0.06206784);
f.setMixingRule(10); f.setMultiPhaseCheck(true); f.setHydrateCheck(true);
new ThermodynamicOperations(f).hydrateFormationTemperature();
// NeqSim 3.30.0: 273.31 K (-1.05 K)
```

**Suggested next step.** Check the water activity / freezing-point depression of water + MEG predicted by
CPA against measured data, and the water-MEG binary parameters. All 61 points are in the
neqsim-parameterfitting hydrate dataset, so a refit can be checked against them directly.

---

## Issue 2: Hydrate formation temperature below 0 °C ignores ice (ice-hydrate-vapour not modelled)

**Summary.** For inhibitor-free water below the ice point, `hydrateFormationTemperature()` returns the
metastable liquid-water hydrate curve. The error against measured ice-hydrate-vapour data grows from 0.5 K
near 272 K to 19 K at 244 K.

| Source | T_exp (K) | P (MPa) | NeqSim CPA (K) | Error (K) |
|---|---:|---:|---:|---:|
| Yasuda and Ohmura (2008), doi:10.1021/je800396v | 244.2 | 0.971 | 263.48 | +19.3 |
| Yasuda and Ohmura (2008) | 256.3 | 1.485 | 267.64 | +11.3 |
| Yasuda and Ohmura (2008) | 265.5 | 2.008 | 270.63 | +5.1 |
| Hachikubo et al. (2002), 4th ICGH | 268.4 | 2.324 | 272.08 | +3.7 |
| Yasuda and Ohmura (2008) | 272.2 | 2.471 | 272.68 | +0.5 |

The hydrate guide notes that the calculation is not a global minimisation over ice and other solids. A
user calculating hydrate conditions for, e.g., a subzero pipeline section with water but no inhibitor gets
a temperature many kelvin too high, with no warning.

**Suggested next step.** Either add an ice reference state for water (hydrate-ice equilibrium below the
quadruple point, about 272.9 K and 2.53 MPa for methane), or emit a warning when the result is below
273.15 K and no inhibitor is present. `MethaneHydrateMeasuredDataTest.iceRegionIsNotYetModelled` documents
the current behaviour and should be inverted when this is fixed.
