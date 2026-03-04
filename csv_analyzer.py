#!/usr/bin/env python3
"""
CSV Analyzer — summary metrics, distribution stats, and data insights.

Usage:
    python csv_analyzer.py data.csv
    python csv_analyzer.py data.csv --output report.txt
    python csv_analyzer.py data.csv --no-color
"""

import argparse
import sys
import math
from pathlib import Path
from collections import Counter


def _require(pkg, install_name=None):
    import importlib
    try:
        return importlib.import_module(pkg)
    except ImportError:
        name = install_name or pkg
        sys.exit(f"Missing dependency: {name!r}. Install with:  pip install {name}")


pd = _require("pandas")
np = _require("numpy")


# ── ANSI colours ────────────────────────────────────────────────────────────

class C:
    """ANSI colour helpers (disabled when --no-color is set)."""
    enabled = True

    @staticmethod
    def _w(code, text):
        return f"\033[{code}m{text}\033[0m" if C.enabled else text

    bold    = staticmethod(lambda t: C._w("1",       t))
    cyan    = staticmethod(lambda t: C._w("1;36",    t))
    green   = staticmethod(lambda t: C._w("1;32",    t))
    yellow  = staticmethod(lambda t: C._w("1;33",    t))
    red     = staticmethod(lambda t: C._w("1;31",    t))
    magenta = staticmethod(lambda t: C._w("1;35",    t))
    dim     = staticmethod(lambda t: C._w("2",       t))
    blue    = staticmethod(lambda t: C._w("1;34",    t))


# ── Helpers ──────────────────────────────────────────────────────────────────

SEP  = C.dim("─" * 70)
SEP2 = C.dim("═" * 70)

def section(title: str) -> str:
    return f"\n{SEP2}\n  {C.cyan(title)}\n{SEP2}"

def subsection(title: str) -> str:
    return f"\n{SEP}\n  {C.blue(title)}\n{SEP}"

def fmt(val, decimals=4):
    if isinstance(val, float):
        if math.isnan(val):
            return C.dim("NaN")
        return f"{val:,.{decimals}f}"
    return str(val)

def bar(ratio: float, width: int = 30, char: str = "█") -> str:
    filled = int(ratio * width)
    empty  = width - filled
    return C.green(char * filled) + C.dim("░" * empty)


# ── Analysis functions ───────────────────────────────────────────────────────

def overview(df: pd.DataFrame) -> str:
    lines = [section("OVERVIEW")]
    rows, cols = df.shape
    mem = df.memory_usage(deep=True).sum()
    mem_str = f"{mem / 1024:.1f} KB" if mem < 1024**2 else f"{mem / 1024**2:.2f} MB"

    lines.append(f"  {'Rows:':<25} {C.green(f'{rows:,}')}")
    lines.append(f"  {'Columns:':<25} {C.green(str(cols))}")
    lines.append(f"  {'Memory usage:':<25} {C.yellow(mem_str)}")

    total_missing = df.isnull().sum().sum()
    pct_missing   = 100 * total_missing / (rows * cols) if rows * cols else 0
    missing_colour = C.red if pct_missing > 10 else (C.yellow if pct_missing > 0 else C.green)
    lines.append(f"  {'Missing cells:':<25} {missing_colour(f'{total_missing:,}  ({pct_missing:.1f}%)')}")

    dup = df.duplicated().sum()
    dup_colour = C.red if dup > 0 else C.green
    lines.append(f"  {'Duplicate rows:':<25} {dup_colour(str(dup))}")

    # column type breakdown
    dtypes = df.dtypes
    n_num  = len(df.select_dtypes(include="number").columns)
    n_cat  = len(df.select_dtypes(include=["object", "category", "bool"]).columns)
    n_dt   = len(df.select_dtypes(include=["datetime", "datetimetz"]).columns)
    lines.append(f"  {'Column types:':<25} {n_num} numeric, {n_cat} text/categorical, {n_dt} datetime")
    return "\n".join(lines)


