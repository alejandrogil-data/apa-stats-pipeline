import os
import subprocess
import sys

import pandas as pd
from docx import Document

from apa_stats import chi_square, compare_groups, correlations, describe, regression, Report

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CSV = os.path.join(ROOT, "examples", "districts.csv")


def setup_module(module):
    subprocess.run([sys.executable, os.path.join(ROOT, "examples", "make_sample_data.py")], check=True)


def _df():
    return pd.read_csv(CSV)


def test_describe_and_correlations():
    d = describe(_df(), ["math_score", "tech_spend_per_student"])
    assert d["columns"][0] == "Variable" and len(d["table"]) == 2
    c = correlations(_df(), ["math_score", "tech_spend_per_student", "low_income_pct"])
    assert c["table"][1][1].startswith((".", "-."))        # APA: no leading zero
    assert ("low_income_pct", "math_score") in c["stats"]


def test_group_tests_and_regression():
    t = compare_groups(_df(), "math_score", "one_to_one_devices")
    assert t["stats"]["test"] == "t" and "Cohen's d" in t["text"]
    a = compare_groups(_df(), "math_score", "region")
    assert a["stats"]["test"] == "anova" and "η²" in a["text"]
    x = chi_square(_df(), "region", "one_to_one_devices")
    assert "χ²" in x["text"]
    r = regression(_df(), "math_score", ["tech_spend_per_student", "student_teacher_ratio", "low_income_pct"])
    assert 0 < r["stats"]["r2"] < 1 and r["stats"]["p"]["low_income_pct"] < .05
    assert r["columns"] == ["Predictor", "B", "SE B", "β", "95% CI for B", "t", "p"]


def test_word_report(tmp_path):
    out = tmp_path / "results.docx"
    rep = Report("Results")
    rep.codebook(_df())
    rep.section("Descriptive Statistics", describe(_df()))
    rep.section("Regression", regression(_df(), "math_score", ["tech_spend_per_student", "low_income_pct"]))
    rep.save(str(out))
    doc = Document(str(out))
    texts = [p.text for p in doc.paragraphs]
    assert "Table 1" in texts and "Table 3" in texts
    assert any(t.startswith("Note. ") for t in texts)
    assert len(doc.tables) == 3
