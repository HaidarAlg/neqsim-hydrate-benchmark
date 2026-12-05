"""Build the point-level hydrate data files and update the scope tracker.

Sources, in order of preference:
  1. Direct transcriptions from the original paper (data/sources/direct_transcriptions.csv),
     each row checked against the page image of the table it came from.
  2. NIST Standard Reference Database 156, Clathrate Hydrate Physical Property Database
     (https://gashydrates.nist.gov/), which tabulates the points of many of the original papers.
     These points are a secondary source: quality flag C until checked against the paper.

Every decision about a tracker row (which NIST data set it maps to, window filtering, exclusions,
what is still to collect) is written out in DECISIONS below, so the tracker can be regenerated.

Usage:  python build_dataset.py          (downloads the NIST JSON once into tools/cache/)
"""
import csv
import json
import urllib.request
from pathlib import Path

KIT = Path(__file__).resolve().parents[1]
CACHE = KIT / "tools" / "cache"
NIST_URL = "https://gashydrates.nist.gov/hydrate-browser/{}.json"
NIST_CITE = "NIST SRD 156 (Clathrate Hydrate Physical Property Database)"
HEADER = ["id", "temperature_K", "pressure_bar", "component_1", "component_2", "component_3",
          "inhibitor", "inhibitor_wt_frac", "phases", "reference", "doi", "scope_id",
          "uncertainty_T_K", "uncertainty_P_bar", "quality_flag", "notes"]

# ---------------------------------------------------------------------------------------------
# Rows the SI has but the PDF-parsed tracker missed (found by verify_scope_against_si.py).
NEW_ROWS = [
    dict(id="75", system="methane + water", source_table="S9", reference="Xiao et al. (2019)",
         ref_no="62.0", meg_wt_pct="", phases="Lw-H-V", Tmin_K="273.15", Tmax_K="303.15",
         Pmin_MPa="2.64", Pmax_MPa="65.81", n_points="7", zhu_train_or_test="Tr",
         aadt_cash_K="0.653", aadt_multiflash_K="0.586", aadt_csmgem_K="0.719"),
    dict(id="76", system="methane + water", source_table="S9", reference="Yasuda and Ohmura (2008)",
         ref_no="65.0", meg_wt_pct="", phases="Lw-H-V", Tmin_K="272.9", Tmax_K="274.7",
         Pmin_MPa="2.53", Pmax_MPa="3.016", n_points="13", zhu_train_or_test="Tr",
         aadt_cash_K="0.19", aadt_multiflash_K="0.355", aadt_csmgem_K="0.074"),
]

# Tracker corrections (parsing errors in the original tracker).
FIXES = {
    "31": dict(reference="Maekawa (2008a)", ref_no="38.0", notes="",
               full_citation="T. Maekawa, Equilibrium conditions for clathrate hydrates formed from "
               "methane and aqueous propanol solutions, Fluid Phase Equilibria, 2008, 267, 1-5."),
    "32": dict(reference="Marshall et al. (1964a)"),
    "49": dict(reference="Smelik and King (1997)"),
    "52": dict(reference="Svartas and Fadnes (1992), 0.57 wt% MeOH", ref_no="58.0", notes=""),
    "16": dict(phases="I-H-V"),  # 268.4-271.28 K: below the ice point; NIST records ice + hydrate + gas
}

