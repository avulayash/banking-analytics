DROP VIEW IF EXISTS data_quality;
DROP VIEW IF EXISTS dashboard_rollup;
DROP VIEW IF EXISTS bank_reports;
DROP VIEW IF EXISTS valid_reports;
DROP TABLE IF EXISTS raw_reports;

CREATE TABLE raw_reports (
    requested_quarter TEXT NOT NULL,
    certificate TEXT,
    institution TEXT,
    state TEXT,
    report_date TEXT,
    assets TEXT,
    deposits TEXT
);

CREATE VIEW valid_reports AS
WITH normalized AS (
    SELECT rowid AS source_row, requested_quarter,
           TRIM(certificate) AS certificate, TRIM(institution) AS institution,
           UPPER(TRIM(state)) AS state,
           REPLACE(TRIM(report_date), '-', '') AS report_date,
           TRIM(assets) AS assets, TRIM(deposits) AS deposits
    FROM raw_reports
)
SELECT source_row, CAST(certificate AS INTEGER) AS certificate, institution,
       CASE WHEN state GLOB '[A-Z][A-Z]' THEN state ELSE 'Unknown' END AS state,
       SUBSTR(report_date, 1, 4) || '-Q' ||
           CASE SUBSTR(report_date, 5, 2)
               WHEN '03' THEN '1' WHEN '06' THEN '2' WHEN '09' THEN '3' WHEN '12' THEN '4'
           END AS quarter,
       CAST(assets AS INTEGER) AS assets, CAST(deposits AS INTEGER) AS deposits
FROM normalized
WHERE report_date = requested_quarter
  AND certificate <> '' AND certificate NOT GLOB '*[^0-9]*'
  AND CAST(certificate AS INTEGER) > 0 AND institution <> ''
  AND assets <> '' AND assets NOT GLOB '*[^0-9]*' AND CAST(assets AS INTEGER) > 0
  AND deposits <> '' AND deposits NOT GLOB '*[^0-9]*';

CREATE VIEW bank_reports AS
WITH ranked AS (
    SELECT *, ROW_NUMBER() OVER (
        PARTITION BY certificate, quarter ORDER BY source_row
    ) AS row_number
    FROM valid_reports
)
SELECT certificate, institution, state, quarter, assets, deposits,
       CASE WHEN assets < 1000000 THEN 'Under $1B'
            WHEN assets < 10000000 THEN '$1B to under $10B'
            ELSE '$10B and above' END AS asset_band
FROM ranked
WHERE row_number = 1;
