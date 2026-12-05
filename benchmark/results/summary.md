# NeqSim hydrate benchmark: methane + water and methane + water + MEG

NeqSim 3.30.0 (Python package `neqsim`), Java 21.0.13.1. Run time 35 s.

## Scope and coverage

Zhu et al. (2023) SI tables S9 and S32 list 76 data sets with 593 points. Of these, 66 are entered (510 points), 10 are excluded with a reason and 0 still need the original paper (see the tracker).

NeqSim was run on all 510 entered points with each model setting. Converged: 1020 of 1020 calculations; failures are listed in `neqsim_points.csv` with status and error, not dropped.

## Model settings

- **cpa**: Recommended NeqSim setting for water/MEG systems: SystemSrkCPAstatoil, mixing rule 10, multiphase check, hydrate check (ComponentHydrateGF).
- **srk**: Classic SRK with the PVTsim hydrate parameters (ComponentHydratePVTsim). Intended for hydrocarbon-water systems; MEG is not described by an association term.
- Feed: 5 mol methane per kg of aqueous solution (water, or water + MEG at the measured salt-free mass fraction). The calculated temperature does not change for 1-20 mol/kg.
- `ThermodynamicOperations.hydrateFormationTemperature()` at the measured pressure, started from the measured temperature (starting 10 K higher gives the same result). Convergence from `getOperation().getDiagnostics().isConverged()`.

## Results by system (NeqSim CPA)

AADT = mean |T_calc - T_exp|; bias = mean (T_calc - T_exp). The matched columns use only the data sets whose entered points are the same points Zhu et al. used, weighted by point count, so NeqSim, MultiFlash 7.0 and CSMGem are compared on identical data.

| System | Sets | Points | Converged | NeqSim AADT (K) | Bias (K) | Max (K) | Matched sets/points | NeqSim matched | MultiFlash 7.0 | CSMGem |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| methane + water (Lw-H-V) | 49 | 430 | 430 | 0.207 | -0.124 | 3.06 | 47/419 | 0.206 | 0.235 | 0.166 |
| methane + ice (I-H-V) | 2 | 19 | 19 | 6.437 | 6.437 | 19.28 | 2/19 | 6.437 | 0.732 | 0.528 |
| methane + MEG 10 wt% | 3 | 12 | 12 | 0.285 | -0.285 | 0.67 | 3/12 | 0.285 | 0.273 | 0.159 |
| methane + MEG 30 wt% | 2 | 8 | 8 | 0.945 | -0.945 | 1.23 | 2/8 | 0.945 | 0.481 | 0.187 |
| methane + MEG 50 wt% | 3 | 10 | 10 | 1.068 | -1.068 | 1.68 | 3/10 | 1.068 | 0.246 | 2.033 |
| methane + MEG 19 wt% | 1 | 3 | 3 | 0.885 | -0.885 | 1.24 | 1/3 | 0.885 | 0.926 | 0.299 |
| methane + MEG 65 wt% | 1 | 3 | 3 | 0.429 | 0.429 | 0.57 | 1/3 | 0.429 | 0.750 | 7.517 |
| methane + MEG 20 wt% | 2 | 7 | 7 | 0.883 | -0.883 | 1.49 | 2/7 | 0.883 | 0.619 | 0.375 |
| methane + MEG 40 wt% | 1 | 4 | 4 | 1.147 | -1.147 | 1.21 | 1/4 | 1.147 | 0.362 | 0.605 |
| methane + MEG 7 wt% | 1 | 10 | 10 | 0.233 | 0.161 | 0.45 | 1/10 | 0.233 | 0.172 | 0.345 |
| methane + MEG 35 wt% | 1 | 4 | 4 | 1.284 | -1.284 | 1.44 | 1/4 | 1.284 | 0.861 | 0.410 |

Same table for the SRK + PVTsim setting:

| System | NeqSim SRK AADT (K) | Bias (K) | Matched: SRK / MultiFlash / CSMGem |
|---|---:|---:|---:|
| methane + water (Lw-H-V) | 0.361 | 0.323 | 0.361 / 0.235 / 0.166 |
| methane + ice (I-H-V) | 6.527 | 6.527 | 6.527 / 0.732 / 0.528 |
| methane + MEG 10 wt% | 0.760 | 0.760 | 0.760 / 0.273 / 0.159 |
| methane + MEG 30 wt% | 5.795 | 5.795 | 5.795 / 0.481 / 0.187 |
| methane + MEG 50 wt% | 17.224 | 17.224 | 17.224 / 0.246 / 2.033 |
| methane + MEG 19 wt% | 1.911 | 1.911 | 1.911 / 0.926 / 0.299 |
| methane + MEG 65 wt% | 31.646 | 31.646 | 31.646 / 0.750 / 7.517 |
| methane + MEG 20 wt% | 2.282 | 2.282 | 2.282 / 0.619 / 0.375 |
| methane + MEG 40 wt% | 10.717 | 10.717 | 10.717 / 0.362 / 0.605 |
| methane + MEG 7 wt% | 0.749 | 0.749 | 0.749 / 0.172 / 0.345 |
| methane + MEG 35 wt% | 7.653 | 7.653 | 7.653 / 0.861 / 0.410 |