def numeric_summary(df: pd.DataFrame) -> str:
    num_df = df.select_dtypes(include="number")
    if num_df.empty:
        return ""

    lines = [section("NUMERIC COLUMNS")]

    for col in num_df.columns:
        s      = num_df[col].dropna()
        total  = len(num_df[col])
        n      = len(s)
        miss   = total - n
        miss_p = 100 * miss / total if total else 0

        if n == 0:
            lines.append(subsection(col))
            lines.append(f"  {C.red('All values are missing.')}")
            continue

        mean_val   = s.mean()
        median_val = s.median()
        std_val    = s.std()
        var_val    = s.var()
        mn, mx     = s.min(), s.max()
        q1, q3     = s.quantile(0.25), s.quantile(0.75)
        iqr        = q3 - q1
        skew       = s.skew()
        kurt       = s.kurtosis()
        cv         = (std_val / mean_val * 100) if mean_val else float("nan")
        zeros      = (s == 0).sum()
        neg        = (s < 0).sum()

        lines.append(subsection(col))

        lines.append(f"  {'Count:':<25} {n:,}  {C.dim(f'(missing: {miss:,} / {miss_p:.1f}%)')}")
        lines.append(f"  {'Mean:':<25} {fmt(mean_val)}")
        lines.append(f"  {'Median:':<25} {fmt(median_val)}")
        lines.append(f"  {'Std dev:':<25} {fmt(std_val)}")
        lines.append(f"  {'Variance:':<25} {fmt(var_val)}")
        lines.append(f"  {'CV (coef. var):':<25} {fmt(cv)}%")
        lines.append(f"  {'Min:':<25} {fmt(mn)}")
        lines.append(f"  {'Max:':<25} {fmt(mx)}")
        lines.append(f"  {'Range:':<25} {fmt(mx - mn)}")
        lines.append(f"  {'Q1 (25%):':<25} {fmt(q1)}")
        lines.append(f"  {'Q2 (50%):':<25} {fmt(median_val)}")
        lines.append(f"  {'Q3 (75%):':<25} {fmt(q3)}")
        lines.append(f"  {'IQR:':<25} {fmt(iqr)}")
        lines.append(f"  {'Skewness:':<25} {fmt(skew)}  {_skew_label(skew)}")
        lines.append(f"  {'Kurtosis (excess):':<25} {fmt(kurt)}  {_kurt_label(kurt)}")
        lines.append(f"  {'Zeros:':<25} {zeros:,}")
        lines.append(f"  {'Negatives:':<25} {neg:,}")

        # outliers via IQR method
        lower = q1 - 1.5 * iqr
        upper = q3 + 1.5 * iqr
        out   = ((s < lower) | (s > upper)).sum()
        out_p = 100 * out / n
        out_c = C.red if out_p > 5 else (C.yellow if out > 0 else C.green)
        lines.append(f"  {'Outliers (IQR):':<25} {out_c(f'{out:,}  ({out_p:.1f}%)')}")

        # ASCII histogram
        lines.append(f"\n  {C.bold('Distribution histogram:')}")
        lines.extend(_histogram(s))
        lines.append("")

    return "\n".join(lines)


def categorical_summary(df: pd.DataFrame) -> str:
    cat_df = df.select_dtypes(include=["object", "category", "bool"])
    if cat_df.empty:
        return ""

    lines = [section("CATEGORICAL / TEXT COLUMNS")]

    for col in cat_df.columns:
        s      = cat_df[col].dropna().astype(str)
        total  = len(cat_df[col])
        n      = len(s)
        miss   = total - n
        miss_p = 100 * miss / total if total else 0
        unique = s.nunique()

        lines.append(subsection(col))
        lines.append(f"  {'Count:':<25} {n:,}  {C.dim(f'(missing: {miss:,} / {miss_p:.1f}%)')}")
        lines.append(f"  {'Unique values:':<25} {unique:,}")

        if unique > 0:
            top_val   = s.value_counts().idxmax()
            top_count = s.value_counts().max()
            top_pct   = 100 * top_count / n
            lines.append(f"  {'Most frequent:':<25} {C.yellow(repr(top_val))}  "
                         f"{C.dim(f'({top_count:,} / {top_pct:.1f}%)')}")

        cardinality_label = _cardinality_label(unique, n)
        lines.append(f"  {'Cardinality:':<25} {cardinality_label}")

        # avg string length
        lengths = s.str.len()
        lines.append(f"  {'Avg length (chars):':<25} {lengths.mean():.1f}  "
                     f"{C.dim(f'(min {lengths.min()}, max {lengths.max()})')}")

        # top-10 value distribution
        vc = s.value_counts().head(10)
        lines.append(f"\n  {C.bold('Top values:')}")
        max_bar = vc.max()
        for val, cnt in vc.items():
            ratio = cnt / max_bar
            pct   = 100 * cnt / n
            label = f"{val!r:<30}"
            lines.append(f"    {label} {bar(ratio, 25)} {cnt:>6,}  ({pct:5.1f}%)")

        lines.append("")

    return "\n".join(lines)


