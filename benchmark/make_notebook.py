"""Generate the benchmark notebook (self-contained, so it can live in equinor/neqsim examples/notebooks).

Usage:  python benchmark/make_notebook.py  ->  benchmark/methane_hydrate_benchmark.ipynb
Then execute it with:  jupyter nbconvert --to notebook --execute --inplace benchmark/methane_hydrate_benchmark.ipynb
"""
from pathlib import Path

import nbformat as nbf

md, code = nbf.v4.new_markdown_cell, nbf.v4.new_code_cell
cells = [
    md("""# Methane hydrate benchmark: NeqSim against measured data, MultiFlash 7.0 and CSMGem

*Contributed by [@HaidarAlg](https://github.com/HaidarAlg).*

This notebook runs NeqSim's hydrate formation temperature on every measured methane + water and
methane + water + MEG point in the open hydrate dataset of
[neqsim-parameterfitting](https://github.com/equinor/neqsim-parameterfitting) (`data/thermodynamics/hydrate/`).
The data sets are those indexed by Zhu et al. (2023), *PCCP* 25, 16807
([doi:10.1039/D3CP01465G](https://doi.org/10.1039/D3CP01465G)), supporting information tables S9 and S32,
which also give the AADT of MultiFlash 7.0 (CPA-hydrates) and CSMGem (Ballard and Sloan) on each set.
Each point carries its original reference and DOI.

**Error metric.** AADT = mean |T_calc − T_exp| at the measured pressure; bias = mean (T_calc − T_exp).
Results are reported by type of system, and failures to converge are kept, not dropped."""),
    code("""import math, time
from importlib.metadata import version
from pathlib import Path
import numpy as np, pandas as pd, matplotlib.pyplot as plt
from neqsim import jneqsim

# Data: local checkout of neqsim-parameterfitting if present, otherwise GitHub.
LOCAL = [Path('../../project_kit/data/hydrate'), Path('../project_kit/data/hydrate'),
         Path('../../neqsim-parameterfitting/data/thermodynamics/hydrate')]
REMOTE = 'https://raw.githubusercontent.com/equinor/neqsim-parameterfitting/master/data/thermodynamics/hydrate/'
src = next((p for p in LOCAL if (p / 'methane-water.csv').exists()), None)
def read(name):
    return pd.read_csv(src / name if src else REMOTE + name)
print('data from', src or REMOTE, '| neqsim', version('neqsim'))"""),
    code("""points = pd.concat([read('methane-water.csv'), read('methane-water-MEG.csv')], ignore_index=True)
points['inhibitor_wt_frac'] = points['inhibitor_wt_frac'].fillna(0.0)
index = read('zhu2023-methane-datasets.csv')     # one row per data set, with the Zhu et al. AADTs
print(len(points), 'points;', index.status.value_counts().to_dict())
points.groupby(['phases', 'inhibitor_wt_frac']).size().rename('points').to_frame()"""),
    md("""## Model settings

* **cpa** (recommended for water and MEG): `SystemSrkCPAstatoil`, mixing rule 10, multiphase check, hydrate check;
  the CPA hydrate model (`ComponentHydrateGF`).
* **srk**: classic `SystemSrkEos` with the PVTsim hydrate parameters, for comparison.
* Feed: 5 mol methane per kg of aqueous solution (water + MEG at the measured mass fraction); results do not change
  for 1-20 mol/kg. `hydrateFormationTemperature()` at the measured pressure, started from the measured temperature."""),
    code("""MODELS = {'cpa': ('SystemSrkCPAstatoil', 10), 'srk': ('SystemSrkEos', 'classic')}
def hydrate_T(model, T, P_bar, meg=0.0):
    cls, rule = MODELS[model]
    s = getattr(jneqsim.thermo.system, cls)(float(T), float(P_bar))
    s.addComponent('methane', 5.0)
    s.addComponent('water', (1 - meg) / 0.01801528)
    if meg > 0:
        s.addComponent('MEG', meg / 0.06206784)
    s.setMixingRule(rule); s.setMultiPhaseCheck(True); s.setHydrateCheck(True)
    ops = jneqsim.thermodynamicoperations.ThermodynamicOperations(s)
    ops.hydrateFormationTemperature()
    return s.getTemperature(), bool(ops.getOperation().getDiagnostics().isConverged())

rows, t0 = [], time.time()
for model in MODELS:
    for p in points.itertuples():
        try:
            T, ok = hydrate_T(model, p.temperature_K, p.pressure_bar, p.inhibitor_wt_frac)
            status = 'ok' if ok and math.isfinite(T) else 'not converged'
        except Exception as e:          # record, never drop
            T, status = np.nan, f'exception: {e}'[:120]
        rows.append(dict(model=model, scope_id=p.scope_id, reference=p.reference, phases=p.phases,
                         meg=p.inhibitor_wt_frac, P_bar=p.pressure_bar, T_exp=p.temperature_K,
                         T_calc=T, dT=T - p.temperature_K, status=status))
res = pd.DataFrame(rows)
print(f'{len(res)} calculations in {time.time()-t0:.0f} s;', res.status.value_counts().to_dict())"""),
    md("## Results by system"),
    code("""def system(r):
    if r.phases == 'I-H-V': return 'methane + ice (I-H-V)'
    return f'methane + MEG {r.meg*100:.0f} wt%' if r.meg > 0 else 'methane + water (Lw-H-V)'
res['system'] = res.apply(system, axis=1)
ok = res[res.status == 'ok']
per_set = (ok.assign(absdT=ok.dT.abs()).groupby(['scope_id', 'model']).absdT.mean().unstack()
           .add_prefix('neqsim_').reset_index())
cmp = index[index.status == 'entered'].merge(per_set, on='scope_id')
cmp['same_points'] = cmp.n_entered == cmp.n_points

out = []
for (model, sysname), g in ok.groupby(['model', 'system'], sort=False):
    m = cmp[cmp.scope_id.isin(g.scope_id.unique()) & cmp.same_points]
    w = m.n_points
    avg = lambda c: np.average(m[c], weights=w) if len(m) else np.nan
    out.append(dict(model=model, system=sysname, points=len(g), AADT=g.dT.abs().mean(), bias=g.dT.mean(),
                    max_abs=g.dT.abs().max(), matched_points=int(w.sum()),
                    neqsim_matched=avg(f'neqsim_{model}'), multiflash=avg('aadt_multiflash_K'),
                    csmgem=avg('aadt_csmgem_K')))
summary = pd.DataFrame(out).round(3)
summary"""),
    md("""The *matched* columns use only data sets whose points are the same points Zhu et al. used (weighted by point
count), so NeqSim, MultiFlash 7.0 and CSMGem are compared on identical data."""),
    code("""fig, axes = plt.subplots(1, 2, figsize=(12, 4.3))
c = ok[(ok.model == 'cpa') & (ok.phases == 'Lw-H-V')]
for name, g in c.groupby('system'):
    axes[0].scatter(g.P_bar / 10, g.dT, s=12, label=f'{name} ({len(g)})')
axes[0].set_xscale('log'); axes[0].axhline(0, c='0.3', lw=.8)
axes[0].set_xlabel('Pressure (MPa)'); axes[0].set_ylabel('NeqSim CPA − measured (K)'); axes[0].legend(fontsize=7)
m = cmp[cmp.same_points]
lim = 1.1 * max(m[['neqsim_cpa', 'aadt_multiflash_K', 'aadt_csmgem_K']].max().max(), 1)
axes[1].plot([0, lim], [0, lim], c='0.5', lw=.8)
axes[1].scatter(m.aadt_multiflash_K, m.neqsim_cpa, s=18, label='vs MultiFlash 7.0')
axes[1].scatter(m.aadt_csmgem_K, m.neqsim_cpa, s=18, marker='^', label='vs CSMGem')
axes[1].set(xlim=(0, lim), ylim=(0, lim), xlabel='Commercial AADT (K), Zhu et al. 2023', ylabel='NeqSim CPA AADT (K)')
axes[1].legend(); plt.tight_layout()"""),
    md("## Per data set"),
    code("""cols = ['scope_id', 'reference', 'meg_wt_pct', 'n_points', 'n_entered', 'neqsim_cpa', 'neqsim_srk',
        'aadt_multiflash_K', 'aadt_csmgem_K', 'aadt_cash_K']
cmp[cols].round(3)"""),
    md("""## What the benchmark shows

* **Methane + water (liquid water).** On identical points NeqSim CPA (about 0.21 K) is better than
  MultiFlash 7.0 (0.24 K) and a little behind CSMGem (0.17 K). There is a small cold bias that grows with
  pressure (about −0.6 K above 100 MPa).
* **MEG.** NeqSim CPA under-predicts the hydrate temperature between 10 and 50 wt% MEG, by about 0.3 K at
  10 wt% and 0.9-1.3 K at 20-50 wt%, consistently across five papers, in line with the −0.94 K found on
  Semenov et al. (2023) in the NeqSim hydrate guide. Classic SRK + PVTsim is not usable with MEG.
* **Ice region.** Below 273 K NeqSim follows the metastable liquid-water branch (errors up to 19 K):
  ice-hydrate-vapour equilibrium is not modelled. These points are reported separately.

The index `zhu2023-methane-datasets.csv` lists every data set in scope, with the reason for each of the
ten that are excluded."""),
    code("""ice = ok[(ok.model == 'cpa') & (ok.phases == 'I-H-V')]
ice[['reference', 'T_exp', 'P_bar', 'T_calc', 'dT']].round(2)"""),
]
nb = nbf.v4.new_notebook(cells=cells, metadata={"kernelspec": {"name": "python3", "display_name": "Python 3",
                                                               "language": "python"}})
out = Path(__file__).with_name("methane_hydrate_benchmark.ipynb")
nbf.write(nb, out)
print("wrote", out)
