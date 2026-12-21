-- DuckDB SQL starter. Run after loading data/processed/orders_cleaned.csv.
CREATE OR REPLACE VIEW clean_orders AS
SELECT * FROM read_csv_auto('data/processed/orders_cleaned.csv');

-- M2: contribution by hour band and city
SELECT city, hour_band,
       SUM(net_revenue) AS net_revenue,
       SUM(rider_cost) AS rider_cost,
       SUM(packaging_cost) AS packaging_cost,
       SUM(store_cost) AS night_store_cost,
       SUM(contribution_margin) AS contribution_margin,
       SUM(contribution_margin) / NULLIF(SUM(CASE WHEN status='DELIVERED' THEN 1 ELSE 0 END),0)
          AS contribution_per_delivered_order
FROM clean_orders
WHERE status IN ('DELIVERED','REFUNDED')
GROUP BY city, hour_band
ORDER BY city, hour_band;

-- Refunds are negative revenue adjustments; cancelled orders excluded from contribution.
SELECT status, COUNT(*) AS rows, SUM(gmv) AS signed_gmv
FROM clean_orders GROUP BY status ORDER BY status;

-- Customer-level experiment outcomes (post assignment)
WITH exp AS (
  SELECT * FROM read_csv_auto('data/processed/experiment_assignment.csv')
), c AS (
  SELECT * FROM read_csv_auto('data/processed/experiment_customer_metrics.csv')
)
SELECT experiment_group, COUNT(*) AS assigned_customers,
       AVG(CASE WHEN orders>0 THEN 1.0 ELSE 0.0 END) AS conversion_proxy,
       AVG(orders) AS orders_per_assigned_customer,
       AVG(contribution_margin) AS contribution_per_assigned_customer
FROM c GROUP BY experiment_group;