"""python -m apa_stats data.csv --outcome score --predictors spend_per_student teacher_ratio --group region --out results.docx"""
import argparse
import sys

import pandas as pd

from .analysis import chi_square, compare_groups, correlations, describe, regression
from .report import Report


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="CSV -> APA 7 statistics tables in Word.")
    ap.add_argument("csv", help="input CSV (one row per case)")
    ap.add_argument("--out", default="results.docx")
    ap.add_argument("--variables", nargs="*", help="numeric variables for descriptives/correlations (default: all numeric)")
    ap.add_argument("--outcome", help="outcome variable for group comparison and regression")
    ap.add_argument("--group", help="grouping variable (2 levels -> t test, 3+ -> ANOVA)")
    ap.add_argument("--predictors", nargs="*", help="predictors for OLS regression")
    ap.add_argument("--chi", nargs=2, metavar=("VAR1", "VAR2"), help="two categorical variables for chi-square")
    ap.add_argument("--spearman", action="store_true", help="use Spearman instead of Pearson")
    ap.add_argument("--title", default="Results")
    a = ap.parse_args(argv)

    df = pd.read_csv(a.csv)
    rep = Report(a.title)
    rep.codebook(df)
    rep.section("Descriptive Statistics", describe(df, a.variables))
    rep.section("Correlations", correlations(df, a.variables, "spearman" if a.spearman else "pearson"))
    if a.outcome and a.group:
        rep.section("Group Comparison", compare_groups(df, a.outcome, a.group))
    if a.chi:
        rep.section("Chi-Square Test of Independence", chi_square(df, a.chi[0], a.chi[1]))
    if a.outcome and a.predictors:
        rep.section("Regression Analysis", regression(df, a.outcome, a.predictors))
    rep.save(a.out)
    print(f"written {a.out} ({rep.n_tables} tables)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
