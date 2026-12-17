-- META 层：22 张核心表行数核对（ODS 6 + DWD 4 + DWS 7 + ADS 5）
-- 本批基线：ODS 382287/98673/20000；DWD 明细 324526、隔离 57761、评论 20000；
-- DWS 7 张与 ADS 5 张的基线行数见各 expected_rows。
-- 说明：DWD 的 dwd_user_dim、dwd_product_dim 两张维表单独由主键/属性校验保证，
--       不纳入任务书要求的 22 张核心表核对清单。
USE ecom_dw;

WITH row_counts AS (
    SELECT 'ODS' AS layer, 'ods_order_raw' AS table_name, COUNT(*) AS actual_rows,
           CAST(382287 AS BIGINT) AS expected_rows, 1 AS is_core, '源文件行数基线' AS note
    FROM ods_order_raw
    UNION ALL
    SELECT 'ODS', 'ods_user_raw', COUNT(*), CAST(98673 AS BIGINT), 1, '源文件行数基线'
    FROM ods_user_raw
    UNION ALL
    SELECT 'ODS', 'ods_review_raw', COUNT(*), CAST(20000 AS BIGINT), 1, '源文件行数基线'
    FROM ods_review_raw
    UNION ALL
    SELECT 'ODS', 'ods_order', COUNT(*), CAST(382287 AS BIGINT), 1, '类型规范化后行数'
    FROM ods_order WHERE dt = '${hivevar:dt}'
    UNION ALL
    SELECT 'ODS', 'ods_user', COUNT(*), CAST(98673 AS BIGINT), 1, '类型规范化后行数'
    FROM ods_user WHERE dt = '${hivevar:dt}'
    UNION ALL
    SELECT 'ODS', 'ods_review', COUNT(*), CAST(20000 AS BIGINT), 1, '类型规范化后行数'
    FROM ods_review WHERE dt = '${hivevar:dt}'
    UNION ALL
    SELECT 'DWD', 'dwd_order_judge', COUNT(*), CAST(382287 AS BIGINT), 1, '订单判定中间表'
    FROM dwd_order_judge WHERE dt = '${hivevar:dt}'
    UNION ALL
    SELECT 'DWD', 'dwd_order_detail', COUNT(*), CAST(324526 AS BIGINT), 1, '有效订单明细'
    FROM dwd_order_detail WHERE dt = '${hivevar:dt}'
    UNION ALL
    SELECT 'DWD', 'dwd_order_quarantine', COUNT(*), CAST(57761 AS BIGINT), 1, '隔离区（守恒 324526+57761=382287）'
    FROM dwd_order_quarantine WHERE dt = '${hivevar:dt}'
    UNION ALL
    SELECT 'DWD', 'dwd_review_detail', COUNT(*), CAST(20000 AS BIGINT), 1, '评论明细'
    FROM dwd_review_detail WHERE dt = '${hivevar:dt}'
    UNION ALL
    SELECT 'DWS', 'dws_user_activity', COUNT(*), CAST(98673 AS BIGINT), 1, '用户维表粒度'
    FROM dws_user_activity WHERE dt = '${hivevar:dt}'
    UNION ALL
    SELECT 'DWS', 'dws_daily_active', COUNT(*), CAST(367 AS BIGINT), 1, '有有效订单的日期数'
    FROM dws_daily_active WHERE dt = '${hivevar:dt}'
    UNION ALL
    SELECT 'DWS', 'dws_monthly_repurchase', COUNT(*), CAST(13 AS BIGINT), 1, '有有效订单的月份数'
    FROM dws_monthly_repurchase WHERE dt = '${hivevar:dt}'
    UNION ALL
    SELECT 'DWS', 'dws_product_rank', COUNT(*), CAST(1000 AS BIGINT), 1, '有有效订单的商品数'
    FROM dws_product_rank WHERE dt = '${hivevar:dt}'
    UNION ALL
    SELECT 'DWS', 'dws_rfm', COUNT(*), CAST(90038 AS BIGINT), 1, '有效购买用户数'
    FROM dws_rfm WHERE dt = '${hivevar:dt}'
    UNION ALL
    SELECT 'DWS', 'dws_category_sentiment', COUNT(*), CAST(5 AS BIGINT), 1, '评论品类数'
    FROM dws_category_sentiment WHERE dt = '${hivevar:dt}'
    UNION ALL
    SELECT 'DWS', 'dws_channel_conversion', COUNT(*), CAST(5 AS BIGINT), 1, '注册渠道数'
    FROM dws_channel_conversion WHERE dt = '${hivevar:dt}'
    UNION ALL
    SELECT 'ADS', 'ads_core_kpi', COUNT(*), CAST(1 AS BIGINT), 1, '单行 KPI'
    FROM ads_core_kpi WHERE dt = '${hivevar:dt}'
    UNION ALL
    SELECT 'ADS', 'ads_activity_level_dist', COUNT(*), CAST(4 AS BIGINT), 1, '活跃层级数'
    FROM ads_activity_level_dist WHERE dt = '${hivevar:dt}'
    UNION ALL
    SELECT 'ADS', 'ads_product_top20', COUNT(*), CAST(20 AS BIGINT), 1, '商品 TOP20'
    FROM ads_product_top20 WHERE dt = '${hivevar:dt}'
    UNION ALL
    SELECT 'ADS', 'ads_rfm_structure', COUNT(*), CAST(8 AS BIGINT), 1, 'RFM 八类客群'
    FROM ads_rfm_structure WHERE dt = '${hivevar:dt}'
    UNION ALL
    SELECT 'ADS', 'ads_category_performance', COUNT(*), CAST(5 AS BIGINT), 1, '品类数'
    FROM ads_category_performance WHERE dt = '${hivevar:dt}'
)
INSERT OVERWRITE TABLE meta_table_row_count
SELECT
    layer,
    table_name,
    actual_rows,
    expected_rows,
    actual_rows - expected_rows AS diff_rows,
    CASE WHEN actual_rows = expected_rows THEN 'PASS' ELSE 'FAIL' END AS status,
    is_core,
    note,
    CURRENT_TIMESTAMP() AS check_time,
    '${hivevar:dt}' AS dt
FROM row_counts
ORDER BY layer, table_name;
