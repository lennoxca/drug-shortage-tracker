import pandas as pd

df = pd.read_csv("data/shortage_report_export.csv", skiprows=1, dtype=str)
start = pd.to_datetime(df["Actual start date"], errors="coerce")
end = pd.to_datetime(df["Actual end date"], errors="coerce")
updated = pd.to_datetime(df["Date Updated"])

reasons = {
    "Disruption of the manufacture of the drug.": "Manufacturing disruption",
    "Demand increase for the drug.": "Higher demand",
    "Delay in shipping of the drug.": "Shipping delay",
    "Requirements related to complying with good manufacturing practices.": "Manufacturing standards",
    "Shortage of an active ingredient.": "Active ingredient shortage",
    "Shortage of an inactive ingredient or component.": "Other ingredient shortage",
    "Other (Please describe in comments)": "Other",
}
clean = pd.DataFrame({
    "Drug number": df["Drug Identification Number"],
    "Brand": df["Brand name"],
    "Ingredients": df["Ingredients"],
    "Company": df["Company Name"].str.strip().str.title(),
    "Drug class": df["Anatomical Therapeutical Chemical (ATC) description"].fillna("Not listed").str.capitalize(),
    "Reason": df["Reason"].map(reasons),
    "Status": df["Shortage status"],
    "Start date": start,
    "End date": end,
    "Last updated": updated,
    "Days in shortage": (end - start).dt.days,
})
# Same rules as survival.py: real shortages since March 2017, one row per drug and start date.
today = updated.max()
clean = clean[clean["Status"].isin(["Resolved", "Actual shortage"])]
clean = clean[clean["Start date"].between("2017-03-14", today)]
clean = clean.sort_values("Status", kind="stable").drop_duplicates(["Drug number", "Start date"])
clean = clean[~(clean["Days in shortage"] < 0)]
clean.loc[clean["Status"] == "Actual shortage", ["End date", "Days in shortage"]] = None
clean["Status"] = clean["Status"].replace({"Actual shortage": "Still in shortage"})

clean.to_csv("data/shortages_clean.csv", index=False)
print("Saved", len(clean), "shortages to data/shortages_clean.csv")
