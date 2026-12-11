# Healthcare Coding Explorer

A small tool that flags unusual diagnosis coding in synthetic Medicare claims — and explains every flag in plain English.

## The problem

Health plans review diagnosis coding to make sure the codes on a claim match the care a person actually received. When coding drifts — a condition that appears one year and vanishes the next, or a risk score that jumps with no hospital stay — it's worth a second look. Reviewers need to see *why* something was flagged, in seconds, without jargon.

## Who it's for

A coding reviewer or analyst triaging a population of claims. They open the dashboard, start with the highest scores, and read the reason on each flag before deciding whether to look closer.

## How it works

1. **Features** — `build_features.py` turns CMS DE-SynPUF Sample 1 (synthetic Medicare claims, 2008–2010) into a beneficiary-year table: 343,644 person-years, 4,741,335 carrier claims.
2. **Flags** — `score_flags.py` compares each person-year with the same person's previous year (227,292 compared person-years) and applies four rules.
3. **Dashboard** — `app.py` (Streamlit) shows an overview, a filterable flag list, a per-person drill-down, and a Methodology page.

## The four rules

| Rule | Points | Trigger |
|------|--------|---------|
| R1 | 30 | Diagnosis codes jump ≥15 and ≥50% year over year |
| R2 | 25 | ≥3 chronic conditions recorded last year are missing this year |
| R3 | 25 | ≥3 new chronic conditions with no hospital (inpatient) payment |
| R4 | 20 | Same condition category billed by ≥6 different providers in a year |

## What the score does and doesn't mean

The score (0–100) is the sum of the points for every rule that fired. In this run, 67,909 person-years (30%) scored above zero; the highest score is 80. **A flag is a pattern worth a second look — not a finding that coding was wrong.** A human reviewer still has to look at the person's timeline and decide.

Thresholds were set from the data: the first pass flagged 64% of person-years, mostly because the synthetic chronic-condition flags flicker year to year, so the R2 and R3 thresholds were raised to 3 conditions.

## Validation

Manual review of 10 flagged and 20 unflagged cases (Dec 11, 2026): all 10 flagged reasons matched their numbers, including two more score-80 cases; no unflagged case should have fired a rule. No threshold changes resulted.

## Data

CMS DE-SynPUF Sample 1 — fully synthetic, no real patients, no real claims.

## Run it locally

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install streamlit pandas
streamlit run app.py
## Live demo

https://healthcare-coding-explorer-kknespbvimautepubocknd.streamlit.app/
