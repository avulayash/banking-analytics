-- Quarterly trends. Balance-sheet snapshots should not be summed across quarters.
SELECT quarter, COUNT(*) AS institutions,
       ROUND(SUM(assets) / 1000000000.0, 3) AS assets_usd_trillions,
       ROUND(SUM(deposits) / 1000000000.0, 3) AS deposits_usd_trillions,
       ROUND(100.0 * SUM(deposits) / NULLIF(SUM(assets), 0), 2) AS deposits_to_assets_pct
FROM bank_reports
GROUP BY quarter
ORDER BY quarter;

-- Largest institutions by assets in the latest reporting quarter.
SELECT certificate, institution, state, assets, deposits
FROM bank_reports
WHERE quarter = (SELECT MAX(quarter) FROM bank_reports)
ORDER BY assets DESC, certificate
LIMIT 10;

SELECT * FROM data_quality;