def datetime_summary(df: pd.DataFrame) -> str:
    dt_df = df.select_dtypes(include=["datetime", "datetimetz"])
    if dt_df.empty:
        return ""

    lines = [section("DATETIME COLUMNS")]

    for col in dt_df.columns:
        s = dt_df[col].dropna()
        total = len(dt_df[col])
        n = len(s)
        miss = total - n

        lines.append(subsection(col))
        lines.append(f"  {'Count:':<25} {n:,}  {C.dim(f'(missing: {miss:,})')}")
        if n > 0:
            lines.append(f"  {'Earliest:':<25} {s.min()}")
            lines.append(f"  {'Latest:':<25} {s.max()}")
            span = s.max() - s.min()
            lines.append(f"  {'Time span:':<25} {span}")
        lines.append("")

    return "\n".join(lines)


def correlation_summary(df: pd.DataFrame, threshold: float = 0.7) -> str:
    num_df = df.select_dtypes(include="number")
    if num_df.shape[1] < 2:
        return ""

    corr = num_df.corr()
    lines = [section(f"CORRELATIONS  (|r| ≥ {threshold})")]

    found = False
    cols  = list(corr.columns)
    for i, c1 in enumerate(cols):
        for c2 in cols[i + 1:]:
            r = corr.loc[c1, c2]
            if math.isnan(r) or abs(r) < threshold:
                continue
            found = True
            colour = C.red if abs(r) >= 0.9 else C.yellow
            tag    = "positive" if r > 0 else "negative"
            lines.append(f"  {colour(f'{c1}  ↔  {c2}')}")
            lines.append(f"  {'r =':<10} {r:+.4f}  ({tag})")
            lines.append("")

    if not found:
        lines.append(f"  {C.dim(f'No numeric pair has |r| ≥ {threshold}.')}")
        lines.append("")

    return "\n".join(lines)


def insights(df: pd.DataFrame) -> str:
    """High-level auto-generated insights."""
    tips = []
    num_df = df.select_dtypes(include="number")

    # missing data
    for col in df.columns:
        miss_p = 100 * df[col].isnull().mean()
        if miss_p > 50:
            tips.append(C.red(f"Column '{col}' has {miss_p:.0f}% missing values — consider dropping it."))
        elif miss_p > 10:
            tips.append(C.yellow(f"Column '{col}' has {miss_p:.0f}% missing values — imputation may be needed."))

    # constant columns
    for col in df.columns:
        if df[col].nunique(dropna=True) <= 1:
            tips.append(C.yellow(f"Column '{col}' is constant (≤1 unique value) — no information content."))

    # high cardinality text
    for col in df.select_dtypes(include=["object", "category"]).columns:
        u = df[col].nunique()
        n = df[col].count()
        if n > 0 and u / n > 0.95:
            tips.append(C.dim(f"Column '{col}' looks like an ID column ({u:,} unique / {n:,} rows)."))

    # skewed numerics
    for col in num_df.columns:
        s = num_df[col].dropna()
        if len(s) < 3:
            continue
        sk = abs(s.skew())
        if sk > 2:
            tips.append(C.yellow(f"Column '{col}' is highly skewed (|skew|={sk:.2f}). Log transform may help."))

    # duplicate rows
    dup = df.duplicated().sum()
    if dup:
        tips.append(C.red(f"{dup:,} duplicate rows detected."))

    lines = [section("INSIGHTS & RECOMMENDATIONS")]
    if tips:
        for tip in tips:
            lines.append(f"  • {tip}")
    else:
        lines.append(f"  {C.green('No major data quality issues detected.')}")
    lines.append("")
    return "\n".join(lines)


