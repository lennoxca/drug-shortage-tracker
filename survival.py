"""Kaplan–Meier estimates for the shared shortage episodes and two sensitivity checks."""
import matplotlib.pyplot as plt
import pandas as pd
from lifelines import KaplanMeierFitter
from lifelines.statistics import multivariate_logrank_test
from prepare import arguments, load_episodes

COLORS = {"Manufacturing disruption": "#257de0", "Higher demand": "#b57700",
          "Shipping delay": "#7a3fb0", "Manufacturing standards": "#d1495b"}


def scenarios(data):
    extended = data.copy()
    open_mask = ~extended["Ended"]
    extended.loc[open_mask, "Observed days"] = (
        extended.loc[open_mask, "Reporting date"] - extended.loc[open_mask, "Start date"]).dt.days
    return {"Last update": data, "Reporting date": extended, "Resolved only": data[data["Ended"]]}


def estimate(data, name):
    km = KaplanMeierFitter().fit(data["Observed days"], data["Ended"], label=name)
    # Do not extrapolate a flat curve beyond the last observation.
    def at(day):
        return float(km.predict(day)) if data["Observed days"].max() >= day else None

    median = km.median_survival_time_
    return km, {"Group": name, "Reporting date": data["Reporting date"].iat[0],
                "Episodes": len(data), "Resolved": int(data["Ended"].sum()),
                "Median days": median if pd.notna(median) and median != float("inf") else None,
                "Still open at day 90": at(90), "Still open at day 365": at(365),
                "At risk at day 365": int(data["Observed days"].ge(365).sum())}


def run(data, output):
    output.mkdir(parents=True, exist_ok=True)
    results = []
    for name, subset in scenarios(data).items():
        if not subset.empty:
            results.append(estimate(subset, name)[1])
    groups = data.loc[data["Reason"].isin(COLORS)]
    fig, ax = plt.subplots(figsize=(9, 5))
    for name, color in COLORS.items():
        subset = groups.loc[groups["Reason"].eq(name)]
        if subset.empty:
            continue
        km, row = estimate(subset, name)
        results.append(row)
        km.plot_survival_function(ax=ax, color=color, linewidth=2, label=f"{name} (n={len(subset):,})")
    if groups["Reason"].nunique() > 1 and groups["Ended"].any():
        test = multivariate_logrank_test(groups["Observed days"], groups["Reason"], groups["Ended"])
        print(f"Log-rank test across displayed groups: p={test.p_value:.4g}")
    if not groups.empty:
        ax.set_xlim(0, min(365, max(1, groups["Observed days"].max())))
        ax.set_ylim(0, 1.02)
        ax.yaxis.set_major_formatter(lambda value, _: f"{value:.0%}")
        ax.set_title("Estimated share of shortages still open, by reported reason", loc="left")
        ax.set_xlabel("Days since the shortage started")
        ax.set_ylabel("Estimated share still open")
        ax.spines[["top", "right"]].set_visible(False)
        ax.legend(frameon=False)
        cutoff = data["Reporting date"].iat[0].date()
        fig.text(0.01, 0.01, f"Health Product Shortages Canada · reporting date {cutoff} · 95% confidence bands",
                 fontsize=9)
        fig.tight_layout(rect=(0, 0.04, 1, 1))
        fig.savefig(output / "survival.png", dpi=200)
    plt.close(fig)
    summary = pd.DataFrame(results)
    summary.to_csv(output / "survival_summary.csv", index=False)
    print(summary.to_string(index=False, na_rep="Not estimated"))


if __name__ == "__main__":
    args = arguments(__doc__)
    run(load_episodes(args.input, args.as_of)[0], args.output)
