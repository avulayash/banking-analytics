# US Banking Analytics

Explore assets, deposits, and institution counts across 24 quarters of real US bank filings, from 2020 Q1 through 2025 Q4. The data comes from the [FDIC BankFind Suite Financials API](https://api.fdic.gov/banks/docs), an open government source.

## Open the dashboard

Open [USBank.pbip](USBank.pbip) in Power BI Desktop. Choose **Home → Refresh** to populate the report from the embedded SQL snapshot. Keep the report and semantic model folders beside the project file. The initial refresh uses the embedded data and requires no API key.

- Use the quarter, headquarters state, and institution-size slicers to explore the results.
- Compare quarterly assets and deposits in the trend chart or select a quarter to cross-filter the report. Summary cards and the state table use the latest quarter in the current selection.
- Open the Data quality page to reconcile imported, rejected, duplicate, and retained filings.

## Rebuild from the source

With Python 3.10 or later, from the root of this repository:

```sh
python build.py
```

The script downloads and caches the 24 quarters in `data/`, builds `data/banking.sqlite`, and regenerates the Power BI import model. Close Power BI Desktop before rebuilding, then reopen the report and refresh. Use `python build.py --refresh` to redownload the quarters if the FDIC revises the source. Raw files and the SQLite database are excluded from Git.

| File | Purpose |
| --- | --- |
| [build.py](build.py) | Fetch paginated API results, load raw rows, and export SQL aggregates |
| [sql/clean.sql](sql/clean.sql) | Normalize values, reject invalid records, and deduplicate on certificate number and quarter |
| [sql/analysis.sql](sql/analysis.sql) | Roll up balances and institution counts and reconcile the cleaning output |
| [sql/explore.sql](sql/explore.sql) | Query quarter-by-quarter trends, the ten largest institutions, and data quality |
| [USBank.pbip](USBank.pbip) | Open the interactive Power BI report and its bundled model |

With the SQLite shell installed, run the analysis from the repository root with `sqlite3 -header -column data/banking.sqlite ".read sql/explore.sql"`.

## How to read the results

Each retained row represents one FDIC certificate number in one quarter. Assets and deposits are snapshot balances reported in thousands of US dollars. The dashboard converts these to USD and computes deposits divided by assets using the totals for the selected cohort. It displays quarters separately, so the same balance is never added across periods.

The SQL checks certificate numbers, reporting dates, names, and numeric balances. When multiple valid rows share a certificate number and quarter, it keeps the first imported row. Missing or malformed state codes are grouped into `Unknown`. Institution size is determined from that quarter’s assets, so an institution can move between cohorts.

State totals refer to institution headquarters. They do not describe branch-level deposits or market share in a state. Changes across quarters can reflect both balance changes and changes in the institutions reporting.

## Findings

| Measure | 2020 Q1 | 2025 Q4 |
| --- | ---: | ---: |
| Reporting institutions | 5,182 | 4,411 |
| Total assets | $20.44 trillion | $25.54 trillion |
| Total deposits | $15.88 trillion | $20.23 trillion |

The number of reporting institutions fell by 771 while total assets rose by about $5.10 trillion in nominal dollars. The SQL quality check retained all 114,795 records in this snapshot.
