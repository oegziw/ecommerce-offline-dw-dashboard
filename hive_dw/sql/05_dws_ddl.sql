-- DWS 层 DDL：7 张主题汇总表
USE ecom_dw;

CREATE TABLE IF NOT EXISTS dws_user_activity (
    `user_id` BIGINT,
    `gender` STRING,
    `age` INT,
    `register_channel` STRING,
    `register_time` TIMESTAMP,
    `user_province_name` STRING,
    `user_region_level` STRING,
    `click_count` INT,
    `cart_count` INT,
    `order_cnt` BIGINT,
    `order_amount` DECIMAL(18,2),
    `last_order_date` DATE,
    `recency_days` BIGINT,
    `buyer_flag` INT,
    `activity_tier` STRING,
    `dt` STRING
)
COMMENT '用户活跃度：每用户一行的购买、互动与活跃层级'
STORED AS ORC;

CREATE TABLE IF NOT EXISTS dws_daily_active (
    `stat_date` DATE,
    `active_users` BIGINT,
    `order_cnt` BIGINT,
    `gmv` DECIMAL(18,2),
    `aov` DECIMAL(14,2),
    `dt` STRING
)
COMMENT '日活趋势：每日有效购买用户数、订单数、GMV、客单价'
STORED AS ORC;

CREATE TABLE IF NOT EXISTS dws_monthly_repurchase (
    `stat_month` STRING,
    `buyer_cnt` BIGINT,
    `repeat_buyer_cnt` BIGINT,
    `repurchase_rate` DECIMAL(8,4),
    `order_cnt` BIGINT,
    `gmv` DECIMAL(18,2),
    `aov` DECIMAL(14,2),
    `is_partial_month` INT,
    `dt` STRING
)
COMMENT '月度复购：每月购买用户数、复购用户数、复购率与 GMV'
STORED AS ORC;

CREATE TABLE IF NOT EXISTS dws_product_rank (
    `product_id` BIGINT,
    `product_name` STRING,
    `brand` STRING,
    `category` STRING,
    `list_price` DECIMAL(14,2),
    `order_cnt` BIGINT,
    `sales_qty` BIGINT,
    `gmv` DECIMAL(18,2),
    `buyer_cnt` BIGINT,
    `gmv_rank` BIGINT,
    `qty_rank` BIGINT,
    `dt` STRING
)
COMMENT '商品排行：每商品订单数、销量、GMV、买家数、GMV/销量排名'
STORED AS ORC;

CREATE TABLE IF NOT EXISTS dws_rfm (
    `user_id` BIGINT,
    `last_order_date` DATE,
    `recency_days` BIGINT,
    `frequency` BIGINT,
    `monetary` DECIMAL(18,2),
    `r_score` INT,
    `f_score` INT,
    `m_score` INT,
    `rfm_score` STRING,
    `segment` STRING,
    `dt` STRING
)
COMMENT 'RFM 分层：每用户 R/F/M 得分与八类客群'
STORED AS ORC;

CREATE TABLE IF NOT EXISTS dws_category_sentiment (
    `category` STRING,
    `review_cnt` BIGINT,
    `avg_rating` DECIMAL(6,2),
    `positive_cnt` BIGINT,
    `neutral_cnt` BIGINT,
    `negative_cnt` BIGINT,
    `positive_rate` DECIMAL(8,4),
    `neutral_rate` DECIMAL(8,4),
    `negative_rate` DECIMAL(8,4),
    `dt` STRING
)
COMMENT '品类情感：每品类评论数、均分、正/中/负评价数与占比'
STORED AS ORC;

CREATE TABLE IF NOT EXISTS dws_channel_conversion (
    `register_channel` STRING,
    `register_users` BIGINT,
    `click_users` BIGINT,
    `cart_users` BIGINT,
    `buyer_users` BIGINT,
    `repeat_buyers` BIGINT,
    `order_cnt` BIGINT,
    `gmv` DECIMAL(18,2),
    `gmv_share` DECIMAL(8,4),
    `purchase_rate` DECIMAL(8,4),
    `repeat_rate` DECIMAL(8,4),
    `click_to_cart_rate` DECIMAL(8,4),
    `cart_to_order_rate` DECIMAL(8,4),
    `avg_clicks` DECIMAL(14,2),
    `avg_carts` DECIMAL(14,2),
    `arpu` DECIMAL(14,2),
    `dt` STRING
)
COMMENT '渠道转化：每注册渠道的用户、购买、复购与事件转化率'
STORED AS ORC;

