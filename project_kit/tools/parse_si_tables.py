"""Parse the dataset tables (Section 3) of the Zhu et al. (2023) supporting information
into a CSV index: one row per published dataset, with the error each model got on it.

Usage:  python parse_si_tables.py d3cp01465g1_suppl.pdf zhu2023_dataset_index.csv
Requires: pdftotext (poppler) on PATH.
"""
import csv, re, subprocess, sys

PHASE = re.compile(r"^(?=[A-Za-z\-\*]*H)[ILVHwC\-\*]+$|^(?=.*H)[A-Za-z]*-[A-Za-z\-\*]+$")
NUM = re.compile(r"^-?\d+(\.\d+)?$")


def main(pdf, out):
    txt = subprocess.run(["pdftotext", "-layout", pdf, "-"], capture_output=True,
                         text=True, encoding="utf-8").stdout
    start = txt.index("3. Hydrate Equilibrium Database Tables\n\nThis section")
    lines = txt[start:].split("\n")
    rows, table, system, header, pending = [], "", "", [], ""
    for raw in lines:
        line = raw.strip()
        m = re.match(r"^Table (S\d+):\s*(.*)", line)
        if m:
            table, system, pending = m.group(1), m.group(2), ""
            continue
        if re.match(r"^\d+(\.\d+)+\.\s", line):          # section heading
            pending = ""
            continue
        if line.startswith("Reference "):
            header = line.split()
            pending = ""
            continue
        if not table or not line:
            pending = ""
            continue
        toks = line.split()
        pi = next((i for i, t in enumerate(toks) if PHASE.match(t) and i > 0), None)
        tail = toks[pi + 1:] if pi is not None else []
        nums = [t for t in tail if NUM.match(t)]
        if pi is None or len(nums) < 6:
            # continuation of a long reference, or text
            if pi is None and not any(NUM.match(t) for t in toks[-3:]):
                pending = (pending + " " + line).strip() if len(line) < 80 else ""
            continue
        dtype = tail[-1] if tail[-1] in ("Tr", "Te") else ""
        body = tail[:-1] if dtype else tail
        structure = body[0] if body and body[0].lower().startswith("s") and not NUM.match(body[0]) else ""
        vals = [float(t) for t in body if NUM.match(t)]
        has_x = "𝑥1,𝑚𝑖𝑛" in " ".join(header) or "𝑥1+𝑚𝑖𝑛" in " ".join(header)
        rec = {"table": table, "system": system[:140], "reference_and_conditions":
               (pending + " " + " ".join(toks[:pi])).strip(), "phases": toks[pi],
               "structure": structure}
        try:
            k = 0
            rec.update(aadt_cash_K=vals[0], aadt_multiflash_K=vals[1], aadt_csmgem_or_bs_K=vals[2],
                       Tmin_K=vals[3], Tmax_K=vals[4], Pmin_MPa=vals[5], Pmax_MPa=vals[6])
            k = 7
            if has_x and len(vals) >= 10:
                rec.update(x1_min=vals[7], x1_max=vals[8]); k = 9
            rec["n_points"] = int(vals[k]) if k < len(vals) else ""
        except IndexError:
            continue
        rec["train_or_test"] = dtype
        rows.append(rec)
        pending = ""
    cols = ["table", "system", "reference_and_conditions", "phases", "structure", "aadt_cash_K",
            "aadt_multiflash_K", "aadt_csmgem_or_bs_K", "Tmin_K", "Tmax_K", "Pmin_MPa",
            "Pmax_MPa", "x1_min", "x1_max", "n_points", "train_or_test"]
    with open(out, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=cols); w.writeheader(); w.writerows(rows)
    n = sum(r["n_points"] for r in rows if isinstance(r["n_points"], int))
    print(f"{len(rows)} datasets, {n} points -> {out}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
