# Add methane hydrate equilibrium data (methane + water, methane + water + MEG)

## Description

Adds the repository's first gas hydrate data: 510 measured three-phase hydrate dissociation points in
`data/thermodynamics/hydrate/`, one row per point, each with its original reference and DOI.

The data sets are those indexed by Zhu et al. (2023), PCCP 25, 16807 (doi:10.1039/D3CP01465G), SI tables
S9 (methane) and S32 (methane + MEG). The SI gives the MultiFlash 7.0 and CSMGem error on every data set,
so the data double as a benchmark against those tools; `zhu2023-methane-datasets.csv` carries those
values and the status of all 76 data sets (66 entered, 10 excluded with a reason).

Benchmark that uses this data: https://github.com/equinor/neqsim/pull/5606. Discussion: https://github.com/equinor/neqsim/discussions/5610.

## Type of Change

- [x] New experimental data

## Changes Made

- `data/thermodynamics/hydrate/methane-water.csv`: 449 points, 51 data sets (Lw-H-V, 2.5-150 MPa, and I-H-V)
- `data/thermodynamics/hydrate/methane-water-MEG.csv`: 61 points, 15 data sets, 6.9-65 wt% MEG (five papers)
- `data/thermodynamics/hydrate/zhu2023-methane-datasets.csv`: index of all 76 data sets with status,
  exclusion reasons and the CaSH / MultiFlash 7.0 / CSMGem AADTs
- `data/thermodynamics/hydrate/README.md`: sources, column meanings, quality flags, known issues

## Data sources and quality

- 309 points transcribed from 39 original papers (publisher full text, open-access copies, author
  manuscripts and one Supporting Information file); each row records the table it came from. Values read
  from scanned pages were checked against the page image. Quality A (42), B (261), or C (6 points from
  Thakore and Holder 1987, which is internally inconsistent).
- 201 points from NIST SRD 156 (Clathrate Hydrate Physical Property Database), cited to the original paper.
  For 15 data sets (136 points) every value was checked against the paper (quality B); 12 data sets
  (65 points) come from conference papers, pre-1950 reports or SPE papers that could not be obtained and
  stay quality C.
- Units: K and bar (absolute), converted from MPa x 10 (one source in °C and 10P/MPa). MEG as mass
  fraction of the gas-free aqueous solution.
- 64 of the 66 entered data sets have exactly the points Zhu et al. used; the T/P ranges of every row
  were verified against the SI tables by script.
- Excluded data sets and why: Xiao et al. (2019) tabulates CSMHYD model output, not measurements; Clarke
  and Bishnoi (2001) and Ohmura et al. (2002) are kinetic or formation-experiment conditions, not equilibria; Guo et al. (1992) and Hu et al. (2017b) are duplicates in
  the SI; one methanol system is out of scope; three sources are unobtainable (details in the index).

## Testing

- [x] Data follows standard column format (common-columns.md), plus the hydrate-specific columns documented in the README
- [x] Reference information complete (AuthorYear + DOI; full citations in the index for sources without DOI)
- [x] No duplicates with existing data (no hydrate data in the repository yet; no duplicate rows within the files)
- [x] README added for the new property type
- Checks run locally: header, units and physical ranges, ice/liquid phase labels against temperature, DOI
  format, every point linked to an entered data set, point counts against the index, points inside the
  SI T/P ranges. 15 checks, all pass.
