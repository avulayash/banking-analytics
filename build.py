"""Download FDIC financial reports and rebuild the SQLite and dashboard outputs."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import sqlite3
import time
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import urlopen

from powerbi import export_model


ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
API = "https://api.fdic.gov/banks/financials"
FIELDS = ("CERT", "NAME", "STALP", "REPDTE", "ASSET", "DEP")
QUARTERS = [f"{year}{end}" for year in range(2020, 2026)
            for end in ("0331", "0630", "0930", "1231")]
PAGE_SIZE = 6000


def get_page(quarter, offset):
    query = urlencode({
        "filters": f"REPDTE:{quarter}", "fields": ",".join(FIELDS),
        "sort_by": "CERT", "sort_order": "ASC",
        "limit": PAGE_SIZE, "offset": offset, "format": "json",
    })
    for attempt in range(4):
        try:
            with urlopen(f"{API}?{query}", timeout=45) as response:
                page = json.load(response)
            return page["meta"]["total"], [entry["data"] for entry in page["data"]]
        except HTTPError as error:
            if attempt == 3 or (error.code != 429 and error.code < 500):
                raise
        except OSError:
            if attempt == 3:
                raise
        time.sleep(2 ** attempt)


def load_quarter(quarter, refresh):
    cache = DATA / f"{quarter}.json"
    if cache.exists() and not refresh:
        return json.loads(cache.read_text(encoding="utf-8"))

    total, rows = get_page(quarter, 0)
    if not rows:
        raise ValueError(f"No records returned for {quarter}")
    offset = len(rows)
    while offset < total:
        page_total, page = get_page(quarter, offset)
        if page_total != total or not page:
            raise ValueError(f"Incomplete or changing FDIC results for {quarter}")
        rows.extend(page)
        offset += len(page)
    if len(rows) != total:
        raise ValueError(f"Expected {total} records for {quarter}; received {len(rows)}")
    temporary = cache.with_suffix(".tmp")
    temporary.write_text(json.dumps(rows, separators=(",", ":")), encoding="utf-8")
    temporary.replace(cache)
    print(f"{quarter}: {total:,} records", flush=True)
    return rows


def build(refresh):
    DATA.mkdir(exist_ok=True)
    database = DATA / "banking.sqlite"
    with ThreadPoolExecutor(max_workers=4) as pool:
        reports = list(pool.map(lambda quarter: load_quarter(quarter, refresh), QUARTERS))

    with sqlite3.connect(database) as connection:
        connection.executescript((ROOT / "sql/clean.sql").read_text(encoding="utf-8"))
        for quarter, rows in zip(QUARTERS, reports):
            connection.executemany(
                "INSERT INTO raw_reports VALUES (?, ?, ?, ?, ?, ?, ?)",
                ((quarter, *(row.get(field) for field in FIELDS)) for row in rows),
            )
        connection.executescript((ROOT / "sql/analysis.sql").read_text(encoding="utf-8"))
        quality = connection.execute("SELECT * FROM data_quality").fetchone()
        records = connection.execute("SELECT * FROM dashboard_rollup ORDER BY 1, 2, 3").fetchall()
        quarter_count = connection.execute("SELECT COUNT(DISTINCT quarter) FROM bank_reports").fetchone()[0]
    if quarter_count != len(QUARTERS) or sum(row[3] for row in records) != quality[3]:
        raise ValueError("Dashboard rollup does not reconcile with the cleaned reports")
    export_model(records, quality)
    print(f"Cleaned {quality[3]:,} of {quality[0]:,} filings across {quarter_count} quarters.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--refresh", action="store_true", help="Download fresh FDIC results.")
    build(parser.parse_args().refresh)
