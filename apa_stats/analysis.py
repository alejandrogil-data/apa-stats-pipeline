"""Statistics. Every function returns a dict with:
  table   : list of rows (list of cells) ready for an APA table
  columns : header labels
  note    : APA-style table note
  text    : one paragraph reporting the result in APA 7 wording
  stats   : raw numbers, for tests and further use
"""

from __future__ import annotations

import math

import numpy as np
import pandas as pd
from scipy import stats

try:
    import statsmodels.api as sm
    import statsmodels.formula.api as smf
except ImportError:  # regression needs statsmodels
    sm = smf = None


def _p(p: float) -> str:
    """APA p-value formatting."""
    if p < .001:
        return "< .001"
    return f"= {p:.3f}".replace("0.", ".")


def _f(x: float, nd: int = 2) -> str:
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return "—"
    return f"{x:.{nd}f}"


def _r(x: float) -> str:
    """Correlations and other bounded stats: no leading zero (APA)."""
    s = f"{x:.2f}"
    return s.replace("0.", ".").replace("-0.", "-.")


def describe(df: pd.DataFrame, variables: list[str] | None = None) -> dict:
    cols = variables or [c for c in df.columns if pd.api.types.is_numeric_dtype(df[c])]
    rows = []
    for c in cols:
        s = pd.to_numeric(df[c], errors="coerce").dropna()
        rows.append([c, int(s.count()), _f(s.mean()), _f(s.std(ddof=1)), _f(s.min()), _f(s.max()),
                     _f(s.skew()), _f(s.kurt())])
    text = ("Table {n} presents descriptive statistics for the study variables (n = "
            f"{int(df.shape[0])}). " + "; ".join(
                f"{r[0]} had a mean of {r[2]} (SD = {r[3]})" for r in rows[:4]) + ".")
    return {"title": "Descriptive Statistics for Study Variables",
            "columns": ["Variable", "n", "M", "SD", "Min", "Max", "Skewness", "Kurtosis"],
            "table": rows, "note": "M = mean; SD = standard deviation.", "text": text,
            "stats": {r[0]: {"n": r[1], "mean": float(r[2]), "sd": float(r[3])} for r in rows}}


def correlations(df: pd.DataFrame, variables: list[str] | None = None, method: str = "pearson") -> dict:
    cols = variables or [c for c in df.columns if pd.api.types.is_numeric_dtype(df[c])]
    data = df[cols].apply(pd.to_numeric, errors="coerce")
    n = len(cols)
    cells = [["—"] * n for _ in range(n)]
    pvals = {}
    for i in range(n):
        for j in range(n):
            if i == j:
                cells[i][j] = "—"
            elif j < i:
                x, y = data.iloc[:, i], data.iloc[:, j]
                mask = x.notna() & y.notna()
                if method == "spearman":
                    r, p = stats.spearmanr(x[mask], y[mask])
                else:
                    r, p = stats.pearsonr(x[mask], y[mask])
                star = "***" if p < .001 else "**" if p < .01 else "*" if p < .05 else ""
                cells[i][j] = _r(r) + star
                pvals[(cols[i], cols[j])] = (float(r), float(p))
            else:
                cells[i][j] = ""
    rows = [[f"{k + 1}. {c}"] + cells[k] for k, c in enumerate(cols)]
    sig = [(a, b, r, p) for (a, b), (r, p) in pvals.items() if p < .05]
    sig.sort(key=lambda t: -abs(t[2]))
    if sig:
        a, b, r, p = sig[0]
        text = (f"{'Pearson' if method == 'pearson' else 'Spearman'} correlations are shown in Table {{n}}. "
                f"The strongest association was between {a} and {b}, r = {_r(r)}, p {_p(p)}. "
                f"{len(sig)} of {len(pvals)} correlations were statistically significant at the .05 level.")
    else:
        text = "None of the correlations reached statistical significance at the .05 level (Table {n})."
    return {"title": f"{'Pearson' if method == 'pearson' else 'Spearman'} Correlations Among Study Variables",
            "columns": ["Variable"] + [str(k + 1) for k in range(n)], "table": rows,
            "note": "*p < .05. **p < .01. ***p < .001.", "text": text, "stats": pvals}