# DOI and AuthorYear key for every reference we enter or cite. None = no DOI exists.
REFS = {
    "1": ("Adisasmito1991", "10.1021/je00001a020"), "2": ("Aghajanloo2020", "10.1016/j.jngse.2020.103549"),
    "3": ("BlancTournierLasserve1990", None), "4": ("Bottger2016", "10.1016/j.fluid.2015.03.041"),
    "5": ("Chen2009", "10.1016/S1004-9541(08)60256-6"), "6": ("ClarkeBishnoi2001", "10.1002/cjce.5450790122"),
    "7": ("deMenezes2020", "10.1016/j.fluid.2020.112590"), "8": ("deRoo1983", "10.1002/aic.690290420"),
    "9": ("DeatonFrost1946", None), "10": ("Deng1993", None),
    "11": ("DickensQuinbyHunt1994", "10.1029/94GL01858"), "12": ("DyadinAladko1996", None),
    "13": ("Galloway1970", "10.1021/i160034a008"), "14": ("Gayet2005", "10.1016/j.ces.2005.04.069"),
    "15": ("Guo1992", None), "16": ("Hachikubo2002", None), "17": ("Hu2017a", "10.1021/acs.jced.7b00292"),
    "18": ("Hu2017b", "10.1002/aic.15846"), "19": ("HutzEnglezos1996", "10.1016/0378-3812(95)02951-6"),
    "20": ("Jager2001", None), "21": ("JagerSloan2001", "10.1016/S0378-3812(01)00459-9"),
    "22": ("Javanmardi2012", "10.1021/je2013846"), "23": ("JhaveriRobinson1965", "10.1002/cjce.5450430207"),
    "24": ("Kamari2017", "10.1016/j.jct.2017.07.030"), "25": ("KharratDalmazzone2003", "10.1016/S0021-9614(03)00121-6"),
    "26": ("KobayashiKatz1949", "10.2118/949066-G"), "27": ("Komai1997", None),
    "28": ("Lafond2012", "10.1016/j.jct.2011.12.023"), "29": ("Lim2017", "10.1016/j.jct.2016.11.012"),
    "30": ("Maekawa2001", "10.2343/geochemj.35.59"), "31": ("Maekawa2008a", "10.1016/j.fluid.2008.02.006"),
    "32": ("Marshall1964", "10.1002/aic.690100214"), "33": ("McLeodCampbell1961", "10.2118/1566-G-PA"),
    "34": ("Mohammadi2003", "10.1021/je025608x"), "35": ("Mohammadi2005", "10.1002/aic.10526"),
    "36": ("Mu2018", "10.1016/j.jct.2017.08.018"), "37": ("Nakamura2003", "10.1016/S0009-2509(02)00518-3"),
    "38": ("Nakano1999", "10.1021/je980152y"), "39": ("NixdorfOellrich1997", "10.1016/S0378-3812(97)00141-6"),
    "40": ("Ohgaki1996", "10.1252/jcej.29.478"), "41": ("Ohmura2002", "10.1021/ef0200727"),
    "42": ("Pahlavanzadeh2020", "10.1021/acs.jced.9b01108"), "43": ("Roberts1940", None),
    "44": ("Saberi2018", "10.1016/j.fluid.2017.11.034"), "45": ("Sabil2014", "10.1021/je500453j"),
    "46": ("Sadeq2017", "10.1016/j.jngse.2016.12.025"), "47": ("Sami2013", "10.1016/j.jct.2013.05.050"),
    "48": ("ServioEnglezos2002", "10.1021/je0102255"), "49": ("SmelikKing1997", "10.2138/am-1997-1-211"),
    "50": ("Sun2018", "10.1016/j.fluid.2017.10.013"), "51": ("SvartasFadnes1992", None),
    "52": ("SvartasFadnes1992", None), "53": ("ThakoreHolder1987", "10.1021/ie00063a011"),
    "54": ("Verma1974", None), "55": ("Ward2015", "10.1021/je500657f"), "56": ("Xiao2019", "10.1002/ese3.569"),
    "57": ("Xu2017", "10.1016/j.jct.2016.09.004"), "58": ("Yang2001", "10.1016/S0378-3812(01)00456-3"),
    "59": ("YasudaOhmura2008", "10.1021/je800396v"), "60": ("RobinsonNg1986", "10.2118/86-04-01"),
    "61": ("RobinsonNg1986", "10.2118/86-04-01"), "62": ("RobinsonNg1986", "10.2118/86-04-01"),
    "63": ("Eichholz2004", "10.1021/je034179f"), "64": ("MohammadiRichon2011a", "10.1021/je2005038"),
    "65": ("Haghighi2009a", "10.1016/j.fluid.2008.10.006"), "66": ("Haghighi2009a", "10.1016/j.fluid.2008.10.006"),
    "67": ("Haghighi2009a", "10.1016/j.fluid.2008.10.006"), "68": ("Haghighi2009a", "10.1016/j.fluid.2008.10.006"),
    "69": ("Haghighi2009a", "10.1016/j.fluid.2008.10.006"), "70": ("MohammadiRichon2010b", "10.1021/ie901357m"),
    "71": ("MohammadiRichon2010b", "10.1021/ie901357m"), "72": ("MohammadiRichon2010b", "10.1021/ie901357m"),
    "73": ("MohammadiRichon2010b", "10.1021/ie901357m"), "74": ("MohammadiRichon2010b", "10.1021/ie901357m"),
    "75": ("Xiao2019", "10.1002/ese3.569"), "76": ("YasudaOhmura2008", "10.1021/je800396v"),
}

