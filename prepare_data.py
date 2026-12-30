"""Clean the ILO and GASTAT files, join them, check them, export ai_exposure_clean.xlsx.

Run: python prepare_data.py
"""
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).parent
ILO_FILE = HERE / "Final_Scores_ISCO08_Gmyrek_et_al_2025.xlsx"
GASTAT_FILE = HERE / "gastat_q2_2026.xlsx"
DASHBOARD_FILE = HERE / "AI Exposure of Saudi Jobs Data.xlsx"  # only used to compare results
OUTPUT_FILE = HERE / "ai_exposure_clean.xlsx"

NOT_STATED = "Not stated"
CLERICAL = "Clerical support workers"

# Arabic name in GASTAT table 3-4 -> (ISCO major group, English name)
GROUPS = {
    "المديرون": (1, "Managers"),
    "الاختصاصيّون": (2, "Professionals"),
    "الفنيّون والاختصاصيّون المساعدون": (3, "Technicians and associate professionals"),
    "عاملو الدعم المكتبي": (4, CLERICAL),
    "عاملو الخدمات والمبيعات": (5, "Service and sales workers"),
    "العاملون المهرة في الزراعة والغابات ومزارع الأسماك":
        (6, "Skilled agricultural, forestry and fishery workers"),
    "عاملو الحرف ومن يرتبط بهم": (7, "Craft and related trades workers"),
    "مشغّلو المصانع والآلات وعاملو التجميع": (8, "Plant and machine operators, and assemblers"),
    "المهن الأولية": (9, "Elementary occupations"),
    "غير مبين": (None, NOT_STATED),  # no ISCO group, so no exposure score
}
NATIONALITY = {"السعوديين": "Saudi", "غير السعوديين": "Non-Saudi", "الإجمالي": "All"}
GENDER = {"الذكور": "Men", "الاناث": "Women", "الإجمالي": "Total"}


def check(ok, message):
    """Print a passed check, or stop the script with a clear error."""
    if not ok:
        sys.exit(f"CHECK FAILED: {message}")
    print(f"OK    {message}")


def load_occupations():
    """ILO file has one row per task. Keep one row per ISCO_08 occupation."""
    tasks = pd.read_excel(ILO_FILE, dtype={"ISCO_08": str})
    cols = ["ISCO_08", "Title", "label1d", "mean_score_2025", "potential25"]
    occ = tasks[cols].drop_duplicates()
    check(occ["ISCO_08"].is_unique, "each occupation has a single score and title")
    occ["isco_major"] = occ["ISCO_08"].str[0].astype(int)
    occ["major_group"] = occ["isco_major"].map({n: name for n, name in GROUPS.values() if n})
    occ = occ.rename(columns={"ISCO_08": "isco_code", "Title": "occupation",
                              "mean_score_2025": "exposure_score",
                              "potential25": "exposure_level"})
    occ = occ[["isco_code", "occupation", "isco_major", "major_group",
               "exposure_score", "exposure_level"]]
    # Highest score first; ties are ordered by ISCO code
    return occ.sort_values(["exposure_score", "isco_code"], ascending=[False, True],
                           ignore_index=True)


def load_workforce():
    """GASTAT table 3-4: two merged header rows -> one row per group, nationality, gender."""
    raw = pd.read_excel(GASTAT_FILE, sheet_name="3-4", header=None)
    top = raw.index[raw[1] == "السعوديين"][0]          # row with nationality names
    nationality = raw.loc[top].ffill()                  # fill the merged cells
    gender = raw.loc[top + 1]
    rows = []
    for _, r in raw.loc[top + 2:].iterrows():
        name = str(r[0]).strip()
        if name == "الإجمالي":                          # total row ends the table
            break
        if name not in GROUPS:
            sys.exit(f"CHECK FAILED: unknown occupation group in GASTAT sheet: {name}")
        number, english = GROUPS[name]
        for c in range(1, 10):
            rows.append([number, english, NATIONALITY[nationality[c]], GENDER[gender[c]],
                         float(r[c])])
    work = pd.DataFrame(rows, columns=["isco_major", "major_group", "nationality",
                                       "gender", "share_pct"])
    work["isco_major"] = work["isco_major"].astype("Int64")
    return work


def add_exposure(work, occ):
    """Join on ISCO major group. Group score = simple (unweighted) average of occupations."""
    avg = (occ.groupby("isco_major", as_index=False)["exposure_score"].mean()
              .rename(columns={"exposure_score": "group_exposure_score"})
              .astype({"isco_major": "Int64"}))
    return work.merge(avg, on="isco_major", how="left", validate="many_to_one")


