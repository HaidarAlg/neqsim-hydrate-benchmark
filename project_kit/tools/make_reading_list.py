"""Write project_kit/TO_COLLECT.md: the papers still needed, grouped by paper, with DOI and point counts."""
from pathlib import Path

import pandas as pd

KIT = Path(__file__).resolve().parents[1]


def main():
    t = pd.read_csv(KIT / "scope_methane_and_MEG.csv")
    todo = t[t.status == "to collect"].copy()
    partial = t[(t.status == "entered") & (t.n_entered < t.n_points)]
    lines = ["# Papers still to collect", "",
             f"{len(todo)} data sets ({int(todo.n_points.sum())} points) need the original paper, and "
             f"{len(partial)} entered data sets are incomplete. Recent papers first.",
             "", "To enter a paper: add its points to `data/sources/direct_transcriptions.csv` (one row per "
             "point, with the table and page), then run `python tools/build_dataset.py`, "
             "`python tools/verify_scope_against_si.py` and the tests. Use quality flag A or B.", "",
             "| Tracker ids | Reference | DOI | MEG wt% | Points | T range (K) | P range (MPa) | Note |",
             "|---|---|---|---|---:|---|---|---|"]
    todo["year"] = todo.reference.str.extract(r"(\d{4})").astype(float)
    for (ref, doi), g in sorted(todo.groupby(["reference", todo.doi.fillna("")]),
                                key=lambda kv: -kv[1].year.max()):
        meg = ", ".join(f"{m:g}" for m in g.meg_wt_pct.dropna()) or ""
        link = f"[{doi}](https://doi.org/{doi})" if doi else "no DOI"
        note = g.notes.dropna().iloc[0] if g.notes.notna().any() else ""
        lines.append(f"| {', '.join(map(str, g.id))} | {ref} | {link} | {meg} | {int(g.n_points.sum())} | "
                     f"{g.Tmin_K.min():g}-{g.Tmax_K.max():g} | {g.Pmin_MPa.min():g}-{g.Pmax_MPa.max():g} | "
                     f"{note.replace('|', '/')} |")
    lines += ["", "## Incomplete data sets", "", "| Id | Reference | Entered / SI | Note |", "|---|---|---|---|"]
    for r in partial.itertuples():
        lines.append(f"| {r.id} | {r.reference} | {int(r.n_entered)} / {r.n_points} | {str(r.notes).replace('|', '/')} |")
    (KIT / "TO_COLLECT.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"{len(todo)} data sets to collect, {len(partial)} incomplete -> TO_COLLECT.md")


if __name__ == "__main__":
    main()