# NIST data sets per tracker row. window=True keeps only the points inside the SI row's T and P
# range (used where NIST holds more points than Zhu et al. used). note is copied to the tracker.
NIST = {
    "1": dict(dsets=[706]), "9": dict(dsets=[1006], note="NIST cites Deaton and Frost, USBM Monograph 8 "
              "(1946); the SI cites the Oil Gas J. summary by Frost and Deaton. Same 13 points."),
    "10": dict(dsets=[683]), "11": dict(dsets=[39]),
    "12": dict(dsets=[612], window=True, note="NIST holds 26 points to 1000 MPa; the 6 inside the SI "
               "range were entered (308.7 K in NIST vs Tmax 308.6 K in the SI)."),
    "13": dict(dsets=[1019]), "16": dict(dsets=[56], note="Ice-hydrate-vapour (NIST phases 1-I-G); "
               "tracker phase corrected from Lw-H-V. NIST holds a second 2-point run (data set 57) "
               "not used by Zhu et al."),
    "19": dict(dsets=[929]), "20": dict(dsets=[965]), "21": dict(dsets=[468]), "25": dict(dsets=[429]),
    "26": dict(dsets=[428], window=True, note="NIST holds 4 points to 77.5 MPa; the 2 inside the SI "
               "range were entered."),
    "27": dict(dsets=[580]),
    "32": dict(dsets=[387], window=True, note="NIST holds 20 points to 397 MPa; the 11 inside the SI "
               "range (to 110.8 MPa) were entered."),
    "33": dict(dsets=[209], note="NIST lists 10 points, one an exact repeat (285.7 K, 9.618 MPa); "
               "the repeat was dropped, leaving the 9 Zhu et al. used."),
    "34": dict(dsets=[277]),
    "35": dict(dsets=[263, 264]),
    "37": dict(dsets=[274]),
    "38": dict(dsets=[554], window=True, note="NIST holds 16 points to 493 MPa; the 3 inside the SI "
               "range were entered."),
    "39": dict(dsets=[569]), "41": dict(dsets=[983], note="NIST cites the conference version "
               "(4th ICGH, Yokohama 2002); the SI cites the Energy & Fuels paper."),
    "43": dict(dsets=[255], window=True, note="NIST holds 4 Lw-H-V points; the 3 inside the SI range "
               "were entered (273.2 K point left out)."),
    "48": dict(dsets=[287], note="Lw-H-V data set; NIST also holds Lw-H points from this paper."),
    "49": dict(dsets=[107]),
    "54": dict(dsets=[370], note="NIST holds 5 points (274.6-291.16 K); the SI reports 7 from 275.2 K. "
               "Two points missing and Tmin differs: check the conference paper."),
    "58": dict(dsets=[446]),
    "60": dict(dsets=[759]), "61": dict(dsets=[760]), "62": dict(dsets=[761]),
}

# NIST-derived data sets checked against the original paper (2026-12-05): every entered value appears in
# the paper (check_nist_against_pdf.py, plus the page image where the text layer missed a value).
VERIFIED = {
    "1": "Adisasmito et al. (1991), J. Chem. Eng. Data (ACS PDF)",
    "11": "Dickens and Quinby-Hunt (1994), Geophys. Res. Lett. (Wiley PDF)",
    "13": "Galloway et al. (1970), Ind. Eng. Chem. Fundam. (ACS PDF)",
    "19": "Hutz and Englezos (1996), Fluid Phase Equilib. (Elsevier PDF)",
    "20": "Jager (2001/2002) PhD thesis, Colorado School of Mines repository",
    "21": "Jager and Sloan (2001), Fluid Phase Equilib. (Elsevier PDF)",
    "25": "Kharrat and Dalmazzone (2003), J. Chem. Thermodyn. (Elsevier PDF)",
    "32": "Marshall et al. (1964), AIChE J., Table 1 in degF and psia (Wiley PDF, page image)",
    "34": "Mohammadi et al. (2003), J. Chem. Eng. Data (ACS PDF)",
    "37": "Nakamura et al. (2003), Chem. Eng. Sci. (Elsevier PDF)",
    "38": "Nakano et al. (1999), J. Chem. Eng. Data (ACS PDF)",
    "39": "Nixdorf and Oellrich (1997), Fluid Phase Equilib., Table 1 in degC and MPa (Elsevier PDF, page image)",
    "48": "Servio and Englezos (2002), J. Chem. Eng. Data (ACS PDF)",
    "49": "Smelik and King (1997), Am. Mineral. (De Gruyter PDF)",
    "58": "Yang et al. (2001), Fluid Phase Equilib. (Elsevier PDF)",
}

