-- 可选：纯 Hive 导出 10 类结果到本地文件系统（文件无表头）
-- 推荐使用 scripts/export_outputs.sh（Beeline csv2，自动带表头）导出到 output/
-- 本脚本结果位于 HiveServer2 所在节点的 /tmp/ecom_dw_export/ 下
USE ecom_dw;

INSERT OVERWRITE LOCAL DIRECTORY '/tmp/ecom_dw_export/01_ads_core_kpi'
ROW FORMAT DELIMITED FIELDS TERMINATED BY ','
SELECT * FROM ads_core_kpi WHERE dt = '${hivevar:dt}';

INSERT OVERWRITE LOCAL DIRECTORY '/tmp/ecom_dw_export/02_ads_activity_level_dist'
ROW FORMAT DELIMITED FIELDS TERMINATED BY ','
SELECT * FROM ads_activity_level_dist WHERE dt = '${hivevar:dt}' ORDER BY tier_order;

INSERT OVERWRITE LOCAL DIRECTORY '/tmp/ecom_dw_export/03_ads_product_top20'
ROW FORMAT DELIMITED FIELDS TERMINATED BY ','
SELECT * FROM ads_product_top20 WHERE dt = '${hivevar:dt}' ORDER BY rank_no;

INSERT OVERWRITE LOCAL DIRECTORY '/tmp/ecom_dw_export/04_ads_rfm_structure'
ROW FORMAT DELIMITED FIELDS TERMINATED BY ','
SELECT * FROM ads_rfm_structure WHERE dt = '${hivevar:dt}' ORDER BY segment_order;

INSERT OVERWRITE LOCAL DIRECTORY '/tmp/ecom_dw_export/05_ads_category_performance'
ROW FORMAT DELIMITED FIELDS TERMINATED BY ','
SELECT * FROM ads_category_performance WHERE dt = '${hivevar:dt}' ORDER BY gmv_rank;

INSERT OVERWRITE LOCAL DIRECTORY '/tmp/ecom_dw_export/06_dws_daily_active'
ROW FORMAT DELIMITED FIELDS TERMINATED BY ','
SELECT * FROM dws_daily_active WHERE dt = '${hivevar:dt}' ORDER BY stat_date;

INSERT OVERWRITE LOCAL DIRECTORY '/tmp/ecom_dw_export/07_dws_monthly_repurchase'
ROW FORMAT DELIMITED FIELDS TERMINATED BY ','
SELECT * FROM dws_monthly_repurchase WHERE dt = '${hivevar:dt}' ORDER BY stat_month;

INSERT OVERWRITE LOCAL DIRECTORY '/tmp/ecom_dw_export/08_dws_product_rank'
ROW FORMAT DELIMITED FIELDS TERMINATED BY ','
SELECT * FROM dws_product_rank WHERE dt = '${hivevar:dt}' ORDER BY gmv_rank;

INSERT OVERWRITE LOCAL DIRECTORY '/tmp/ecom_dw_export/09_dws_category_sentiment'
ROW FORMAT DELIMITED FIELDS TERMINATED BY ','
SELECT * FROM dws_category_sentiment WHERE dt = '${hivevar:dt}' ORDER BY category;

INSERT OVERWRITE LOCAL DIRECTORY '/tmp/ecom_dw_export/10_dws_channel_conversion'
ROW FORMAT DELIMITED FIELDS TERMINATED BY ','
SELECT * FROM dws_channel_conversion WHERE dt = '${hivevar:dt}' ORDER BY gmv DESC, register_channel;
