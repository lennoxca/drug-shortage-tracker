import pandas as pd
import matplotlib.pyplot as plt

# Skip the disclaimer line. Text keeps the leading zeros in drug numbers.
df = pd.read_csv("data/shortage_report_export.csv", skiprows=1, dtype=str)

# Work out how many days each shortage lasted.
start = pd.to_datetime(df["Actual start date"], errors="coerce")
end = pd.to_datetime(df["Actual end date"], errors="coerce")
df["days"] = (end - start).dt.days

# Keep finished shortages with usable dates.
resolved = df[(df["Shortage status"] == "Resolved") & (df["days"] >= 0)]
print("All reports:", len(df))
print("Finished, with usable dates:", len(resolved))

# Fact 1: a typical shortage is much shorter than the average suggests.
print("\nAverage days:", round(resolved["days"].mean()))
print("Median days:", round(resolved["days"].median()))
print("Longer than a year:", f"{(resolved['days'] > 365).mean():.0%}")

# Fact 2: why shortages happen, and how long each kind lasts.
reasons = resolved.groupby("Reason")["days"].agg(reports="count", median_days="median")
reasons = reasons.sort_values("reports", ascending=False)
print("\n", reasons.head(5).to_string())

# Fact 3: many open reports have not been updated for a long time.
still_open = df[df["Shortage status"] == "Actual shortage"]
updated = pd.to_datetime(still_open["Date Updated"])
latest = pd.to_datetime(df["Date Updated"]).max()
old = (latest - updated).dt.days > 730
print("\nStill in shortage:", len(still_open))
print("Not updated in over 2 years:", old.sum(), f"({old.mean():.0%})")

# Chart: median length for the 5 most common reasons.
top = reasons.head(5).sort_values("median_days")
labels = top.index.str.rstrip(".").str.replace(" (Please describe in comments)", "", regex=False)
labels = labels.str.replace("Requirements related to complying with good manufacturing practices", "Meeting manufacturing standards")
fig, ax = plt.subplots(figsize=(9, 4))
bars = ax.barh(labels, top["median_days"], color="#257de0", height=0.6)
ax.bar_label(bars, fmt="%.0f days", padding=4)
ax.set_title("How long drug shortages in Canada usually last, by reason", loc="left")
ax.set_xlabel("Median days, finished shortages only")
ax.spines[["top", "right"]].set_visible(False)
ax.margins(x=0.15)
fig.text(0.01, 0.01, "Source: Health Product Shortages Canada", fontsize=8, color="gray")
fig.tight_layout(rect=(0, 0.03, 1, 1))
fig.savefig("reasons.png", dpi=200)
print("\nSaved chart to reasons.png")
