-- ODS 入湖：3 张贴源文本表 -> 3 张类型规范化 ORC 分区表
-- 约定：dt 为批次日期，由 --hivevar dt=2025-01-05 传入；etl_load_time 记录本次入湖时间
USE ecom_dw;

-- 订单：24 列源字段，全部 STRING -> 强类型
INSERT OVERWRITE TABLE ods_order PARTITION (dt = '${hivevar:dt}')
SELECT
    CAST(order_id AS BIGINT),
    CAST(user_id AS BIGINT),
    CAST(product_id AS BIGINT),
    CAST(order_time AS TIMESTAMP),
    CAST(quantity AS INT),
    CAST(amount AS DECIMAL(14,2)),
    payment_method,
    promotion_type,
    order_status,
    shipping_city,
    CAST(fulfillment_time AS INT),
    gender,
    CAST(age AS INT),
    user_province_name,
    product_name,
    brand,
    category,
    CAST(price AS DECIMAL(14,2)),
    CAST(is_hot AS TINYINT),
    CAST(launch_date AS TIMESTAMP),
    CAST(product_region_id AS INT),
    product_province_name,
    product_region_level,
    description,
    CURRENT_TIMESTAMP() AS etl_load_time,
    'order.csv' AS src_file
FROM ods_order_raw;

-- 用户：16 列源字段
INSERT OVERWRITE TABLE ods_user PARTITION (dt = '${hivevar:dt}')
SELECT
    CAST(user_id AS BIGINT),
    user_name,
    gender,
    CAST(age AS INT),
    CAST(register_time AS TIMESTAMP),
    register_channel,
    CAST(user_region_id AS INT),
    user_province_name,
    user_region_level,
    CAST(user_province_population AS BIGINT),
    CAST(user_province_gdp AS BIGINT),
    CAST(total_purchase_times AS INT),
    CAST(total_purchase_amount AS DECIMAL(14,2)),
    CAST(last_purchase_time AS TIMESTAMP),
    CAST(click_count AS INT),
    CAST(cart_count AS INT),
    CURRENT_TIMESTAMP() AS etl_load_time,
    'user.csv' AS src_file
FROM ods_user_raw;

-- 评论：12 列源字段
INSERT OVERWRITE TABLE ods_review PARTITION (dt = '${hivevar:dt}')
SELECT
    review_id,
    CAST(order_id AS BIGINT),
    CAST(user_id AS BIGINT),
    CAST(product_id AS BIGINT),
    CAST(rating AS INT),
    content,
    CAST(review_time AS TIMESTAMP),
    images,
    tags,
    device_channel,
    device_os,
    CAST(helpful_count AS INT),
    CURRENT_TIMESTAMP() AS etl_load_time,
    'reviews.csv' AS src_file
FROM ods_review_raw;