EXCLUDE = {
    "41": "not an equilibrium measurement: Ohmura et al. (2002, Energy & Fuels 16, 1141) report 275.0 K and "
          "3.7 MPa as the operating condition of their water-spray hydrate-formation experiments (chamber "
          "cooled to 275.0 K, methane delivered at 3.7 MPa), i.e. a driving force, not a dissociation point; "
          "all three models in Zhu et al. are about 1.6 K off.",
    "3": "unobtainable: Blanc and Tournier-Lasserve (1990), World Oil 211, 63 et seq., is a trade-magazine article "
         "with no DOI or online archive reachable through University of Nottingham access (checked 2026-12-05); "
         "not in NIST SRD 156.",
    "51": "unobtainable: Svartas and Fadnes (1992), ISOPE-I-92-087 (OnePetro), is sold per paper and not covered "
          "by University of Nottingham access (checked 2026-12-05); not in NIST SRD 156.",
    "56": "not experimental: Xiao et al. (2019), Section 3.1, state that the Table 1 temperature-pressure "
          "conditions were obtained by numerical simulation with the CSMHYD program (model output, not measurements).",
    "75": "not experimental: same Table 1 of Xiao et al. (2019), computed with the CSMHYD program (Section 3.1).",
    "6": "inconsistent: Clarke and Bishnoi (2001) is a decomposition-kinetics study. NIST SRD 156 shows "
         "three different pressures at each temperature (e.g. 3.317, 3.416 and 3.887 MPa at 275.15 K), "
         "i.e. driving-force conditions, not equilibrium points; all three models in Zhu et al. are "
         "~1 K off on this set.",
    "15": "duplicate: the SI row repeats the Adisasmito et al. (1991) statistics exactly (11 points, "
          "same ranges and AADTs). NIST SRD 156 records a single methane point for Guo et al. (1992) "
          "(273.43 K, 2.78 MPa), so the row cannot be a separate 11-point data set.",
    "18": "duplicate: Hu et al. (2017b, AIChE J. 63, 5111) is a correlation paper; its data tables collect "
          "literature studies and cite the Hu et al. measurements, and its SI row matches Hu et al. (2017a) in N, "
          "T range, Pmin and all three AADTs. The measurements are entered once, from 2017a (checked 2026-12-05).",
    "23": "unobtainable: Jhaveri and Robinson (1965) did not print their data; the paper's footnote states that "
          "Tables 1-4 were deposited with the National Depository of Unpublished Data (National Research Council, "
          "Ottawa), copies on request. The paper shows the methane points only in Figure 1.",
    "52": "outside scope: the system contains 0.57 wt% methanol (not methane + water or methane + MEG); "
          "belongs to a methanol extension.",
}

