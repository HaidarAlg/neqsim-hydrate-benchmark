# SRK-CPA water–MEG pair: diagnosis and fit

Scripts behind the water–MEG change proposed to NeqSim for the MEG cold bias
([equinor/neqsim#5608](https://github.com/equinor/neqsim/issues/5608)). They need a local NeqSim build in
`../../repos/neqsim` (`target/classes` and `target/cp.txt`).

| File | What it does |
|---|---|
| `cpa_meg.py` | Shared helpers: loads a trial water–MEG pair into NeqSim's INTER table and computes freezing points, total pressures, water activity, bubble temperatures, hydrate temperatures and phase partition. |
| `fit_cpa_meg.py` | Fits the pair to binary water + MEG data only (`constant`, `linear`, `inverse`, `asym`, `asym_linear` forms). |
| `evaluate_cpa_meg.py` | Before/after comparison on fitted and independent data for any fitted form. |
| `ecpa_table.py` | Recomputes the CPA-MM / e-CPA / CPA columns of NeqSim's electrolyte CPA-MM guide. |
| `fit_*.json` | Fit results. `fit_asym_3groups.json` is the selected pair. |
| `kamihama_2012_water_meg_101kPa.csv` | Water + MEG bubble temperatures at 101.3 kPa (Kamihama et al. 2012, from NIST ThermoML). |
| `srk_cpa_meg_assessment.csv` | Pointwise output of NeqSim's `devtools/assess_srk_cpa_meg.py`. |

Binary-data cost of each form (lower is better; start 10.49): linear in T 2.13, 1/T 2.22, constant 2.24,
composition-dependent 1.31, composition-dependent + T 1.30.

On the 61 methane + MEG points, the selected composition-dependent pair gives 0.442 K (was 0.719 K;
MultiFlash 0.419 K).

## Review checks (equinor/neqsim#5621)

`review/MegReviewChecks.java` and `review/TegBubble.java` run the same checks against NeqSim master and the PR build:
component order, ion-free e-CPA vs SRK-CPA, the existing asymmetric pairs (MEG–methane, TEG–methane, TEG–water,
TEG–MEG) and the 57 CO2 hydrate controls in brine. Results are in `review/checks_master.csv`, `review/checks_pr.csv`,
`review/teg_nm.csv` (master) and `review/teg_neqsim.csv` (PR). Water + TEG data: `review/teg_water_85kPa.csv`
(Mostafazadeh et al. 2009, NIST ThermoML).