def make_scenarios(work):
    """ASSUMPTIONS, not forecasts: clerical share x assumed percent affected."""
    cler = work[work["major_group"] == CLERICAL]
    parts = [cler[["nationality", "gender"]].assign(
                 clerical_jobs_affected_pct=p,
                 share_of_group_workers_pct=cler["share_pct"] * p / 100)
             for p in (10, 20, 30, 50)]
    return pd.concat(parts, ignore_index=True)


def run_checks(occ, work):
    check(len(occ) == 427, f"427 occupations (found {len(occ)})")
    check(len(work) == 90 and work["share_pct"].notna().all(),
          "10 occupation groups x 9 nationality/gender groups, no missing shares")
    for (nat, gen), total in work.groupby(["nationality", "gender"])["share_pct"].sum().items():
        check(abs(total - 100) < 0.1, f"shares sum to about 100: {nat} / {gen} ({total:.2f})")
    stated = work[work["major_group"] != NOT_STATED]
    check(stated["group_exposure_score"].notna().all(), "every stated group matched an ILO score")

    cler = work[work["major_group"] == CLERICAL].set_index(["nationality", "gender"])
    score = cler["group_exposure_score"].iloc[0]
    check(round(score, 2) == 0.54, f"clerical average score is 0.54 (found {score:.4f})")
    for gen, expected in (("Women", 20.8), ("Men", 10.4)):
        share = cler.loc[("Saudi", gen), "share_pct"]
        check(round(share, 1) == expected,
              f"clerical share, Saudi {gen.lower()}, is {expected} (found {share:.2f})")


def compare_with_dashboard(occ, work, scen):
    """Compare with the finished Power BI file (Q2 only). Allow for its rounding."""
    if not DASHBOARD_FILE.exists():
        print("SKIP  Power BI file not found, comparison not run")
        return
    d_occ = pd.read_excel(DASHBOARD_FILE, "Occupations", dtype={"ISCO Code": str})
    d_work = pd.read_excel(DASHBOARD_FILE, "Workforce")
    d_work = d_work[d_work["Quarter"] == "2026 Q2"]
    d_scen = pd.read_excel(DASHBOARD_FILE, "Scenarios")
    pct = d_scen["Clerical Jobs Affected"].astype(str).str.rstrip("%").astype(float)
    d_scen["pct"] = pct.where(pct > 1, pct * 100).round().astype(int)

    def compare(label, mine, theirs, left, right, value, their_value, tol):
        m = mine.merge(theirs, left_on=left, right_on=right, how="outer", indicator=True)
        same_rows = (m["_merge"] == "both").all()
        a, b = m[value], m[their_value]
        same_values = (((a - b).abs() <= tol + 1e-9) | (a.isna() & b.isna())).all()
        check(same_rows and same_values, f"matches Power BI file: {label} ({len(m)} rows)")

    keys, d_keys = ["major_group", "nationality", "gender"], ["Major Group", "Nationality", "Gender"]
    compare("occupation scores", occ, d_occ, "isco_code", "ISCO Code",
            "exposure_score", "AI Exposure Score", 0.005)
    compare("worker shares, Q2", work, d_work, keys, d_keys, "share_pct", "Share of Workers", 0.05)
    compare("group scores", work, d_work, keys, d_keys,
            "group_exposure_score", "Group Exposure Score", 0.005)
    compare("scenarios", scen, d_scen, ["clerical_jobs_affected_pct", "nationality", "gender"],
            ["pct", "Nationality", "Gender"], "share_of_group_workers_pct",
            "Share of All Workers", 0.05)


def main():
    occ = load_occupations()
    work = add_exposure(load_workforce(), occ)
    scen = make_scenarios(work)
    run_checks(occ, work)
    compare_with_dashboard(occ, work, scen)
    sources = pd.DataFrame({"source": [
        "Exposure scores: Gmyrek et al. (2025), ILO Working Paper 140, CC BY 4.0.",
        "Employed people by occupation: GASTAT, Labour Market Statistics Q2 2026, table 3-4.",
        "Scores measure what AI could do. They do not predict job losses.",
        "Scenarios are assumptions, not forecasts.",
    ]})
    with pd.ExcelWriter(OUTPUT_FILE) as xl:
        occ.to_excel(xl, sheet_name="Occupations", index=False)
        work.to_excel(xl, sheet_name="Workforce", index=False)
        scen.to_excel(xl, sheet_name="Scenarios", index=False)
        sources.to_excel(xl, sheet_name="Sources", index=False)
    print(f"Saved {OUTPUT_FILE.name}")


if __name__ == "__main__":
    main()