# What is still needed for the rows that are neither entered nor excluded.
TO_COLLECT = "Paywalled; not in NIST SRD 156 and no open-access copy found. Needs library access."
COLLECT_NOTES = {
    "8": "Wiley (AIChE J.): full text needs the Nottingham institutional sign-in on Wiley Online Library.",
    "18": "Wiley (AIChE J.): full text needs the Nottingham institutional sign-in; read it to confirm the duplicate.",
    "3": "World Oil 211 (1990) trade article; no DOI. Library or Sloan and Koh (2008) reprint.",
    "23": "Can. J. Chem. Eng. 43 (1965) 75; data also reprinted in Sloan and Koh (2008).",
    "31": "Fluid Phase Equilib. 267 (2008) 1-5: pure-water series of the propanol paper.",
    "46": "Green OA copy listed by OpenAlex (Curtin espace) but the repository refuses scripted "
          "download: open https://doi.org/10.1016/j.jngse.2016.12.025 or the Curtin record in a browser.",
    "51": "ISOPE 1992 proceedings vol. I, 614-619 (OnePetro); conference paper.",
    "53": "Ind. Eng. Chem. Res. 26 (1987) 462; data also reprinted in Sloan and Koh (2008).",
    "56": "CC BY 4.0 (Energy Sci. Eng.) but Wiley refuses scripted download: open "
          "https://doi.org/10.1002/ese3.569 in a browser and transcribe the table.",
    "75": "CC BY 4.0 (Energy Sci. Eng.) but Wiley refuses scripted download: open "
          "https://doi.org/10.1002/ese3.569 in a browser. Row was missing from the parsed tracker.",
}
PARTIAL = {}


def nist_json(name):
    path = CACHE / f"nist_{name}.json"
    if not path.exists():
        CACHE.mkdir(parents=True, exist_ok=True)
        req = urllib.request.Request(NIST_URL.format(name), headers={"User-Agent": "neqsim-hydrate-benchmark/0.1"})
        path.write_bytes(urllib.request.urlopen(req, timeout=300).read())
    return json.loads(path.read_text(encoding="utf-8"))


def in_window(T, P_MPa, row, tolT=0.15, tolP=0.005):
    return (float(row["Tmin_K"]) - tolT <= T <= float(row["Tmax_K"]) + tolT
            and float(row["Pmin_MPa"]) * (1 - tolP) <= P_MPa <= float(row["Pmax_MPa"]) * (1 + tolP))


def fmt(x, nd=6):
    return "" if x is None or x == "" else f"{float(x):.{nd}g}"


