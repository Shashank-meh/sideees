# CSV Analyzer

A powerful Python tool for analyzing CSV files and generating comprehensive summary statistics, data insights, and quality metrics.

## Features

✨ **Comprehensive Analysis**
- **Numeric Columns:** Mean, median, std dev, variance, quartiles, skewness, kurtosis, outlier detection
- **Categorical Columns:** Unique values, cardinality analysis, frequency distributions, string length stats
- **Datetime Columns:** Time span analysis, earliest/latest dates
- **Correlations:** Automatic correlation detection between numeric columns
- **Data Quality Insights:** Missing data detection, constant columns, duplicates, skewness warnings

📊 **Beautiful Output**
- ANSI color-coded terminal output
- ASCII histograms for distributions
- Bar charts for categorical frequencies
- Clean, readable formatting

## Installation

```bash
pip install pandas numpy
```

## Usage

```bash
# Basic analysis
python3 csv_analyzer.py data.csv

# Save report to file
python3 csv_analyzer.py data.csv --output report.txt

# Custom separator (TSV, semicolon-delimited, etc.)
python3 csv_analyzer.py data.csv --sep ";"

# Adjust correlation threshold (default: 0.7)
python3 csv_analyzer.py data.csv --corr-threshold 0.5

# Disable colors (for piping/logging)
python3 csv_analyzer.py data.csv --no-color

# Skip automatic datetime detection
python3 csv_analyzer.py data.csv --no-parse-dates
```

## Example Output

```
══════════════════════════════════════════════════════════════════════
  OVERVIEW
══════════════════════════════════════════════════════════════════════
  Rows:                     200
  Columns:                  10
  Memory usage:             57.7 KB
  Missing cells:            20  (1.0%)
  Duplicate rows:           0
  Column types:             6 numeric, 4 text/categorical, 0 datetime

══════════════════════════════════════════════════════════════════════
  NUMERIC COLUMNS
══════════════════════════════════════════════════════════════════════

  salary
  ──────────────────────────────────────────────────────────────────
  Count:                    185  (missing: 15 / 7.5%)
  Mean:                     67,368.51
  Median:                   55,236.39
  Std dev:                  45,099.54
  Skewness:                 2.41  (highly right-skewed)
  Kurtosis (excess):        7.42  (heavy tails / leptokurtic)
  Outliers (IQR):           13  (7.0%)
```

## Command-Line Options

| Option | Description | Default |
|--------|-------------|---------|
| `--sep` | Column separator | `,` |
| `--encoding` | File encoding | `utf-8` |
| `--corr-threshold` | Min correlation to report (|r|) | `0.7` |
| `--no-parse-dates` | Disable auto datetime detection | `False` |
| `--no-color` | Disable ANSI colors | `False` |
| `--output` / `-o` | Save report to file | stdout |

## Requirements

- Python 3.7+
- pandas >= 2.0
- numpy >= 1.20

## Example

```bash
python3 csv_analyzer.py example_data.csv --output analysis_report.txt
```

This will analyze `example_data.csv` and save a detailed report to `analysis_report.txt`.
