# apa-stats-pipeline

From a CSV to **APA 7 statistics tables in Word**, with a codebook and the result paragraphs written the way a thesis or paper reports them.

Made for dissertation and research clients who have a clean dataset and need the Results chapter done right: descriptive statistics, correlation matrix, group comparisons (independent-samples *t* test or one-way ANOVA with effect sizes), chi-square test of independence and multiple linear regression (B, SE, β, 95% CI, *t*, *p*), each as a properly formatted APA table plus a sentence that reports it.

```
pip install -r requirements.txt
python -m apa_stats data.csv --outcome math_score --group region \
    --predictors tech_spend_per_student student_teacher_ratio low_income_pct \
    --chi region one_to_one_devices --out results.docx
```

```
written results.docx (6 tables)
```

## What you get in the .docx

1. **Codebook**: variable, type, valid n, description, example values.
2. **Descriptive statistics**: n, M, SD, min, max, skewness, kurtosis.
3. **Correlation matrix** (Pearson or `--spearman`): lower triangle, APA stars, no leading zeros.
4. **Group comparison**: 2 groups → Welch *t* test with Cohen's *d*; 3+ groups → one-way ANOVA with η².
5. **Chi-square** crosstab with row percentages and Cramér's *V*.
6. **Regression** table: B, SE B, β, 95% CI, *t*, *p*, with R², adjusted R² and the model *F* in the note.

Every table follows APA 7: bold table number, italic title, horizontal rules only, *Note.* line, Times New Roman 12. Every analysis also produces a paragraph such as:

> A one-way ANOVA tested whether math_score differed across 3 levels of region. The effect was statistically significant, *F*(2, 117) = 17.22, *p* < .001, η² = .23.

> A multiple linear regression predicted math_score from tech_spend_per_student, student_teacher_ratio, low_income_pct. The model was statistically significant, *F*(3, 116) = 30.94, *p* < .001, R² = .44, adjusted R² = .43. Significant predictors: ...

See `examples/sample_results.docx` for a full report generated from the synthetic dataset.

## Use it from Python

```python
import pandas as pd
from apa_stats import describe, correlations, compare_groups, regression, Report

df = pd.read_csv("data.csv")
rep = Report("Results")
rep.codebook(df)
rep.section("Descriptive Statistics", describe(df))
rep.section("Correlations", correlations(df, ["score", "spend", "ratio"]))
rep.section("Group Comparison", compare_groups(df, "score", "region"))
rep.section("Regression", regression(df, "score", ["spend", "ratio"]))
rep.save("results.docx")
```

Each analysis function returns a dict with `table`, `columns`, `note`, `text` and `stats` (the raw numbers), so the tables can also go into Excel, LaTeX or a notebook.

## Sample data and tests

```
python examples/make_sample_data.py     # synthetic district-level education dataset, 120 rows (no real data)
python -m pytest -q                     # 3 tests
```

## Notes on method

- Welch's *t* test is used by default (does not assume equal variances); Cohen's *d* uses the pooled SD.
- Missing values are dropped listwise per analysis; the valid n is reported in each table.
- Regression is OLS via statsmodels; β are standardised coefficients from the z-scored model.
- Assumption checks (normality, homoscedasticity, multicollinearity) are easy to add on top of `stats`; ask if you need them in the report.

Python 3.10+. Dependencies: pandas, numpy, scipy, statsmodels, python-docx.

## License

MIT
