# Canadian Drug Shortage Tracker

**Sheikh Lennox Zvinowanda** · [Tableau dashboard](https://public.tableau.com/app/profile/sheikh.zvinowanda/viz/CanadianDrugShortageTracker/Dashboard1)

How long do reported shortages last, and which drugs have the most distinct
shortage episodes? The first question depends on how we handle reports that
are still open. The second depends on whether we count separate packages of
the same drug more than once.

## Results for December 23, 2026

The [cleaning audit](results/cleaning_audit.csv) starts with 27,000 reports.
After validation and deduplication, there are **22,705 distinct episodes**:
21,314 resolved and 1,391 still open. Counting only resolved episodes gives
a median of 56 days. Including follow-up for open reports with Kaplan–Meier
gives a median of **58 days**.

| How open reports are handled | Median duration | Estimated share still open after a year |
| --- | ---: | ---: |
| Stop at each report's last update | 58 days | 9.4% |
| Assume each stayed open until December 23 | 60 days | 11.2% |

Of the open reports, 433 had not been updated in over two years. The second
row shows how much the result changes if those and all other open reports
are treated as current. It is a sensitivity check, not a forecast.

The [survival estimates](results/survival_summary.csv) show a median of
35 days for shipping delays and 84 days for manufacturing standards. These
are descriptive comparisons, not evidence of causation.

![Kaplan–Meier estimates by reported reason, December 23, 2026](survival.png)

The [ranking](results/top_10.csv) counts episodes rather than days. The top
three DINs were APO-LANSOPRAZOLE (37), VIADERM KC CRM (34) and APO NAPROXEN
TAB 500MG (31). The [resolved-only chart](reasons.png) answers a different
question: how long did the shortages with a known end date last?

**Tableau:** The linked workbook uses the earlier 22,708-row analysis and
has not been refreshed. Use the revised CSV below to update it. The source
export is not in Git. To verify that you have the same snapshot, compare
its SHA-256 with `3c60d4b27891c69fa904274378bc03f6bee8868c413c492a590fbfaa65766c27`.

## Reproduce the analysis

Export the reports from [Health Product Shortages Canada](https://healthproductshortages.ca/search)
and save the CSV as `data/shortage_report_export.csv`. Keep a copy of the
original export. The scripts accept a header with or without the disclaimer line.

From the repository root, using Python 3.12 on macOS:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
python -m pytest -q
python prepare.py
python explore.py
python survival.py
```

Each command uses the latest valid **Date Updated** in that file as the reporting
date, not the computer clock. Use the same `--as-of YYYY-MM-DD` on all three
commands to set a cutoff explicitly. A cutoff excludes rows updated later; it
cannot recover an earlier version of a report. Use the archived export for a
historical reproduction. All scripts accept `--input` and `--output` paths.

| Output in `data/` | What to check |
| --- | --- |
| `shortages_clean.csv` | One row per episode, with dates, status, observed days and reporting date. Use this file for Tableau. |
| `cleaning_audit.csv` | Exclusions by reason, duplicate count and final sample size. |
| `drug_ranking.csv` | Drug identification number, brand, rank, total distinct episodes, open and resolved counts. |
| `survival_summary.csv` | Median duration, estimated shares at 90 and 365 days, sample sizes and count at risk at day 365. |
| `survival.png`, `reasons.png` | Updated survival curves and resolved-only medians, when data are available. |

**Which drugs were most affected?** Read the first rows of `drug_ranking.csv` or
the top ten printed by `explore.py`. The metric is the number of distinct
shortage episodes per drug identification number (DIN). Equal counts share a
rank. Frequency is not a measure of patients affected or clinical severity.

## How the analysis works

1. Keep actual or resolved shortages starting on or after March 14, 2017.
   Reject missing drug numbers and unusable dates. A resolved report needs a
   valid end date. An open report needs a valid last update.
2. Group by DIN and actual start date. If a valid package is still open, use
   that status. For ties, use the latest valid observation. The audit records
   how many duplicates were removed.
3. A resolved shortage ends on its reported end date. An open shortage is
   right-censored at the last update: we know how long it was observed, but
   not when it ended. `Days in shortage` stays blank for open reports; `Observed
   days` includes both groups.
4. Estimate duration with Kaplan–Meier. Compare the main estimate with a
   scenario that extends every open report to the reporting date, and with
   resolved cases only. The summary leaves a value blank if the median was
   not reached or the requested day exceeds observed follow-up.
5. Compare four selected reported reasons using survival curves and a log-rank
   test. The overall estimates include other reasons too. The descriptive bar
   chart and Tableau duration medians use resolved cases only.

## Limitations

A stale report may not reflect current availability. If the likelihood of an
update depends on how long a shortage lasts, censoring can bias the estimate.
Different start dates can represent related supply disruptions. Categories with
more products can have more reports. This independent analysis is not an
official source of availability information or medical advice.
