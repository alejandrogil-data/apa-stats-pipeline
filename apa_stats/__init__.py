"""apa-stats-pipeline: from a CSV to APA 7 statistics tables in Word, with a
codebook and plain-language interpretation.

Descriptives, correlations, group comparisons (t-test, ANOVA, chi-square) and
OLS regression, each written as an APA 7 table into a .docx plus a short
paragraph that reports the result the way a thesis would.
"""

from .analysis import (describe, correlations, compare_groups, regression, chi_square)
from .report import Report

__all__ = ["describe", "correlations", "compare_groups", "regression", "chi_square", "Report"]
__version__ = "0.1.0"
