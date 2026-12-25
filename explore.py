"""Count distinct shortage episodes by drug and summarize completed durations."""
import matplotlib.pyplot as plt
from prepare import arguments, load_episodes


def rank_drugs(data):
    """Count episodes, not package reports. Break ties by drug number."""
    grouped = data.groupby("Drug number", sort=True)
    ranking = grouped.agg(Episodes=("Start date", "size"), Resolved=("Ended", "sum"),
                           Brand=("Brand", "first"))
    ranking["Open"] = ranking["Episodes"] - ranking["Resolved"]
    ranking = ranking.reset_index().sort_values(["Episodes", "Drug number"], ascending=[False, True])
    ranking.insert(0, "Rank", ranking["Episodes"].rank(method="min", ascending=False).astype(int))
    return ranking.reset_index(drop=True)


def run(data, output):
    output.mkdir(parents=True, exist_ok=True)
    cutoff = data["Reporting date"].iat[0]
    ranking = rank_drugs(data)
    ranking["Reporting date"] = cutoff
    ranking.to_csv(output / "drug_ranking.csv", index=False)
    print(f"Reporting date: {cutoff.date()} | {len(data):,} distinct shortages")
    print("Most frequent shortages by drug number:")
    print(ranking.head(10).to_string(index=False))
    opened = data.loc[~data["Ended"]]
    stale = (cutoff - opened["Last updated"]).dt.days.gt(730)
    print(f"Open: {len(opened):,} | Last updated more than 730 days ago: {stale.sum():,}")
    finished = data.loc[data["Ended"]]
    if finished.empty:
        print("No resolved episodes; skipping the completed-duration chart.")
        return
    print(f"Resolved: {len(finished):,} | Median duration: {finished['Observed days'].median():g} days")
    by_reason = finished.groupby("Reason")["Observed days"].agg(episodes="size", median_days="median")
    top = by_reason.sort_values("episodes", ascending=False).head(5).sort_values("median_days")
    fig, ax = plt.subplots(figsize=(10, 4.5))
    bars = ax.barh(top.index, top["median_days"], color="#257de0", height=0.6)
    ax.bar_label(bars, fmt="%.0f days", padding=4)
    ax.set_title("Median duration for the five most common reasons", loc="left")
    ax.set_xlabel("Days · resolved shortages only")
    ax.spines[["top", "right"]].set_visible(False)
    ax.margins(x=0.2)
    fig.text(0.01, 0.01, f"Health Product Shortages Canada · reporting date {cutoff.date()}", fontsize=9)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    fig.savefig(output / "reasons.png", dpi=180)
    plt.close(fig)


if __name__ == "__main__":
    args = arguments(__doc__)
    run(load_episodes(args.input, args.as_of)[0], args.output)
