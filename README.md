# Canadian Drug Shortage Tracker

When a drug runs short in Canada, how long does it last, and which drugs are most affected?

**[Open the interactive dashboard](https://public.tableau.com/app/profile/sheikh.zvinowanda/viz/CanadianDrugShortageTracker/Dashboard1)**

![Chance a shortage is still going, by reason](survival.png)

## Findings
- **Half of shortages end within about 58 days**, but around 9% last over a year.
- **The reason matters.** Shipping delays last a median of 35 days. Shortages tied to
  manufacturing standards last 84, and about 1 in 4 are still going after a year.
- **Old open reports matter.** 433 open shortages had not been updated in over two years.

## Method
- 27,000 public reports, cleaned to 22,708 shortages that began since March 2017.
- Each drug is counted once per start date, so package sizes are not counted twice.
- Kaplan-Meier survival analysis includes shortages that have not ended yet.
- An open report only proves a shortage lasted until its last update, so I count it up to that date.
  Assuming they all continue today raises the share lasting over a year from 9.3% to 11.1%.

## Limits
- Companies report the shortages, so dates and reasons may be incomplete.
- Drug classes with more products on the market can have more shortages.
- The dashboard medians cover finished shortages only, so they are slightly lower.

## Run it
1. Export the reports from https://healthproductshortages.ca/search and put
   `shortage_report_export.csv` in a folder called `data`.
2. Run:

```
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python explore.py
python survival.py
python prepare.py
```

Source: Health Product Shortages Canada, exported December 2026. This is not an official
version of the data and is not medical advice.

Built by Sheikh Lennox Zvinowanda EOF
ls -a
printf ".venv/\ndata/\n.DS_Store\n" > .gitignore
printf "pandas\nmatplotlib\nlifelines\n" > requirements.txt
cat > README.md <<'EOF'
# Canadian Drug Shortage Tracker

When a drug runs short in Canada, how long does it last, and which drugs are most affected?

**[Open the interactive dashboard](https://public.tableau.com/app/profile/sheikh.zvinowanda/viz/CanadianDrugShortageTracker/Dashboard1)**

![Chance a shortage is still going, by reason](survival.png)

## Findings
- **Half of shortages end within about 58 days**, but around 9% last over a year.
- **The reason matters.** Shipping delays last a median of 35 days. Shortages tied to
  manufacturing standards last 84, and about 1 in 4 are still going after a year.
- **Old open reports matter.** 433 open shortages had not been updated in over two years.

## Method
- 27,000 public reports, cleaned to 22,708 shortages that began since March 2017.
- Each drug is counted once per start date, so package sizes are not counted twice.
- Kaplan-Meier survival analysis includes shortages that have not ended yet.
- An open report only proves a shortage lasted until its last update, so I count it up to that date.
  Assuming they all continue today raises the share lasting over a year from 9.3% to 11.1%.

## Limits
- Companies report the shortages, so dates and reasons may be incomplete.
- Drug classes with more products on the market can have more shortages.
- The dashboard medians cover finished shortages only, so they are slightly lower.

## Run it
1. Export the reports from https://healthproductshortages.ca/search and put
   `shortage_report_export.csv` in a folder called `data`.
2. Run:

```
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python explore.py
python survival.py
python prepare.py
```

Source: Health Product Shortages Canada, exported December 2026. This is not an official
version of the data and is not medical advice.

Built by Sheikh Lennox Zvinowanda
