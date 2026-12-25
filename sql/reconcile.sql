WITH actual AS (
 SELECT strftime(month_start,'%Y-%m') AS month,product_id AS product,
        count(*) AS joined_rows,sum(volume_tenths)::BIGINT AS joined_tenths
 FROM production GROUP BY 1,2
)
SELECT month,product,unit,source_rows,joined_rows,source_tenths,joined_tenths,
       joined_rows-source_rows AS row_delta,joined_tenths-source_tenths AS volume_delta_tenths
FROM controls FULL OUTER JOIN actual USING(month,product)
ORDER BY month,product;
