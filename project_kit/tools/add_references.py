"""Attach the full citation for each dataset in zhu2023_dataset_index.csv, using the
numbered reference list of the supporting information.

Usage:  python add_references.py d3cp01465g1_suppl.pdf zhu2023_dataset_index.csv
"""
import csv, re, subprocess, sys


def ref_list(pdf):
    txt = subprocess.run(["pdftotext", "-layout", pdf, "-"], capture_output=True,
                         text=True, encoding="utf-8").stdout
    refs, cur = {}, None
    for line in txt.split("\n"):
        m = re.match(r"^\s{0,8}(\d{1,3})\s{2,}(\S.*)", line)
        if m and "," in m.group(2) and not re.search(r"\b(Lw|H-V|Tr|Te)\b", m.group(2)):
            n = int(m.group(1))
            if n not in refs:
                cur = n; refs[n] = m.group(2).strip()
                continue
            cur = None
        elif cur and line.strip() and not line.strip().startswith(("Table", "Reference")) \
                and len(line.strip()) > 3 and not re.search(r"\d+\.\d{2,}\s+\d", line):
            refs[cur] += " " + line.strip()
            if re.search(r"(\d{4}, \d+|\d+–\d+\.|DOI:\S+)\s*$", line.strip()):
                cur = None
        else:
            cur = None
    return refs


def main(pdf, csv_path):
    refs = ref_list(pdf)
    rows = list(csv.DictReader(open(csv_path, encoding="utf-8")))
    for r in rows:
        m = re.search(r"\((?:\d{4}[a-z]?|n\.d\.)\)\s*(\d{1,3})\b", r["reference_and_conditions"]) \
            or re.search(r"\d{4}[a-z]?\)?\s*(\d{1,3})\b", r["reference_and_conditions"])
        n = int(m.group(1)) if m else None
        r["ref_no"] = n or ""
        r["full_citation"] = refs.get(n, "") if n else ""
    with open(csv_path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    print(f"{sum(1 for r in rows if r['full_citation'])}/{len(rows)} datasets matched to a citation")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
