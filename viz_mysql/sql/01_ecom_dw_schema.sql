-- MySQL 结果库 ecom_dw：10 张看板结果表（与 output/ 下 10 类导出文件一一对应）
-- 运行：mysql -uroot -p < 01_ecom_dw_schema.sql
SET NAMES utf8mb4;
CREATE DATABASE IF NOT EXISTS ecom_dw DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;
USE ecom_dw;
DROP TABLE IF EXISTS `ads_core_kpi`;
CREATE TABLE `ads_core_kpi` (
  `dt` VARCHAR(10) NOT NULL COMMENT '批次日期',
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
  `order_end_date` DATE,
  PRIMARY KEY (`dt`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
DROP TABLE IF EXISTS `ads_activity_level_dist`;
CREATE TABLE `ads_activity_level_dist` (
  `activity_tier` VARCHAR(255),
  `tier_order` INT,
  `user_cnt` BIGINT,
  `user_share` DECIMAL(8,4),
  `buyer_cnt` BIGINT,
  `order_cnt` BIGINT,
  `gmv` DECIMAL(18,2),
  `gmv_share` DECIMAL(8,4),
  `avg_gmv_per_user` DECIMAL(14,2),
  `dt` VARCHAR(10) NOT NULL COMMENT '批次日期',
  PRIMARY KEY (`dt`, `activity_tier`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
DROP TABLE IF EXISTS `ads_product_top20`;
CREATE TABLE `ads_product_top20` (
  `rank_no` BIGINT,
  `product_id` BIGINT,
  `product_name` VARCHAR(255),
  `brand` VARCHAR(255),
  `category` VARCHAR(255),
  `order_cnt` BIGINT,
  `sales_qty` BIGINT,
  `gmv` DECIMAL(18,2),
  `buyer_cnt` BIGINT,
  `gmv_share` DECIMAL(8,4),
  `dt` VARCHAR(10) NOT NULL COMMENT '批次日期',
  PRIMARY KEY (`dt`, `product_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
DROP TABLE IF EXISTS `ads_rfm_structure`;
CREATE TABLE `ads_rfm_structure` (
  `segment` VARCHAR(255),
  `segment_order` INT,
  `user_cnt` BIGINT,
  `user_share` DECIMAL(8,4),
  `gmv` DECIMAL(18,2),
  `gmv_share` DECIMAL(8,4),
  `avg_monetary` DECIMAL(14,2),
  `avg_frequency` DECIMAL(10,2),
  `avg_recency_days` DECIMAL(10,2),
  `dt` VARCHAR(10) NOT NULL COMMENT '批次日期',
  PRIMARY KEY (`dt`, `segment`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
DROP TABLE IF EXISTS `ads_category_performance`;
CREATE TABLE `ads_category_performance` (
  `category` VARCHAR(255),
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
  `dt` VARCHAR(10) NOT NULL COMMENT '批次日期',
  PRIMARY KEY (`dt`, `category`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
DROP TABLE IF EXISTS `dws_daily_active`;
CREATE TABLE `dws_daily_active` (
  `stat_date` DATE,
  `active_users` BIGINT,
  `order_cnt` BIGINT,
  `gmv` DECIMAL(18,2),
  `aov` DECIMAL(14,2),
  `dt` VARCHAR(10) NOT NULL COMMENT '批次日期',
  PRIMARY KEY (`dt`, `stat_date`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
DROP TABLE IF EXISTS `dws_monthly_repurchase`;
CREATE TABLE `dws_monthly_repurchase` (
  `stat_month` VARCHAR(255),
  `buyer_cnt` BIGINT,
  `repeat_buyer_cnt` BIGINT,
  `repurchase_rate` DECIMAL(8,4),
  `order_cnt` BIGINT,
  `gmv` DECIMAL(18,2),
  `aov` DECIMAL(14,2),
  `is_partial_month` INT,
  `dt` VARCHAR(10) NOT NULL COMMENT '批次日期',
  PRIMARY KEY (`dt`, `stat_month`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
DROP TABLE IF EXISTS `dws_product_rank`;
CREATE TABLE `dws_product_rank` (
  `product_id` BIGINT,
  `product_name` VARCHAR(255),
  `brand` VARCHAR(255),
  `category` VARCHAR(255),
  `list_price` DECIMAL(14,2),
  `order_cnt` BIGINT,
  `sales_qty` BIGINT,
  `gmv` DECIMAL(18,2),
  `buyer_cnt` BIGINT,
  `gmv_rank` BIGINT,
  `qty_rank` BIGINT,
  `dt` VARCHAR(10) NOT NULL COMMENT '批次日期',
  PRIMARY KEY (`dt`, `product_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
DROP TABLE IF EXISTS `dws_category_sentiment`;
CREATE TABLE `dws_category_sentiment` (
  `category` VARCHAR(255),
  `review_cnt` BIGINT,
  `avg_rating` DECIMAL(6,2),
  `positive_cnt` BIGINT,
  `neutral_cnt` BIGINT,
  `negative_cnt` BIGINT,
  `positive_rate` DECIMAL(8,4),
  `neutral_rate` DECIMAL(8,4),
  `negative_rate` DECIMAL(8,4),
  `dt` VARCHAR(10) NOT NULL COMMENT '批次日期',
  PRIMARY KEY (`dt`, `category`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
DROP TABLE IF EXISTS `dws_channel_conversion`;
CREATE TABLE `dws_channel_conversion` (
  `register_channel` VARCHAR(255),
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
  `dt` VARCHAR(10) NOT NULL COMMENT '批次日期',
  PRIMARY KEY (`dt`, `register_channel`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