# ── Internal helpers ──────────────────────────────────────────────────────────

def _histogram(s: "pd.Series", bins: int = 12, width: int = 40) -> list[str]:
    counts, edges = np.histogram(s, bins=bins)
    max_count = counts.max() if counts.max() > 0 else 1
    lines = []
    for i, cnt in enumerate(counts):
        label = f"{edges[i]:>10.3g}–{edges[i+1]:<10.3g}"
        b     = bar(cnt / max_count, width)
        lines.append(f"    {label} {b} {cnt:,}")
    return lines


def _skew_label(sk: float) -> str:
    if math.isnan(sk):
        return ""
    if abs(sk) < 0.5:
        return C.green("(approx. symmetric)")
    if abs(sk) < 1.0:
        direction = "right" if sk > 0 else "left"
        return C.yellow(f"(moderately {direction}-skewed)")
    direction = "right" if sk > 0 else "left"
    return C.red(f"(highly {direction}-skewed)")


def _kurt_label(k: float) -> str:
    if math.isnan(k):
        return ""
    if abs(k) < 0.5:
        return C.green("(normal-like tails)")
    if k > 0:
        return C.yellow("(heavy tails / leptokurtic)")
    return C.dim("(light tails / platykurtic)")


def _cardinality_label(unique: int, total: int) -> str:
    if total == 0:
        return C.dim("n/a")
    ratio = unique / total
    if unique == 1:
        return C.yellow("constant")
    if ratio > 0.95:
        return C.dim(f"{unique:,}  (likely ID column)")
    if ratio > 0.5:
        return C.yellow(f"{unique:,}  (high cardinality)")
    return C.green(f"{unique:,}")


# ── Main ──────────────────────────────────────────────────────────────────────

def analyze(path: str, sep: str = ",", encoding: str = "utf-8",
            parse_dates: bool = True, corr_threshold: float = 0.7) -> str:
    try:
        df = pd.read_csv(path, sep=sep, encoding=encoding,
                         parse_dates=parse_dates)
    except FileNotFoundError:
        sys.exit(f"File not found: {path}")
    except Exception as e:
        sys.exit(f"Could not read file: {e}")

    parts = [
        overview(df),
        numeric_summary(df),
        categorical_summary(df),
        datetime_summary(df),
        correlation_summary(df, threshold=corr_threshold),
        insights(df),
    ]
    return "\n".join(p for p in parts if p)


def main():
    parser = argparse.ArgumentParser(
        description="Analyze a CSV file and print summary statistics.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument("file",             help="Path to the CSV file")
    parser.add_argument("--sep",            default=",",    help="Column separator (default: ',')")
    parser.add_argument("--encoding",       default="utf-8",help="File encoding (default: utf-8)")
    parser.add_argument("--corr-threshold", default=0.7,   type=float,
                        help="Minimum |r| to report a correlation (default: 0.7)")
    parser.add_argument("--no-parse-dates", action="store_true",
                        help="Disable automatic datetime detection")
    parser.add_argument("--no-color",       action="store_true",
                        help="Disable ANSI colour output")
    parser.add_argument("--output",  "-o",  default=None,
                        help="Save plain-text report to a file")
    args = parser.parse_args()

    if args.no_color or args.output:
        C.enabled = False

    report = analyze(
        path=args.file,
        sep=args.sep,
        encoding=args.encoding,
        parse_dates=not args.no_parse_dates,
        corr_threshold=args.corr_threshold,
    )

    if args.output:
        Path(args.output).write_text(report, encoding="utf-8")
        # re-enable colour for the confirmation message
        C.enabled = True
        print(C.green(f"Report saved to {args.output}"))
    else:
        print(report)


if __name__ == "__main__":
    main()
