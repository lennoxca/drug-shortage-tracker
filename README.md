# Canadian Drug Shortage Tracker

**Sheikh Lennox Zvinowanda** · [Tableau dashboard](https://public.tableau.com/app/profile/sheikh.zvinowanda/viz/CanadianDrugShortageTracker/Dashboard1)

How long do reported shortages last, and which drugs have the most distinct
shortage episodes? The first question depends on how we handle reports that
are still open. The second depends on whether we count separate packages of
the same drug more than once.

## What the December 2026 export showed

The original analysis reported a median duration of **58 days**. The estimated
share still open after one year was **9.3%** when follow-up stopped at each
report's last update, versus **11.1%** when all open reports were assumed to
continue to the latest update in the export. That is a **1.8 percentage point**
difference.

The original analysis reported 35 days for shipping delays and 84 days for
shortages related to manufacturing standards. These are descriptive comparisons,
not evidence that the reason caused the difference.

![Original Kaplan–Meier estimates by reported reason](survival.png)

**Snapshot note:** The figures, chart and linked dashboard are from the earlier
analysis. The original export is not in Git. The updated scripts validate dates
before removing duplicates and use the same episodes for all outputs. Rerun the
original CSV to confirm the figures and refresh Tableau before treating them as
results of the revised method.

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