## Per data set

| Id | Reference | MEG wt% | Pts (SI/entered) | NeqSim CPA AADT | CPA bias | NeqSim SRK AADT | MultiFlash | CSMGem | CaSH |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | Adisasmito et al. (1991) |  | 11/11 | 0.111 | -0.053 | 0.261 | 0.105 | 0.109 | 0.106 |
| 2 | Aghajanloo et al. (2020) |  | 7/7 | 0.178 | -0.175 | 0.229 | 0.106 | 0.075 | 0.098 |
| 4 | Bottger et al. (2016) |  | 13/13 | 0.110 | 0.031 | 0.302 | 0.055 | 0.125 | 0.117 |
| 5 | Chen et al. (2009) |  | 6/6 | 0.091 | 0.065 | 0.378 | 0.158 | 0.167 | 0.201 |
| 7 | de Menezes et al. (2020) |  | 11/11 | 0.122 | -0.042 | 1.007 | 0.786 | 0.324 | 0.393 |
| 8 | de Roo et al. (1983) |  | 9/9 | 0.123 | 0.045 | 0.353 | 0.184 | 0.186 | 0.212 |
| 9 | Deaton and Frost (1946) |  | 13/13 | 0.104 | -0.088 | 0.163 | 0.132 | 0.060 | 0.066 |
| 10 | Deng et al. (1993) |  | 5/5 | 0.140 | -0.003 | 0.330 | 0.279 | 0.201 | 0.256 |
| 11 | Dickens et al. (1994) |  | 7/7 | 0.191 | -0.147 | 0.163 | 0.186 | 0.154 | 0.154 |
| 12 | Dyadin and Aladko (1996) |  | 6/6 | 0.919 | -0.919 | 1.365 | 0.817 | 0.590 | 0.609 |
| 13 | Galloway et al. (1970) |  | 4/4 | 0.420 | -0.420 | 0.023 | 0.193 | 0.272 | 0.188 |
| 14 | Gayet et al. (2005) |  | 26/26 | 0.157 | -0.137 | 0.370 | 0.151 | 0.076 | 0.116 |
| 16 | Hachikubo et al. (2002) |  | 2/2 | 2.652 | 2.652 | 2.782 | 0.863 | 1.721 | 1.148 |
| 17 | Hu et al. (2017a) |  | 5/5 | 0.317 | -0.315 | 1.463 | 0.662 | 0.178 | 0.317 |
| 19 | Hutz and Englezos (1996) |  | 7/7 | 0.117 | 0.100 | 0.395 | 0.199 | 0.190 | 0.215 |
| 20 | Jager (2001) |  | 11/11 | 0.217 | -0.108 | 0.819 | 0.581 | 0.363 | 0.398 |
| 21 | Jager and Sloan (2001) |  | 12/12 | 0.445 | -0.383 | 0.545 | 0.371 | 0.309 | 0.312 |
| 22 | Javanmardi et al. (2012) |  | 7/7 | 0.209 | -0.190 | 0.129 | 0.240 | 0.155 | 0.159 |
| 24 | Kamari et al. (2017) |  | 17/17 | 0.127 | -0.114 | 0.175 | 0.063 | 0.060 | 0.040 |
| 25 | Kharrat and Dalmazzone (2003) |  | 3/3 | 0.406 | -0.406 | 0.083 | 0.282 | 0.294 | 0.246 |
| 26 | Kobayashi and Katz (1949) |  | 2/2 | 0.050 | 0.019 | 0.805 | 0.532 | 0.271 | 0.347 |
| 27 | Komai et al. (1997) |  | 8/8 | 0.400 | -0.400 | 0.333 | 0.369 | 0.323 | 0.332 |
| 28 | Lafond et al. (2012) |  | 5/5 | 0.196 | -0.196 | 0.129 | 0.074 | 0.084 | 0.050 |
| 29 | Lim et al. (2017) |  | 6/6 | 0.402 | -0.402 | 0.175 | 0.203 | 0.244 | 0.190 |
| 30 | Maekawa (2001) |  | 30/30 | 0.186 | -0.091 | 0.192 | 0.114 | 0.145 | 0.107 |
| 31 | Maekawa (2008a) |  | 9/9 | 0.211 | -0.211 | 0.086 | 0.163 | 0.125 | 0.107 |
| 32 | Marshall et al. (1964a) |  | 11/11 | 0.428 | -0.428 | 0.567 | 0.218 | 0.183 | 0.133 |
| 33 | McLeod and Campbell (1961) |  | 9/9 | 0.137 | -0.137 | 0.582 | 0.300 | 0.115 | 0.174 |
| 34 | Mohammadi et al. (2003) |  | 1/1 | 0.188 | 0.188 | 0.436 | 0.175 | 0.251 | 0.243 |
| 35 | Mohammadi et al. (2005) |  | 11/11 | 0.162 | -0.099 | 0.388 | 0.246 | 0.138 | 0.179 |
| 36 | Mu et al. (2018) |  | 10/10 | 0.232 | -0.229 | 0.130 | 0.212 | 0.166 | 0.170 |
| 37 | Nakamura et al. (2003) |  | 17/17 | 0.136 | -0.116 | 0.173 | 0.066 | 0.054 | 0.012 |
| 38 | Nakano et al. (1999) |  | 3/3 | 0.364 | -0.364 | 1.771 | 0.773 | 0.205 | 0.372 |
| 39 | Nixdorf and Oellrich (1997) |  | 30/30 | 0.161 | -0.140 | 0.239 | 0.090 | 0.052 | 0.051 |
| 40 | Ohgaki et al. (1996) |  | 1/1 | 0.107 | 0.107 | 0.384 | 0.151 | 0.192 | 0.205 |
| 42 | Pahlavanzadeh et al. (2020) |  | 5/5 | 0.124 | -0.026 | 0.188 | 0.146 | 0.117 | 0.126 |
| 43 | Roberts et al. (1940) |  | 3/3 | 0.115 | -0.012 | 0.365 | 0.184 | 0.123 | 0.200 |
| 44 | Saberi et al. (2018) |  | 6/6 | 0.176 | 0.119 | 0.407 | 0.215 | 0.236 | 0.249 |
| 45 | Sabil et al. (2014) |  | 9/9 | 0.447 | 0.447 | 0.839 | 0.662 | 0.590 | 0.671 |
| 46 | Sadeq et al. (2017) |  | 6/6 | 0.220 | 0.220 | 0.679 | 0.489 | 0.383 | 0.464 |
| 47 | Sami et al. (2013) |  | 4/4 | 0.265 | 0.265 | 0.573 | 0.363 | 0.368 | 0.405 |
| 48 | Servio and Englezos (2002) |  | 3/3 | 0.074 | -0.074 | 0.180 | 0.291 | 0.072 | 0.106 |
| 49 | Smelik and King (1997) |  | 6/6 | 0.220 | -0.220 | 0.130 | 0.416 | 0.222 | 0.325 |
| 50 | Sun et al. (2018) |  | 9/9 | 0.150 | -0.150 | 0.224 | 0.070 | 0.042 | 0.071 |
| 53 | Thakore and Holder (1987) |  | 7/6 * | 0.290 | 0.228 | 0.463 | 0.435 | 0.469 | 0.484 |
| 54 | Verma (1974) |  | 7/5 * | 0.211 | -0.184 | 0.199 | 0.219 | 0.190 | 0.176 |
| 55 | Ward et al. (2015) |  | 8/8 | 0.149 | -0.149 | 0.179 | 0.075 | 0.042 | 0.067 |
| 57 | Xu et al. (2017) |  | 4/4 | 0.225 | -0.225 | 0.267 | 0.122 | 0.119 | 0.094 |
| 58 | Yang et al. (2001) |  | 10/10 | 0.270 | -0.228 | 0.238 | 0.180 | 0.200 | 0.185 |
| 59 | Yasuda and Ohmura (2008) |  | 17/17 | 6.882 | 6.882 | 6.968 | 0.717 | 0.388 | 0.512 |
| 60 | Robinson and Ng (1986) | 10 | 4/4 | 0.320 | -0.320 | 0.658 | 0.402 | 0.165 | 0.297 |
| 61 | Robinson and Ng (1986) | 30 | 5/5 | 0.896 | -0.896 | 5.785 | 0.506 | 0.183 | 0.705 |
| 62 | Robinson and Ng (1986) | 50 | 3/3 | 1.051 | -1.051 | 17.236 | 0.180 | 2.128 | 0.776 |
| 63 | Eichholz et al. (2004) | 19.16 | 3/3 | 0.885 | -0.885 | 1.911 | 0.926 | 0.299 | 0.834 |
| 64 | Mohammadi and Richon (2011a) | 65 | 3/3 | 0.429 | 0.429 | 31.646 | 0.750 | 7.517 | 0.802 |
| 65 | Haghighi et al. (2009a) | 10 | 3/3 | 0.262 | -0.262 | 0.991 | 0.121 | 0.112 | 0.046 |
| 66 | Haghighi et al. (2009a) | 20 | 3/3 | 0.793 | -0.793 | 2.512 | 0.319 | 0.346 | 0.558 |
| 67 | Haghighi et al. (2009a) | 30 | 3/3 | 1.028 | -1.028 | 5.811 | 0.438 | 0.193 | 0.828 |
| 68 | Haghighi et al. (2009a) | 40 | 4/4 | 1.147 | -1.147 | 10.717 | 0.362 | 0.605 | 0.972 |
| 69 | Haghighi et al. (2009a) | 50 | 3/3 | 1.311 | -1.311 | 17.178 | 0.285 | 2.582 | 1.151 |
| 70 | Mohammadi and Richon (2010b) | 6.9 | 10/10 | 0.233 | 0.161 | 0.749 | 0.172 | 0.345 | 0.239 |
| 71 | Mohammadi and Richon (2010b) | 10 | 5/5 | 0.271 | -0.271 | 0.704 | 0.261 | 0.183 | 0.216 |
| 72 | Mohammadi and Richon (2010b) | 20 | 4/4 | 0.950 | -0.950 | 2.110 | 0.844 | 0.396 | 0.827 |
| 73 | Mohammadi and Richon (2010b) | 35 | 4/4 | 1.284 | -1.284 | 7.653 | 0.861 | 0.410 | 1.068 |
| 74 | Mohammadi and Richon (2010b) | 50 | 4/4 | 0.898 | -0.898 | 17.250 | 0.266 | 1.551 | 0.597 |
| 76 | Yasuda and Ohmura (2008) |  | 13/13 | 0.069 | -0.046 | 0.109 | 0.355 | 0.074 | 0.190 |

