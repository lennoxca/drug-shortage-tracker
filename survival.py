import pandas as pd
import matplotlib.pyplot as plt
from lifelines import KaplanMeierFitter
from lifelines.statistics import multivariate_logrank_test

df = pd.read_csv("data/shortage_report_export.csv", skiprows=1, dtype=str)
df["start"] = pd.to_datetime(df["Actual start date"], errors="coerce")
df["end"] = pd.to_datetime(df["Actual end date"], errors="coerce")
df["updated"] = pd.to_datetime(df["Date Updated"])
today = df["updated"].max()

# Keep shortages that really happened and started after reporting began in March 2017.
df = df[df["Shortage status"].isin(["Resolved", "Actual shortage"])]
df = df[(df["start"] >= "2017-03-14") & (df["start"] <= today)]
# Count each drug once per start date, even if several package sizes were reported.
# If any package is still short, keep that one.
df = df.sort_values("Shortage status", kind="stable").drop_duplicates(["Drug Identification Number", "start"])
df["ended"] = df["Shortage status"] == "Resolved"


def survival_table(last_seen):
    """Days in shortage. Open shortages count up to the last day we trust."""
    data = df.assign(days=(df["end"].where(df["ended"], last_seen) - df["start"]).dt.days)
    return data[data["days"] >= 0]


def median_and_year(data):
    km = KaplanMeierFitter().fit(data["days"], data["ended"])
    return km.median_survival_time_, km.predict(365)


# How much do the old, open reports matter? Try three ways of handling them.
stale = ~df["ended"] & ((today - df["updated"]).dt.days > 730)
choices = {
    "Finished shortages only": survival_table(df["updated"])[lambda d: d["ended"]],
    "Open until today": survival_table(today),
    "Open until last update": survival_table(df["updated"]),
}
print("Shortages:", len(df), "| still open:", (~df["ended"]).sum(), "| open and old:", stale.sum())
for name, data in choices.items():
    median, year = median_and_year(data)
    print(f"{name:<26} median {median:.0f} days, {year:.1%} last over a year")

# Main analysis: an open report only proves the shortage lasted until its last update.
data = choices["Open until last update"]
names = {
    "Disruption of the manufacture of the drug.": "Manufacturing disruption",
    "Demand increase for the drug.": "Higher demand",
    "Delay in shipping of the drug.": "Shipping delay",
    "Requirements related to complying with good manufacturing practices.": "Manufacturing standards",
}
data = data.assign(reason=data["Reason"].map(names)).dropna(subset=["reason"])
test = multivariate_logrank_test(data["days"], data["reason"], data["ended"])
print("\nDo the reasons differ? Log-rank p-value:", "< 0.001" if test.p_value < 0.001 else round(test.p_value, 3))

colors = {"Manufacturing disruption": "#257de0", "Higher demand": "#c98500",
          "Shipping delay": "#7a3fb0", "Manufacturing standards": "#d1495b"}
fig, ax = plt.subplots(figsize=(9, 5))
for name, color in colors.items():
    group = data[data["reason"] == name]
    km = KaplanMeierFitter().fit(group["days"], group["ended"], label=name)
    km.plot_survival_function(ax=ax, color=color, linewidth=2)
    print(f"{name:<26} {len(group):>6} shortages, median {km.median_survival_time_:.0f} days, "
          f"{km.predict(90):.0%} still short after 90 days, {km.predict(365):.0%} after a year")
ax.set_xlim(0, 365)
ax.set_ylim(0, 1)
ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0%}")
ax.set_title("Chance that a Canadian drug shortage is still going, by reason", loc="left")
ax.set_xlabel("Days since the shortage started")
ax.set_ylabel("Still in shortage")
ax.spines[["top", "right"]].set_visible(False)
ax.legend(frameon=False)
fig.text(0.01, 0.01, "Source: Health Product Shortages Canada", fontsize=8, color="gray")
fig.tight_layout(rect=(0, 0.03, 1, 1))
fig.savefig("survival.png", dpi=200)
print("\nSaved chart to survival.png")
