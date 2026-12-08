CREATE VIEW dashboard_rollup AS
SELECT quarter, state, asset_band, COUNT(*) AS institutions,
       SUM(assets) AS assets_thousands, SUM(deposits) AS deposits_thousands
FROM bank_reports
GROUP BY quarter, state, asset_band;

CREATE VIEW data_quality AS
WITH totals AS (
    SELECT (SELECT COUNT(*) FROM raw_reports) AS raw,
           (SELECT COUNT(*) FROM valid_reports) AS valid,
           (SELECT COUNT(*) FROM bank_reports) AS clean
)
SELECT raw, raw - valid AS invalid, valid - clean AS duplicate, clean
FROM totals;
