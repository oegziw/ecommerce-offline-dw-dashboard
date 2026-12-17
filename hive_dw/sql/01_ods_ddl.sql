-- ODS 层 DDL：3 张贴源文本表 + 3 张类型规范化 ORC 分区表
-- 文本表全部字段为 STRING；类型规范化表带 etl_load_time、src_file，按 dt 分区
USE ecom_dw;

-- 贴源文本表：订单贴源文本表：保留原始字段，全部 STRING，按逗号分隔，跳过表头
CREATE EXTERNAL TABLE IF NOT EXISTS ods_order_raw (
    `order_id` STRING,
    `user_id` STRING,
    `product_id` STRING,
    `order_time` STRING,
    `quantity` STRING,
    `amount` STRING,
    `payment_method` STRING,
    `promotion_type` STRING,
    `order_status` STRING,
    `shipping_city` STRING,
    `fulfillment_time` STRING,
    `gender` STRING,
    `age` STRING,
    `user_province_name` STRING,
    `product_name` STRING,
    `brand` STRING,
    `category` STRING,
    `price` STRING,
    `is_hot` STRING,
    `launch_date` STRING,
    `product_region_id` STRING,
    `product_province_name` STRING,
    `product_region_level` STRING,
    `description` STRING
)
COMMENT '订单贴源文本表：保留原始字段，全部 STRING，按逗号分隔，跳过表头'
ROW FORMAT SERDE 'org.apache.hadoop.hive.serde2.OpenCSVSerde'
WITH SERDEPROPERTIES (
    'separatorChar' = ',',
    'quoteChar' = '"',
    'escapeChar' = '\\'
)
STORED AS TEXTFILE
LOCATION '${hivevar:raw_root}/order'
TBLPROPERTIES ('skip.header.line.count' = '1');

-- 贴源文本表：用户贴源文本表：保留原始字段，全部 STRING，按逗号分隔，跳过表头
CREATE EXTERNAL TABLE IF NOT EXISTS ods_user_raw (
    `user_id` STRING,
    `user_name` STRING,
    `gender` STRING,
    `age` STRING,
    `register_time` STRING,
    `register_channel` STRING,
    `user_region_id` STRING,
    `user_province_name` STRING,
    `user_region_level` STRING,
    `user_province_population` STRING,
    `user_province_gdp` STRING,
    `total_purchase_times` STRING,
    `total_purchase_amount` STRING,
    `last_purchase_time` STRING,
    `click_count` STRING,
    `cart_count` STRING
)
COMMENT '用户贴源文本表：保留原始字段，全部 STRING，按逗号分隔，跳过表头'
ROW FORMAT SERDE 'org.apache.hadoop.hive.serde2.OpenCSVSerde'
WITH SERDEPROPERTIES (
    'separatorChar' = ',',
    'quoteChar' = '"',
    'escapeChar' = '\\'
)
STORED AS TEXTFILE
LOCATION '${hivevar:raw_root}/user'
TBLPROPERTIES ('skip.header.line.count' = '1');

-- 贴源文本表：评论贴源文本表：保留原始字段，全部 STRING，按逗号分隔，跳过表头
CREATE EXTERNAL TABLE IF NOT EXISTS ods_review_raw (
    `review_id` STRING,
    `order_id` STRING,
    `user_id` STRING,
    `product_id` STRING,
    `rating` STRING,
    `content` STRING,
    `review_time` STRING,
    `images` STRING,
    `tags` STRING,
    `device_channel` STRING,
    `device_os` STRING,
    `helpful_count` STRING
)
COMMENT '评论贴源文本表：保留原始字段，全部 STRING，按逗号分隔，跳过表头'
ROW FORMAT SERDE 'org.apache.hadoop.hive.serde2.OpenCSVSerde'
WITH SERDEPROPERTIES (
    'separatorChar' = ',',
    'quoteChar' = '"',
    'escapeChar' = '\\'
)
STORED AS TEXTFILE
LOCATION '${hivevar:raw_root}/review'
TBLPROPERTIES ('skip.header.line.count' = '1');

-- 类型规范化 ORC 分区表
CREATE TABLE IF NOT EXISTS ods_order (
    `order_id` BIGINT,
    `user_id` BIGINT,
    `product_id` BIGINT,
    `order_time` TIMESTAMP,
    `quantity` INT,
    `amount` DECIMAL(14,2),
    `payment_method` STRING,
    `promotion_type` STRING,
    `order_status` STRING,
    `shipping_city` STRING,
    `fulfillment_time` INT,
    `gender` STRING,
    `age` INT,
    `user_province_name` STRING,
    `product_name` STRING,
    `brand` STRING,
    `category` STRING,
    `price` DECIMAL(14,2),
    `is_hot` TINYINT,
    `launch_date` TIMESTAMP,
    `product_region_id` INT,
    `product_province_name` STRING,
    `product_region_level` STRING,
    `description` STRING,
    `etl_load_time` TIMESTAMP,
    `src_file` STRING
)
COMMENT '订单类型规范化 ORC 分区表：dt 为批次日期，附 etl_load_time 与 src_file'
PARTITIONED BY (`dt` STRING)
STORED AS ORC;

-- 类型规范化 ORC 分区表
CREATE TABLE IF NOT EXISTS ods_user (
    `user_id` BIGINT,
    `user_name` STRING,
    `gender` STRING,
    `age` INT,
    `register_time` TIMESTAMP,
    `register_channel` STRING,
    `user_region_id` INT,
    `user_province_name` STRING,
    `user_region_level` STRING,
    `user_province_population` BIGINT,
    `user_province_gdp` BIGINT,
    `total_purchase_times` INT,
    `total_purchase_amount` DECIMAL(14,2),
    `last_purchase_time` TIMESTAMP,
    `click_count` INT,
    `cart_count` INT,
    `etl_load_time` TIMESTAMP,
    `src_file` STRING
)
COMMENT '用户类型规范化 ORC 分区表：dt 为批次日期，附 etl_load_time 与 src_file'
PARTITIONED BY (`dt` STRING)
STORED AS ORC;

-- 类型规范化 ORC 分区表
CREATE TABLE IF NOT EXISTS ods_review (
    `review_id` STRING,
    `order_id` BIGINT,
    `user_id` BIGINT,
    `product_id` BIGINT,
    `rating` INT,
    `content` STRING,
    `review_time` TIMESTAMP,
    `images` STRING,
    `tags` STRING,
    `device_channel` STRING,
    `device_os` STRING,
    `helpful_count` INT,
    `etl_load_time` TIMESTAMP,
    `src_file` STRING
)
COMMENT '评论类型规范化 ORC 分区表：dt 为批次日期，附 etl_load_time 与 src_file'
PARTITIONED BY (`dt` STRING)
STORED AS ORC;

