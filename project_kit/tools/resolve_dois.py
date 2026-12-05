"""Look up the DOI (and licence, where Crossref records one) of every reference in the scope
tracker, using the Crossref REST API. Results are cached in tools/cache/crossref.json and written
to project_kit/references.csv for manual review: a match is only accepted automatically when the
title similarity is high and the year agrees.

Usage:  python resolve_dois.py
"""
import csv, json, re, time, urllib.parse, urllib.request
from difflib import SequenceMatcher
from pathlib import Path

KIT = Path(__file__).resolve().parents[1]
CACHE = KIT / "tools" / "cache" / "crossref.json"
UA = {"User-Agent": "neqsim-hydrate-benchmark/0.1 (scripted DOI lookup)"}


def title_of(citation):
    # "Authors, Title, Journal, year, vol, pages." -> the longest comma-chunk is usually the title
    parts = [p.strip() for p in re.split(r",\s+(?=[A-Z])", citation)]
    return max(parts[1:] or parts, key=len)


def query(citation):
    url = "https://api.crossref.org/works?rows=3&query.bibliographic=" + urllib.parse.quote(citation)
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
        return json.load(r)["message"]["items"]


def main():
    cache = json.loads(CACHE.read_text(encoding="utf-8")) if CACHE.exists() else {}
    rows = list(csv.DictReader(open(KIT / "scope_methane_and_MEG.csv", encoding="utf-8")))
    out, seen = [], set()
    for r in rows:
        cit = r["full_citation"].strip()
        key = r["ref_no"] or r["reference"]
        if not cit or key in seen:
            continue
        seen.add(key)
        if cit not in cache:
            cache[cit] = query(cit)
            time.sleep(1)
        year = re.search(r"\((\d{4})", r["reference"]) or re.search(r"(\d{4})", r["reference"])
        year = year.group(1) if year else ""
        best = None
        for it in cache[cit]:
            t = (it.get("title") or [""])[0]
            sim = SequenceMatcher(None, t.lower(), title_of(cit).lower()).ratio()
            y = str((it.get("issued", {}).get("date-parts") or [[None]])[0][0])
            lic = ";".join(l.get("URL", "") for l in it.get("license", []))
            cand = dict(doi=it.get("DOI", ""), crossref_title=t, crossref_year=y,
                        title_similarity=round(sim, 2), license=lic)
            if best is None or sim > best["title_similarity"]:
                best = cand
        best = best or dict(doi="", crossref_title="", crossref_year="", title_similarity=0, license="")
        best["accepted"] = best["title_similarity"] >= 0.8 and abs(int(best["crossref_year"] or 0) - int(year or 0)) <= 1
        out.append(dict(ref_no=r["ref_no"], reference=r["reference"], year=year, citation=cit, **best))
    CACHE.write_text(json.dumps(cache, indent=1), encoding="utf-8")
    with open(KIT / "references.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
    print(f"{sum(o['accepted'] for o in out)}/{len(out)} references matched with confidence")


if __name__ == "__main__":
    main()
