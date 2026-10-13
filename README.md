# FX Market Analyzer

> A compact SQLite and pandas workflow for loading European Central Bank reference rates and calculating practical foreign-exchange indicators.

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-Analytics-003B57?logo=sqlite&logoColor=white)
![Pandas](https://img.shields.io/badge/Pandas-Time%20Series-150458?logo=pandas&logoColor=white)

## Overview

The script transforms the wide-format ECB historical exchange-rate file into a queryable SQLite table and demonstrates three common market-analysis tasks: moving averages, rolling volatility, and daily top movers.

```mermaid
flowchart LR
    A[ECB CSV] --> B[Clean and reshape]
    B --> C[(SQLite rate table)]
    C --> D[Moving average]
    C --> E[Rolling volatility]
    C --> F[Top daily movers]
```

## Capabilities

- idempotent SQLite schema creation;
- wide-to-long transformation of historical currency rates;
- supported-pair discovery;
- configurable rolling mean and standard deviation;
- cross-sectional ranking of currency movements on a selected date;
- reproducible local analysis without an external database server.

## Run locally

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install pandas
python fx_market_analyzer.py
```

The repository already contains `data/eurofxref-hist.csv`. Running the script creates or updates `fx_market.db` and prints example analyses.

## Core functions

| Function | Purpose |
|---|---|
| `load_csv_to_db` | normalise and persist the ECB dataset |
| `get_supported_pairs` | list available currency pairs |
| `moving_average` | calculate a rolling mean for a selected pair |
| `rolling_volatility` | calculate a rolling standard deviation |
| `top_movers_on_date` | rank the largest daily percentage changes |

## Scope

This is an analytics demonstration, not a live trading system. ECB reference rates are daily benchmarks and the output should not be interpreted as investment advice.
