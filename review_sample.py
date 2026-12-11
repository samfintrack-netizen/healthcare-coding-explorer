import pandas as pd

flags = pd.read_csv("outputs/flag_list.csv")
feats = pd.read_csv("data_processed/bene_year_features.csv")

high = flags.nlargest(5, "score")
mid = flags[flags["score"] <= 50].sample(5, random_state=42)
sample_flagged = pd.concat([high, mid])

print("=== 10 FLAGGED CASES ===")
for _, r in sample_flagged.iterrows():
    print(f"{r['DESYNPUF_ID']} {int(r['year'])} score {int(r['score'])} ({r['rules']}): {r['reason']}")

key_f = set(zip(flags["DESYNPUF_ID"], flags["year"]))
compared = feats[feats["year"] > 2008]
unflagged = compared[~compared.apply(lambda r: (r["DESYNPUF_ID"], r["year"]) in key_f, axis=1)]
sample_unflagged = unflagged.sample(20, random_state=7)

print("\n=== 20 UNFLAGGED CASES ===")
for _, r in sample_unflagged.iterrows():
    print(f"{r['DESYNPUF_ID']} {int(r['year'])}: diag {int(r['diag_codes'])}, "
          f"chronic {int(r['chronic_count'])}, claims {int(r['claims'])}, "
          f"inpatient {int(r['has_inpatient'])}")