def compare_groups(df: pd.DataFrame, outcome: str, group: str) -> dict:
    """Independent-samples t test (2 groups, Welch) or one-way ANOVA (3+ groups), with effect size."""
    d = df[[outcome, group]].dropna()
    d[outcome] = pd.to_numeric(d[outcome], errors="coerce")
    d = d.dropna()
    levels = list(d[group].astype(str).unique())
    samples = [d.loc[d[group].astype(str) == lv, outcome].values for lv in levels]
    rows = [[lv, len(s), _f(np.mean(s)), _f(np.std(s, ddof=1))] for lv, s in zip(levels, samples)]
    if len(levels) == 2:
        t, p = stats.ttest_ind(samples[0], samples[1], equal_var=False)
        n1, n2 = len(samples[0]), len(samples[1])
        sp = math.sqrt(((n1 - 1) * np.var(samples[0], ddof=1) + (n2 - 1) * np.var(samples[1], ddof=1)) / (n1 + n2 - 2))
        dcohen = (np.mean(samples[0]) - np.mean(samples[1])) / sp if sp else float("nan")
        # Welch df
        v1, v2 = np.var(samples[0], ddof=1) / n1, np.var(samples[1], ddof=1) / n2
        dfw = (v1 + v2) ** 2 / (v1 ** 2 / (n1 - 1) + v2 ** 2 / (n2 - 1))
        text = (f"An independent-samples t test (Welch) compared {outcome} between {levels[0]} "
                f"(M = {rows[0][2]}, SD = {rows[0][3]}) and {levels[1]} (M = {rows[1][2]}, SD = {rows[1][3]}). "
                f"The difference was {'statistically significant' if p < .05 else 'not statistically significant'}, "
                f"t({dfw:.1f}) = {t:.2f}, p {_p(p)}, Cohen's d = {_r(dcohen)}.")
        stat = {"test": "t", "t": float(t), "df": float(dfw), "p": float(p), "d": float(dcohen)}
        title = f"Comparison of {outcome} by {group} (Independent-Samples t Test)"
        note = f"t({dfw:.1f}) = {t:.2f}, p {_p(p)}, d = {_r(dcohen)}. Welch correction applied."
    else:
        F, p = stats.f_oneway(*samples)
        grand = d[outcome].mean()
        ss_between = sum(len(s) * (np.mean(s) - grand) ** 2 for s in samples)
        ss_total = ((d[outcome] - grand) ** 2).sum()
        eta2 = ss_between / ss_total if ss_total else float("nan")
        df1, df2 = len(levels) - 1, len(d) - len(levels)
        text = (f"A one-way ANOVA tested whether {outcome} differed across {len(levels)} levels of {group}. "
                f"The effect was {'statistically significant' if p < .05 else 'not statistically significant'}, "
                f"F({df1}, {df2}) = {F:.2f}, p {_p(p)}, η² = {_r(eta2)}.")
        stat = {"test": "anova", "F": float(F), "df1": df1, "df2": df2, "p": float(p), "eta2": float(eta2)}
        title = f"Comparison of {outcome} by {group} (One-Way ANOVA)"
        note = f"F({df1}, {df2}) = {F:.2f}, p {_p(p)}, η² = {_r(eta2)}."
    return {"title": title, "columns": [group, "n", "M", "SD"], "table": rows, "note": note,
            "text": text, "stats": stat}


