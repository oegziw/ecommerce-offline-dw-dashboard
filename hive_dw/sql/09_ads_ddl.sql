-- ADS 层 DDL：5 张应用结果表
USE ecom_dw;

CREATE TABLE IF NOT EXISTS ads_core_kpi (
    `dt` STRING,
    `source_order_cnt` BIGINT,
    `valid_order_cnt` BIGINT,
    `quarantined_order_cnt` BIGINT,
    `quarantine_rate` DECIMAL(8,4),
    `gmv` DECIMAL(18,2),
    `buyer_cnt` BIGINT,
    `aov` DECIMAL(14,2),
    `arpu` DECIMAL(14,2),
    `repurchase_buyer_cnt` BIGINT,
    `repurchase_rate` DECIMAL(8,4),
    `review_cnt` BIGINT,
    `avg_rating` DECIMAL(6,2),
    `good_review_cnt` BIGINT,
    `good_review_rate` DECIMAL(8,4),
    `dq_rule_cnt` BIGINT,
    `dq_pass_cnt` BIGINT,
    `dq_warn_cnt` BIGINT,
    `dq_fail_cnt` BIGINT,
    `dq_pass_rate` DECIMAL(8,4),
    `dq_accept_rate` DECIMAL(8,4),
    `order_start_date` DATE,
    `order_end_date` DATE
)
COMMENT '核心 KPI：一行汇总 GMV、订单、用户、复购、口碑与质量得分'
STORED AS ORC;

CREATE TABLE IF NOT EXISTS ads_activity_level_dist (
    `activity_tier` STRING,
    `tier_order` INT,
    `user_cnt` BIGINT,
    `user_share` DECIMAL(8,4),
    `buyer_cnt` BIGINT,
    `order_cnt` BIGINT,
    `gmv` DECIMAL(18,2),
    `gmv_share` DECIMAL(8,4),
    `avg_gmv_per_user` DECIMAL(14,2),
    `dt` STRING
)
COMMENT '活跃层级分布：高/中/低活跃/沉睡用户数与 GMV 贡献'
STORED AS ORC;

CREATE TABLE IF NOT EXISTS ads_product_top20 (
    `rank_no` BIGINT,
    `product_id` BIGINT,
    `product_name` STRING,
    `brand` STRING,
    `category` STRING,
    `order_cnt` BIGINT,
    `sales_qty` BIGINT,
    `gmv` DECIMAL(18,2),
    `buyer_cnt` BIGINT,
    `gmv_share` DECIMAL(8,4),
    `dt` STRING
)
COMMENT '商品 TOP20：按有效订单 GMV 排名'
STORED AS ORC;

CREATE TABLE IF NOT EXISTS ads_rfm_structure (
    `segment` STRING,
    `segment_order` INT,
    `user_cnt` BIGINT,
    `user_share` DECIMAL(8,4),
    `gmv` DECIMAL(18,2),
    `gmv_share` DECIMAL(8,4),
    `avg_monetary` DECIMAL(14,2),
    `avg_frequency` DECIMAL(10,2),
    `avg_recency_days` DECIMAL(10,2),
    `dt` STRING
)
COMMENT 'RFM 客群结构：八类客群的用户数、GMV、占比与平均 RFM'
STORED AS ORC;

CREATE TABLE IF NOT EXISTS ads_category_performance (
    `category` STRING,
    `order_cnt` BIGINT,
    `sales_qty` BIGINT,
    `gmv` DECIMAL(18,2),
    `buyer_cnt` BIGINT,
    `aov` DECIMAL(14,2),
    `gmv_share` DECIMAL(8,4),
    `review_cnt` BIGINT,
    `avg_rating` DECIMAL(6,2),
    `positive_rate` DECIMAL(8,4),
    `gmv_rank` BIGINT,
    `dt` STRING
)
COMMENT '品类经营绩效：品类销售、GMV 份额与评论情感'
STORED AS ORC;

