"""Synthetic district-level education dataset (no real data), 120 districts.

python examples/make_sample_data.py -> examples/districts.csv
"""
import os
import numpy as np
import pandas as pd

rng = np.random.default_rng(7)
n = 120
region = rng.choice(["Urban", "Suburban", "Rural"], size=n, p=[.35, .35, .30])
tech_spend = rng.normal(310, 90, n).clip(60, 700)             # technology spend per student (USD)
teacher_ratio = rng.normal(15.5, 2.2, n).clip(9, 24)           # students per teacher
low_income_pct = rng.beta(2, 3, n) * 100                       # % economically disadvantaged
base = {"Urban": 0, "Suburban": 4, "Rural": -3}
math_score = (72 + 0.018 * tech_spend - 0.9 * (teacher_ratio - 15.5) - 0.12 * low_income_pct
              + np.array([base[r] for r in region]) + rng.normal(0, 4, n)).clip(40, 99)
one_to_one = np.where(tech_spend + rng.normal(0, 60, n) > 320, "Yes", "No")
df = pd.DataFrame({"district_id": [f"D{i:03d}" for i in range(1, n + 1)], "region": region,
                   "tech_spend_per_student": tech_spend.round(0), "student_teacher_ratio": teacher_ratio.round(1),
                   "low_income_pct": low_income_pct.round(1), "one_to_one_devices": one_to_one,
                   "math_score": math_score.round(1)})
out = os.path.join(os.path.dirname(__file__), "districts.csv")
df.to_csv(out, index=False)
print("written", out, df.shape)