def main():
    rows = list(csv.DictReader(open(KIT / "data" / "sources" / "scope_methane_and_MEG.original.csv",
                                    encoding="utf-8")))
    cols = list(rows[0].keys())
    for extra in ("n_entered", "doi", "data_source"):
        if extra not in cols:
            cols.insert(cols.index("status"), extra)
    for nr in NEW_ROWS:
        base = next(r for r in rows if r["ref_no"] == nr["ref_no"])
        rows.append({**{c: "" for c in cols}, **nr, "full_citation": base["full_citation"]})
    for r in rows:
        r.update(FIXES.get(r["id"], {}))
        for extra in ("n_entered", "doi", "data_source"):
            r.setdefault(extra, "")

    dsets = {d["dsetid"]: d for d in nist_json("dataset_jsons")}
    points = {"methane-water.csv": [], "methane-water-MEG.csv": []}

    def add(row, T, P_MPa, phases, uT, uP_MPa, flag, ref, doi, note, meg=None):
        fname = "methane-water-MEG.csv" if meg else "methane-water.csv"
        points[fname].append(dict(
            temperature_K=fmt(T), pressure_bar=fmt(P_MPa * 10), component_1="methane",
            component_2="water", component_3="MEG" if meg else "", inhibitor="MEG" if meg else "",
            inhibitor_wt_frac=fmt(meg) if meg else "", phases=phases, reference=ref, doi=doi or "",
            scope_id=row["id"], uncertainty_T_K=fmt(uT), uncertainty_P_bar=fmt(None if uP_MPa is None else uP_MPa * 10),
            quality_flag=flag, notes=note))
        return fname

    direct = list(csv.DictReader(open(KIT / "data" / "sources" / "direct_transcriptions.csv", encoding="utf-8")))
    for r in rows:
        sid = r["id"]
        ref, doi = REFS[sid]
        r["doi"] = doi or ""
        n, fname, sources = 0, "", []
        if sid in EXCLUDE:  # excluded rows contribute no points
            r["n_entered"], r["data_source"] = "", ""
            r["status"], r["exclusion_reason"], r["data_file"] = "excluded", EXCLUDE[sid], ""
            continue
        mine = [d for d in direct if d["scope_id"] == sid]
        for d in mine:
            fname = add(r, float(d["temperature_K"]), float(d["pressure_MPa"]), d["phases"],
                        d["uncertainty_T_K"] or None, float(d["uncertainty_P_MPa"]) if d["uncertainty_P_MPa"] else None,
                        d["quality_flag"], ref, doi,
                        "; ".join(x for x in (f"Transcribed from {d['source_location']}", d["notes"]) if x),
                        meg=float(d["meg_wt_frac"]) if d.get("meg_wt_frac") else None)
            n += 1
        if mine:
            sources.append("original paper")
        if sid in NIST and not mine:
            spec = NIST[sid]
            seen = set()
            for ds in spec["dsets"]:
                d = dsets[ds]
                comp = {c["sname"]: c["value"] for c in d["GHTP"][0]["GHComposition"] if c.get("cmpvcode") == "WF"}
                meg = comp.get("ethylene glycol")
                for p in d["GHTP"]:
                    T, P = p["temperature"], p["pressure"] / 1000.0
                    if spec.get("window") and not in_window(T, P, r):
                        continue
                    if (T, P) in seen:
                        continue
                    seen.add((T, P))
                    uT = p["temp_uncert"]
                    uP = None if p["press_uncert"] is None else p["press_uncert"] / 1000.0
                    note = (f"Values from {NIST_CITE}, data set {ds}; not yet checked against the "
                            f"original paper (quality C until then)")
                    # NIST uncertainty fields are sometimes mis-scaled (e.g. 0.1 kPa at 100 MPa).
                    # Keep them only if plausible for a hydrate dissociation measurement.
                    if (uT is not None and not 0.001 <= uT <= 0.5) or \
                       (uP is not None and not 2e-4 <= uP / P <= 0.1):
                        note += (f"; NIST uncertainty fields (T {uT} K, P {p['press_uncert']} kPa) "
                                 f"look implausible and were not copied")
                        uT = uP = None
                    flag = "C"
                    if sid in VERIFIED:
                        flag = "B"
                        note = note.replace("not yet checked against the original paper (quality C until then)",
                                            f"checked against the original paper: {VERIFIED[sid]}")
                    fname = add(r, T, P, r["phases"], uT, uP, flag, ref, doi, note, meg=meg)
                    n += 1
            sources.append(f"NIST SRD 156 data set(s) {', '.join(map(str, spec['dsets']))}"
                           + (" (verified against the paper)" if sid in VERIFIED else ""))
            if spec.get("note"):
                r["notes"] = "; ".join(x for x in (r["notes"], spec["note"]) if x)
        r["n_entered"] = str(n) if n else ""
        r["data_source"] = "; ".join(sources)
        if sid in EXCLUDE:
            r["status"], r["exclusion_reason"], r["data_file"] = "excluded", EXCLUDE[sid], ""
        elif n:
            r["status"], r["exclusion_reason"], r["data_file"] = "entered", "", f"data/hydrate/{fname}"
            if sid in PARTIAL:
                r["notes"] = "; ".join(x for x in (r["notes"], f"PARTIAL ({n} of {r['n_points']}): {PARTIAL[sid]}") if x)
            elif n != int(r["n_points"]) and sid not in NIST:
                r["notes"] = "; ".join(x for x in (r["notes"], f"{n} of {r['n_points']} points entered") if x)
        else:
            r["status"], r["exclusion_reason"], r["data_file"] = "to collect", "", ""
            r["notes"] = "; ".join(x for x in (r["notes"], COLLECT_NOTES.get(sid, TO_COLLECT)) if x)

    for fname, pts in points.items():
        pts.sort(key=lambda p: (int(p["scope_id"]), float(p["inhibitor_wt_frac"] or 0), float(p["pressure_bar"])))
        with open(KIT / "data" / "hydrate" / fname, "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=HEADER)
            w.writeheader()
            for i, p in enumerate(pts, 1):
                w.writerow({"id": i, **p})
    with open(KIT / "scope_methane_and_MEG.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)

    from collections import Counter
    st = Counter(r["status"] for r in rows)
    print(f"tracker: {len(rows)} rows: " + ", ".join(f"{k} {v}" for k, v in st.items()))
    for fname, pts in points.items():
        print(f"{fname}: {len(pts)} points from {len({p['scope_id'] for p in pts})} data sets")


if __name__ == "__main__":
    main()