\* entered points differ from the SI count, so the commercial AADTs are not on identical points for this set.

## Findings

1. **Ice region not covered.** Below the ice point (I-H-V, 19 points) NeqSim's hydrate temperature follows the metastable liquid-water branch: AADT 6.44 K, bias +6.44 K, worst 19.3 K. The NeqSim hydrate guide states that the calculation is not a minimisation over ice and other solids. These points are kept in the dataset and reported separately; they are excluded from the liquid-water statistics.
2. **Use CPA for MEG.** SRK + PVTsim gives AADT 7.0 K on the MEG points (bias +7.0 K): classic SRK has no association term for MEG. The CPA setting should be the only one used for inhibited systems.
3. **Small cold bias that grows with pressure (methane + water, CPA).** NeqSim's temperature is slightly low above 5 MPa and the bias reaches about -0.6 K above 100 MPa:

   | Pressure (MPa) | Points | Bias (K) | AADT (K) |
   |---|---:|---:|---:|
   | <5 | 121 | -0.015 | 0.128 |
   | 5-10 | 173 | -0.142 | 0.220 |
   | 10-20 | 61 | -0.170 | 0.254 |
   | 20-50 | 44 | -0.142 | 0.195 |
   | 50-100 | 23 | -0.240 | 0.301 |
   | >100 | 8 | -0.568 | 0.568 |

4. **Suspect data point:** DyadinAladko1996, 287.0 K at 8 MPa, is -3.06 K from NeqSim while the other 5 points of the set average -0.49 K and other data sets at this pressure agree with NeqSim. Likely a measurement or transcription outlier: check against the paper.
5. **Liquid-water data sets where NeqSim CPA is furthest behind the better commercial tool:** Haghighi et al. (2009a) 50 wt% MEG (NeqSim 1.31 K vs 0.28 K); Mohammadi and Richon (2010b) 35 wt% MEG (NeqSim 1.28 K vs 0.41 K); Robinson and Ng (1986) 50 wt% MEG (NeqSim 1.05 K vs 0.18 K); Haghighi et al. (2009a) 30 wt% MEG (NeqSim 1.03 K vs 0.19 K); Haghighi et al. (2009a) 40 wt% MEG (NeqSim 1.15 K vs 0.36 K).

