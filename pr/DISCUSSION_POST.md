Open methane hydrate dataset and benchmark: NeqSim vs measured data, MultiFlash 7.0 and CSMGem

Hi all,

I have contributed a hydrate benchmark and would welcome feedback from the maintainers and anyone who uses
NeqSim for hydrate work.

**What.** Zhu et al. (2023, *PCCP* 25, 16807, doi:10.1039/D3CP01465G) compiled 4,000+ hydrate equilibrium
points and published, per data set, the error of MultiFlash 7.0 (CPA-hydrates) and CSMGem. They did not
publish the points. I rebuilt the methane + water and methane + water + MEG part point by point from the
original papers and NIST SRD 156: all 76 data sets in their tables S9 and S32 are accounted for (66 entered,
510 points, each with reference, DOI, uncertainty and a quality flag; 10 excluded with a written reason).
Then I ran NeqSim on every point.

**Results (NeqSim 3.30.0, SRK-CPA + CPA hydrate model, mixing rule 10), on identical points:**

| System | Points | NeqSim | MultiFlash 7.0 | CSMGem |
|---|---:|---:|---:|---:|
| Methane + water | 419 | 0.206 K | 0.235 K | 0.166 K |
| Methane + MEG, 6.9-65 wt% | 61 | 0.719 K | 0.419 K | 0.940 K |

- Methane + water: NeqSim is better than MultiFlash on these data, with a small cold bias at very high
  pressure (about −0.6 K above 100 MPa).
- MEG: NeqSim is too cold by about 0.3 K at 10 wt% and 0.9-1.3 K at 20-50 wt%, consistently across five
  papers, in line with the −0.94 K in the hydrate guide's Semenov check. Issue: #5608
- Below 0 °C without inhibitor the calculation follows the metastable liquid-water branch (no ice phase);
  errors reach 19 K at 244 K. Issue: #5609
- The benchmark gallery's methane row (14.0 / 14.2 °C at 100 bar) disagrees with measured data (about
  12.9 °C); the benchmark PR replaces it with a measured point.
- Three sources in the Zhu et al. index are not equilibrium measurements (Xiao et al. 2019 tabulates
  CSMHYD output; Clarke and Bishnoi 2001 and Ohmura et al. 2002 report kinetic or formation conditions).

**Contributions**

1. Dataset: https://github.com/equinor/neqsim-parameterfitting/pull/20 (`data/thermodynamics/hydrate/`)
2. Benchmark notebook, JUnit test with 10 measured points, benchmark page and gallery update:
   https://github.com/equinor/neqsim/pull/5606

Questions for the maintainers: is `data/thermodynamics/hydrate/` the right home for the data, and would you
like the same workflow extended to CO2, natural-gas mixtures and methanol next?

— @HaidarAlg
