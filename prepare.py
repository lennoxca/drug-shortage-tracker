"""Build one episode table for Tableau, descriptive statistics and survival analysis."""
from pathlib import Path
import argparse
import csv
import pandas as pd

INPUT = Path("data/shortage_report_export.csv")
FIRST_DATE = pd.Timestamp("2017-03-14")
DIN = "Drug Identification Number"
STATUS = "Shortage status"
START = "Actual start date"
END = "Actual end date"
UPDATE = "Date Updated"
REASONS = {
    "Disruption of the manufacture of the drug.": "Manufacturing disruption",
    "Demand increase for the drug.": "Higher demand",
    "Delay in shipping of the drug.": "Shipping delay",
    "Requirements related to complying with good manufacturing practices.": "Manufacturing standards",
    "Shortage of an active ingredient.": "Active ingredient shortage",
    "Shortage of an inactive ingredient or component.": "Other ingredient shortage",
    "Other (Please describe in comments)": "Other",
}


def read_reports(path):
    # Some exports have a disclaimer above the column names. Never skip a real header.
    with Path(path).open(encoding="utf-8-sig", newline="") as file:
        rows = csv.reader(file)
        for index in range(6):
            if DIN in next(rows, []):
                break
        else:
            raise ValueError(f"Expected a {DIN} column in {path}")
    raw = pd.read_csv(path, skiprows=index, encoding="utf-8-sig", dtype="string")
    required = {DIN, STATUS, START, END, UPDATE, "Reason", "Brand name", "Ingredients",
                "Company Name", "Anatomical Therapeutical Chemical (ATC) description"}
    missing = required - set(raw.columns)
    if missing:
        raise ValueError("Missing columns: " + ", ".join(sorted(missing)))
    return raw


def dates(values):
    return pd.to_datetime(values, format="mixed", errors="coerce").dt.normalize()


def clean_reports(raw, as_of=None):
    """Validate first, then select one episode per DIN and start date."""
    updated = dates(raw[UPDATE])
    cutoff = pd.Timestamp(as_of).normalize() if as_of else updated.max()
    if pd.isna(cutoff):
        raise ValueError("Cannot determine the reporting date from Date Updated.")
    status = raw[STATUS].str.strip()
    resolved = status.eq("Resolved").fillna(False)
    reason = raw["Reason"].str.strip()
    data = pd.DataFrame({
        "Drug number": raw[DIN].str.strip(),
        "Brand": raw["Brand name"].str.strip(),
        "Ingredients": raw["Ingredients"],
        "Company": raw["Company Name"].str.strip(),
        "Drug class": raw["Anatomical Therapeutical Chemical (ATC) description"].fillna("Not listed"),
        "Reason": reason.map(REASONS).fillna(reason).fillna("Not listed"),
        "Status": status.replace({"Actual shortage": "Still in shortage"}),
        "Start date": dates(raw[START]),
        "End date": dates(raw[END]).where(resolved),
        "Last updated": updated,
        "Ended": resolved,
        "Reporting date": cutoff,
    })
    data["Observation end"] = data["End date"].where(resolved, updated)
    counts = {"Raw reports": len(data)}

    def keep(mask, label):
        nonlocal data
        before = len(data)
        data = data.loc[mask.reindex(data.index).fillna(False)].copy()
        counts[label] = before - len(data)

    keep(status.isin(["Resolved", "Actual shortage"]), "Other status")
    keep(data["Drug number"].notna() & data["Drug number"].ne(""), "Missing drug number")
    keep(data["Start date"].between(FIRST_DATE, cutoff), "Invalid or out-of-range start")
    keep(data["Last updated"].isna() | data["Last updated"].le(cutoff), "Updated after cutoff")
    keep(data["Observation end"].between(data["Start date"], cutoff), "Missing or invalid observation end")
    # A still-open package takes precedence. Use the latest valid observation for ties.
    order = ["Ended", "Observation end", "Last updated", "Reason", "Brand", "Company", "Ingredients", "Drug class"]
    data = data.sort_values(order, ascending=[True, False, False, True, True, True, True, True])
    before = len(data)
    data = data.drop_duplicates(["Drug number", "Start date"]).copy()
    counts["Duplicate episodes"] = before - len(data)
    counts["Included episodes"] = len(data)
    if data.empty:
        raise ValueError("No valid shortage episodes. Check the export and reporting date.")
    data["Observed days"] = (data["Observation end"] - data["Start date"]).dt.days
    data["Days in shortage"] = data["Observed days"].where(data["Ended"]).astype("Int64")
    return data.sort_values(["Drug number", "Start date"]).reset_index(drop=True), counts


def load_episodes(path=INPUT, as_of=None):
    return clean_reports(read_reports(path), as_of)


def arguments(description):
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument("--input", type=Path, default=INPUT)
    parser.add_argument("--as-of", help="Reporting cutoff (YYYY-MM-DD); defaults to latest valid update")
    parser.add_argument("--output", type=Path, default=Path("data"))
    return parser.parse_args()


if __name__ == "__main__":
    args = arguments(__doc__)
    clean, audit = load_episodes(args.input, args.as_of)
    args.output.mkdir(parents=True, exist_ok=True)
    clean.to_csv(args.output / "shortages_clean.csv", index=False)
    pd.Series(audit, name="Rows").to_csv(args.output / "cleaning_audit.csv", index_label="Step")
    print("Reporting date:", clean["Reporting date"].iat[0].date())
    for key, value in audit.items():
        print(f"{key}: {value:,}")