def chi_square(df: pd.DataFrame, var1: str, var2: str) -> dict:
    ct = pd.crosstab(df[var1].astype(str), df[var2].astype(str))
    chi2, p, dof, _ = stats.chi2_contingency(ct)
    n = ct.values.sum()
    k = min(ct.shape) - 1
    v = math.sqrt(chi2 / (n * k)) if k else float("nan")
    rows = [[idx] + [f"{int(ct.loc[idx, c])} ({ct.loc[idx, c] / ct.loc[idx].sum() * 100:.1f}%)" for c in ct.columns]
            for idx in ct.index]
    text = (f"A chi-square test of independence examined the relation between {var1} and {var2}. "
            f"The relation was {'statistically significant' if p < .05 else 'not statistically significant'}, "
            f"χ²({dof}, N = {n}) = {chi2:.2f}, p {_p(p)}, Cramér's V = {_r(v)}.")
    return {"title": f"Crosstabulation of {var1} by {var2}", "columns": [var1] + list(ct.columns),
            "table": rows, "note": f"Row percentages in parentheses. χ²({dof}) = {chi2:.2f}, p {_p(p)}, V = {_r(v)}.",
            "text": text, "stats": {"chi2": float(chi2), "p": float(p), "dof": int(dof), "V": float(v)}}


def regression(df: pd.DataFrame, outcome: str, predictors: list[str]) -> dict:
    if smf is None:
        raise ImportError("statsmodels is required for regression: pip install statsmodels")
    d = df[[outcome] + predictors].dropna()
    formula = f"Q('{outcome}') ~ " + " + ".join(f"Q('{p}')" for p in predictors)
    model = smf.ols(formula, data=d).fit()
    # standardised betas
    z = (d - d.mean()) / d.std(ddof=1)
    zmodel = smf.ols(formula, data=z).fit()
    rows = []
    for name in model.params.index:
        label = "(Intercept)" if name == "Intercept" else name.replace("Q('", "").replace("')", "")
        beta = "" if name == "Intercept" else _r(zmodel.params[name])
        ci = model.conf_int().loc[name]
        rows.append([label, _f(model.params[name]), _f(model.bse[name]), beta,
                     f"[{_f(ci[0])}, {_f(ci[1])}]", _f(model.tvalues[name]), _p(model.pvalues[name]).replace("= ", "")])
    sig = [(n.replace("Q('", "").replace("')", ""), model.params[n], model.pvalues[n])
           for n in model.params.index if n != "Intercept" and model.pvalues[n] < .05]
    text = (f"A multiple linear regression predicted {outcome} from {', '.join(predictors)}. "
            f"The model {'was' if model.f_pvalue < .05 else 'was not'} statistically significant, "
            f"F({int(model.df_model)}, {int(model.df_resid)}) = {model.fvalue:.2f}, p {_p(model.f_pvalue)}, "
            f"R² = {_r(model.rsquared)}, adjusted R² = {_r(model.rsquared_adj)}. ")
    if sig:
        text += "Significant predictors: " + "; ".join(f"{n} (B = {_f(b)}, p {_p(p)})" for n, b, p in sig) + "."
    else:
        text += "No individual predictor was statistically significant at the .05 level."
    return {"title": f"Multiple Regression Predicting {outcome}",
            "columns": ["Predictor", "B", "SE B", "β", "95% CI for B", "t", "p"], "table": rows,
            "note": (f"N = {int(model.nobs)}. R² = {_r(model.rsquared)}, adjusted R² = {_r(model.rsquared_adj)}, "
                     f"F({int(model.df_model)}, {int(model.df_resid)}) = {model.fvalue:.2f}, p {_p(model.f_pvalue)}. "
                     "CI = confidence interval."),
            "text": text,
            "stats": {"r2": float(model.rsquared), "adj_r2": float(model.rsquared_adj), "f": float(model.fvalue),
                      "f_p": float(model.f_pvalue), "n": int(model.nobs),
                      "coef": {k.replace("Q('", "").replace("')", ""): float(v) for k, v in model.params.items()},
                      "p": {k.replace("Q('", "").replace("')", ""): float(v) for k, v in model.pvalues.items()}}}
