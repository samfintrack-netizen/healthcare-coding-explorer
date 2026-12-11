import pandas as pd
import streamlit as st

st.set_page_config(page_title="Healthcare Coding Explorer", layout="wide")

TOTAL_CLAIMS = 4_741_335          # verified Week 1 total, Carrier Claims Sample 1
PERSON_YEARS_COMPARED = 227_292   # 2009-vs-2008 and 2010-vs-2009, from Week 2

RULE_TEXT = {
    "R1": "Diagnosis codes jump sharply in one year — up at least 15 codes and at least 50% over the year before (30 pts)",
    "R2": "At least 3 chronic conditions recorded in one year are missing the next year (25 pts)",
    "R3": "A person gains at least 3 new chronic conditions in one year with no hospital (inpatient) payment that year (25 pts)",
    "R4": "The same condition category is billed by at least 6 different doctors for one person in one year (20 pts)",
}


@st.cache_data
def load_flags():
    return pd.read_csv("outputs/flag_list.csv")


flags = load_flags()

st.title("Healthcare Coding Explorer")
st.write(
    "This app scans synthetic Medicare claims (CMS DE-SynPUF Sample 1) and flags "
    "person-years whose diagnosis coding changed in unusual ways. Each flag has an "
    "anomaly score (0-100) and a plain-English reason. **Flags are patterns worth a "
    "second look, not findings of incorrect coding.**"
)

n_flagged = len(flags)
pct_flagged = 100 * n_flagged / PERSON_YEARS_COMPARED

c1, c2, c3, c4 = st.columns(4)
c1.metric("Person-years flagged", f"{n_flagged:,}")
c2.metric("Person-years compared", f"{PERSON_YEARS_COMPARED:,}")
c3.metric("% flagged", f"{pct_flagged:.1f}%")
c4.metric("Claims scanned", f"{TOTAL_CLAIMS:,}")

st.subheader("How strong are the flags? (score distribution)")
score_counts = flags["score"].value_counts().sort_index()
st.bar_chart(score_counts)
st.caption("Higher score = more rules triggered at once. The highest score in this run is 80.")

st.subheader("Why were they flagged? (flags per rule)")
rule_counts = flags["rules"].str.split("; ").explode().value_counts()
for rule in ["R1", "R2", "R3", "R4"]:
    st.write(f"**{rule} — {rule_counts.get(rule, 0):,} flags:** {RULE_TEXT[rule]}")
st.bar_chart(rule_counts.reindex(["R1", "R2", "R3", "R4"]))
st.divider()
st.header("Flag list")
st.write(
    "Every flagged person-year, strongest first. "
    "Use the filters to narrow by score, rule, or year."
)

min_score = int(flags["score"].min())
max_score = int(flags["score"].max())

f1, f2, f3 = st.columns(3)
score_range = f1.slider("Score range", min_score, max_score, (min_score, max_score))
rule_pick = f2.multiselect("Rule", ["R1", "R2", "R3", "R4"], default=["R1", "R2", "R3", "R4"])
year_pick = f3.multiselect("Year", sorted(flags["year"].unique()), default=sorted(flags["year"].unique()))

view = flags[
    flags["score"].between(score_range[0], score_range[1])
    & flags["year"].isin(year_pick)
]
if rule_pick:
    view = view[view["rules"].str.contains("|".join(rule_pick))]

view = view.sort_values("score", ascending=False)

st.write(f"Showing {len(view):,} of {len(flags):,} flags")
st.dataframe(
    view[["DESYNPUF_ID", "year", "score", "rules", "reason"]],
    use_container_width=True,
    hide_index=True,
)
st.divider()
st.header("Beneficiary drill-down")
st.write(
    "Pick one person and see their 2008-2010 timeline, "
    "plus why they were flagged."
)

CHRONIC_NAMES = {
    "SP_ALZHDMTA": "Alzheimer's", "SP_CHF": "heart failure",
    "SP_CHRNKIDN": "chronic kidney disease", "SP_CNCR": "cancer",
    "SP_COPD": "COPD", "SP_DEPRESSN": "depression", "SP_DIABETES": "diabetes",
    "SP_ISCHMCHT": "ischemic heart disease", "SP_OSTEOPRS": "osteoporosis",
    "SP_RA_OA": "arthritis", "SP_STRKETIA": "stroke/TIA",
}


@st.cache_data
def load_features():
    return pd.read_csv("data_processed/bene_year_features.csv")


features = load_features()

top_id = flags.sort_values("score", ascending=False).iloc[0]["DESYNPUF_ID"]
bene_id = st.text_input("Beneficiary ID", value=top_id)

person = features[features["DESYNPUF_ID"] == bene_id].sort_values("year")
person_flags = flags[flags["DESYNPUF_ID"] == bene_id].sort_values("year")

if person.empty:
    st.warning("No rows found for that ID in the features table.")
else:
    timeline_cols = [c for c in ["year", "diag_codes", "chronic_count", "claims",
                                 "distinct_providers", "has_inpatient"]
                     if c in person.columns]
    st.dataframe(person[timeline_cols], use_container_width=True, hide_index=True)

    st.line_chart(person.set_index("year")[["diag_codes", "chronic_count"]])

    for _, row in person.iterrows():
        conditions = [name for code, name in CHRONIC_NAMES.items()
                      if row.get(code, 0) == 1]
        st.write(f"**{int(row['year'])}:** "
                 f"{', '.join(conditions) if conditions else 'no chronic conditions recorded'}")

    st.subheader("Why this person was flagged")
    if person_flags.empty:
        st.write("This person has no flagged years.")
    else:
        for _, f in person_flags.iterrows():
            st.write(f"**{int(f['year'])} — score {int(f['score'])} ({f['rules']}):** {f['reason']}")
st.divider()
st.header("Methodology")
st.write(
    "How this tool works, what it can say, and what it cannot. "
    "Everything here is synthetic — no real patients, no real claims."
)

st.subheader("Data")
st.write(
    "CMS DE-SynPUF Sample 1 — synthetic Medicare claims, 2008–2010. "
    "343,644 person-years (116,352 in 2008, 114,538 in 2009, 112,754 in 2010) "
    "and 4,741,335 carrier claims. Each person-year is compared with the same "
    "person's previous year, giving 227,292 compared person-years."
)

st.subheader("The rules")
for rule in ["R1", "R2", "R3", "R4"]:
    st.write(f"**{rule}:** {RULE_TEXT[rule]}")

st.subheader("The score")
st.write(
    "The score is the sum of the points for every rule that fired, from 0 to 100. "
    "In this run the highest score is 80 — no person-year triggered all four rules. "
    "About 30% of compared person-years (67,909) scored above zero."
)

st.subheader("What a flag is — and isn't")
st.write(
    "**A flag is a pattern worth a second look, not a finding that coding was wrong.** "
    "A reviewer still has to look at the person's timeline and decide. "
    "Thresholds were set from the data itself: the first pass flagged 64% of "
    "person-years, mostly because the synthetic chronic-condition flags flicker "
    "year to year, so the R2 and R3 thresholds were raised to 3 conditions."
)

st.subheader("Limitations")
st.write(
    "- Synthetic data only — patterns here may not match real claims.\n"
    "- 'No hospital payment' means the inpatient payment indicator is zero, "
    "not a count of hospital stays.\n"
    "- The provider count uses the first diagnosis code and the first "
    "physician on each claim.\n"
    "- Nothing here is clinical judgement — it is a triage aid for a human reviewer."
)
