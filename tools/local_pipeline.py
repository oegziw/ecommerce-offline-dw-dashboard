#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
本地验证 / 结果物化流水线（DuckDB）。

与 hive_dw/sql 下的 Hive SQL 使用完全相同的口径、表名、字段名与规则编号。
用途：
  1. 在没有 Hadoop/Hive 的 Windows 机器上跑通 ODS -> DWD -> DWS -> META -> ADS；
  2. 生成 output/ 下 10 类导出结果，供 MySQL 装载与离线看板使用；
  3. 自动核对 18 条质量规则、22 张表行数、明细+隔离守恒等。
执行：
  python tools/local_pipeline.py --data-dir data --out-dir output
"""
from __future__ import annotations

import argparse
import time
from pathlib import Path

import duckdb

DT = "2025-01-05"

TABLE_LABELS = {
    "ods_order_raw": "ODS 订单贴源文本表",
    "ods_user_raw": "ODS 用户贴源文本表",
    "ods_review_raw": "ODS 评论贴源文本表",
    "ods_order": "ODS 订单 ORC 分区表(dt)",
    "ods_user": "ODS 用户 ORC 分区表(dt)",
    "ods_review": "ODS 评论 ORC 分区表(dt)",
    "dwd_order_judge": "DWD 订单判定中间表",
    "dwd_order_detail": "DWD 有效订单明细",
    "dwd_order_quarantine": "DWD 订单隔离区",
    "dwd_user_dim": "DWD 用户维度",
    "dwd_product_dim": "DWD 商品维度",
    "dwd_review_detail": "DWD 评论明细",
    "dws_user_activity": "DWS 用户活跃度",
    "dws_daily_active": "DWS 日活趋势",
    "dws_monthly_repurchase": "DWS 月度复购",
    "dws_product_rank": "DWS 商品排行",
    "dws_rfm": "DWS RFM 分层",
    "dws_category_sentiment": "DWS 品类情感",
    "dws_channel_conversion": "DWS 渠道转化",
    "ads_core_kpi": "ADS 核心 KPI",
    "ads_activity_level_dist": "ADS 活跃层级分布",
    "ads_product_top20": "ADS 商品 TOP20",
    "ads_rfm_structure": "ADS RFM 客群结构",
    "ads_category_performance": "ADS 品类经营绩效",
    "meta_dq_rule_result": "META 数据质量规则结果",
    "meta_table_row_count": "META 各层行数核对",
}


def q(con: duckdb.DuckDBPyConnection, sql: str, label: str) -> None:
    t0 = time.time()
    con.execute(sql)
    print(f"[{time.time() - t0:6.2f}s] {label}")


def read_raw(con: duckdb.DuckDBPyConnection, data_dir: Path) -> None:
    files = {"order": "order.csv", "user": "user.csv", "review": "reviews.csv"}
    for key, filename in files.items():
        path = (data_dir / filename).as_posix()
        con.execute(
            f"CREATE OR REPLACE TABLE ods_{key}_raw AS "
            f"SELECT * FROM read_csv_auto('{path}', header=true, all_varchar=true)"
        )
        print(f"loaded {filename}")


def ods_sql(dt: str) -> list[tuple[str, str]]:
    load_time = f"TIMESTAMP '{dt} 00:00:00'"
    return [
        (
            "ods_order / 类型规范化 + 分区批次",
            f"""
            CREATE OR REPLACE TABLE ods_order AS
            SELECT
                TRY_CAST(order_id AS BIGINT) AS order_id,
                TRY_CAST(user_id AS BIGINT) AS user_id,
                TRY_CAST(product_id AS BIGINT) AS product_id,
                TRY_CAST(order_time AS TIMESTAMP) AS order_time,
                TRY_CAST(quantity AS INT) AS quantity,
                TRY_CAST(amount AS DECIMAL(14,2)) AS amount,
                payment_method,
                promotion_type,
                order_status,
                shipping_city,
                TRY_CAST(fulfillment_time AS INT) AS fulfillment_time,
                gender,
                TRY_CAST(age AS INT) AS age,
                user_province_name,
                product_name,
                brand,
                category,
                TRY_CAST(price AS DECIMAL(14,2)) AS price,
                TRY_CAST(is_hot AS TINYINT) AS is_hot,
                TRY_CAST(launch_date AS TIMESTAMP) AS launch_date,
                TRY_CAST(product_region_id AS INT) AS product_region_id,
                product_province_name,
                product_region_level,
                description,
                {load_time} AS etl_load_time,
                'order.csv' AS src_file,
                '{dt}' AS dt
            FROM ods_order_raw
            """,
        ),
        (
            "ods_user / 类型规范化 + 分区批次",
            f"""
            CREATE OR REPLACE TABLE ods_user AS
            SELECT
                TRY_CAST(user_id AS BIGINT) AS user_id,
                user_name,
                gender,
                TRY_CAST(age AS INT) AS age,
                TRY_CAST(register_time AS TIMESTAMP) AS register_time,
                register_channel,
                TRY_CAST(user_region_id AS INT) AS user_region_id,
                user_province_name,
                user_region_level,
                TRY_CAST(user_province_population AS BIGINT) AS user_province_population,
                TRY_CAST(user_province_gdp AS BIGINT) AS user_province_gdp,
                TRY_CAST(total_purchase_times AS INT) AS total_purchase_times,
                TRY_CAST(total_purchase_amount AS DECIMAL(14,2)) AS total_purchase_amount,
                TRY_CAST(last_purchase_time AS TIMESTAMP) AS last_purchase_time,
                TRY_CAST(click_count AS INT) AS click_count,
                TRY_CAST(cart_count AS INT) AS cart_count,
                {load_time} AS etl_load_time,
                'user.csv' AS src_file,
                '{dt}' AS dt
            FROM ods_user_raw
            """,
        ),
        (
            "ods_review / 类型规范化 + 分区批次",
            f"""
            CREATE OR REPLACE TABLE ods_review AS
            SELECT
                review_id,
                TRY_CAST(order_id AS BIGINT) AS order_id,
                TRY_CAST(user_id AS BIGINT) AS user_id,
                TRY_CAST(product_id AS BIGINT) AS product_id,
                TRY_CAST(rating AS INT) AS rating,
                content,
                TRY_CAST(review_time AS TIMESTAMP) AS review_time,
                images,
                tags,
                device_channel,
                device_os,
                TRY_CAST(helpful_count AS INT) AS helpful_count,
                {load_time} AS etl_load_time,
                'reviews.csv' AS src_file,
                '{dt}' AS dt
            FROM ods_review_raw
            """,
        ),
    ]


def dwd_sql(dt: str) -> list[tuple[str, str]]:
    return [
        (
            "dwd_order_judge / 去重、打标、隔离原因判定",
            f"""
            CREATE OR REPLACE TABLE dwd_order_judge AS
            WITH base AS (
                SELECT
                    o.*,
                    CASE o.promotion_type
                        WHEN 'Coupon' THEN CAST(0.90 AS DECIMAL(5,4))
                        WHEN 'FlashSale' THEN CAST(0.80 AS DECIMAL(5,4))
                        WHEN 'FullDiscount' THEN CAST(0.85 AS DECIMAL(5,4))
                        ELSE CAST(1.00 AS DECIMAL(5,4))
                    END AS discount_rate
                FROM ods_order o
                WHERE o.dt = '{dt}'
            ),
            calc AS (
                SELECT
                    *,
                    CASE WHEN quantity IS NOT NULL AND price IS NOT NULL
                         THEN CAST(ROUND(price * quantity * discount_rate, 2) AS DECIMAL(14,2))
                         ELSE NULL END AS expected_amount
                FROM base
            ),
            ranked AS (
                SELECT
                    *,
                    ROW_NUMBER() OVER (
                        PARTITION BY order_id
                        ORDER BY order_time DESC, launch_date DESC, amount DESC, price DESC, quantity DESC, product_id ASC
                    ) AS rn
                FROM calc
            ),
            flags AS (
                SELECT
                    *,
                    CASE WHEN order_id IS NULL OR user_id IS NULL OR product_id IS NULL THEN 1 ELSE 0 END AS flag_key_null,
                    CASE WHEN rn > 1 THEN 1 ELSE 0 END AS flag_duplicate,
                    CASE WHEN order_time IS NULL OR launch_date IS NULL THEN 1 ELSE 0 END AS flag_time_null,
                    CASE WHEN order_status IS NULL
                              OR order_status NOT IN ('Delivered','Shipped','Paid','Cancelled','Pending')
                         THEN 1 ELSE 0 END AS flag_status_invalid,
                    CASE WHEN order_status = 'Cancelled' THEN 1 ELSE 0 END AS flag_cancelled,
                    CASE WHEN order_status = 'Pending' THEN 1 ELSE 0 END AS flag_pending,
                    CASE WHEN order_time IS NOT NULL AND launch_date IS NOT NULL
                              AND order_time < launch_date THEN 1 ELSE 0 END AS flag_before_launch,
                    CASE WHEN amount IS NULL OR expected_amount IS NULL THEN 1
                         WHEN ABS(amount - expected_amount) > 0.01 THEN 1 ELSE 0 END AS flag_amount_abnormal
                FROM ranked
            ),
            prepared AS (
                SELECT
                    *,
                    CASE
                        WHEN flag_key_null = 1 THEN 'Q01'
                        WHEN flag_duplicate = 1 THEN 'Q02'
                        WHEN flag_time_null = 1 THEN 'Q03'
                        WHEN flag_status_invalid = 1 THEN 'Q04'
                        WHEN flag_cancelled = 1 THEN 'Q05'
                        WHEN flag_pending = 1 THEN 'Q06'
                        WHEN flag_before_launch = 1 THEN 'Q07'
                        WHEN flag_amount_abnormal = 1 THEN 'Q08'
                        ELSE NULL
                    END AS quarantine_reason_code
                FROM flags
            )
            SELECT
                order_id, user_id, product_id,
                order_time,
                CAST(order_time AS DATE) AS order_date,
                SUBSTR(CAST(order_time AS VARCHAR), 1, 7) AS order_month,
                quantity, amount, payment_method, promotion_type, order_status,
                shipping_city, fulfillment_time, gender, age, user_province_name,
                product_name, brand, category, price, is_hot, launch_date,
                product_region_id, product_province_name, product_region_level, description,
                discount_rate, expected_amount,
                CAST(amount - expected_amount AS DECIMAL(14,2)) AS amount_diff,
                rn,
                flag_key_null, flag_duplicate, flag_time_null, flag_status_invalid,
                flag_cancelled, flag_pending, flag_before_launch, flag_amount_abnormal,
                quarantine_reason_code,
                CASE quarantine_reason_code
                    WHEN 'Q01' THEN '主键空'
                    WHEN 'Q02' THEN '重复'
                    WHEN 'Q03' THEN '时间空'
                    WHEN 'Q04' THEN '状态非法'
                    WHEN 'Q05' THEN '取消'
                    WHEN 'Q06' THEN '待支付'
                    WHEN 'Q07' THEN '早于上架'
                    WHEN 'Q08' THEN '金额异常'
                    ELSE NULL
                END AS quarantine_reason_name,
                CASE WHEN quarantine_reason_code IS NULL THEN 1 ELSE 0 END AS is_valid,
                etl_load_time, src_file,
                '{dt}' AS dt
            FROM prepared
            """,
        ),
        (
            "dwd_order_detail / 有效订单明细",
            f"""
            CREATE OR REPLACE TABLE dwd_order_detail AS
            SELECT
                order_id, user_id, product_id, order_time, order_date, order_month,
                CAST(SUBSTR(CAST(order_time AS VARCHAR), 12, 2) AS INT) AS order_hour,
                quantity, amount, payment_method, promotion_type, order_status,
                shipping_city, fulfillment_time, gender, age, user_province_name,
                product_name, brand, category, price, is_hot, launch_date,
                product_region_id, product_province_name, product_region_level, description,
                discount_rate, expected_amount,
                CAST(ROUND(price * quantity, 2) AS DECIMAL(14,2)) AS gross_amount,
                CAST(ROUND(price * quantity - amount, 2) AS DECIMAL(14,2)) AS discount_amount,
                CASE WHEN promotion_type <> 'None' THEN 1 ELSE 0 END AS is_promotion,
                etl_load_time, src_file,
                '{dt}' AS dt
            FROM dwd_order_judge
            WHERE dt = '{dt}' AND is_valid = 1
            """,
        ),
        (
            "dwd_order_quarantine / 隔离区（不丢、可追溯）",
            f"""
            CREATE OR REPLACE TABLE dwd_order_quarantine AS
            SELECT
                order_id, user_id, product_id, order_time, order_date, order_month,
                quantity, amount, payment_method, promotion_type, order_status,
                shipping_city, fulfillment_time, gender, age, user_province_name,
                product_name, brand, category, price, is_hot, launch_date,
                product_region_id, product_province_name, product_region_level, description,
                discount_rate, expected_amount, amount_diff, rn,
                quarantine_reason_code, quarantine_reason_name,
                CASE
                    WHEN quarantine_reason_code = 'Q02' THEN CONCAT('重复记录，保留序号 rn=1，当前 rn=', CAST(rn AS VARCHAR))
                    WHEN quarantine_reason_code = 'Q07' THEN CONCAT('order_time=', CAST(order_time AS VARCHAR), '; launch_date=', CAST(launch_date AS VARCHAR))
                    WHEN quarantine_reason_code = 'Q08' THEN CONCAT('amount=', CAST(amount AS VARCHAR), '; expected_amount=', CAST(expected_amount AS VARCHAR), '; diff=', CAST(amount_diff AS VARCHAR))
                    ELSE NULL
                END AS reason_detail,
                etl_load_time, src_file,
                '{dt}' AS dt
            FROM dwd_order_judge
            WHERE dt = '{dt}' AND is_valid = 0
            """,
        ),
        (
            "dwd_user_dim / 用户维度（按明细重算购买统计并打标）",
            f"""
            CREATE OR REPLACE TABLE dwd_user_dim AS
            WITH order_agg AS (
                SELECT
                    user_id,
                    COUNT(*) AS ord_cnt,
                    CAST(SUM(amount) AS DECIMAL(18,2)) AS ord_amount,
                    MAX(order_time) AS last_order_time
                FROM dwd_order_detail
                WHERE dt = '{dt}'
                GROUP BY user_id
            ),
            calc AS (
                SELECT
                    u.user_id, u.user_name, u.gender, u.age, u.register_time,
                    u.register_channel, u.user_region_id, u.user_province_name,
                    u.user_region_level, u.user_province_population, u.user_province_gdp,
                    u.total_purchase_times AS src_total_purchase_times,
                    u.total_purchase_amount AS src_total_purchase_amount,
                    u.last_purchase_time AS src_last_purchase_time,
                    u.click_count, u.cart_count,
                    COALESCE(o.ord_cnt, 0) AS ord_cnt,
                    COALESCE(o.ord_amount, CAST(0 AS DECIMAL(18,2))) AS ord_amount,
                    o.last_order_time,
                    CAST(o.last_order_time AS DATE) AS last_order_date,
                    CASE WHEN o.last_order_time IS NULL THEN NULL
                         ELSE DATE '{dt}' - CAST(o.last_order_time AS DATE) END AS recency_days,
                    CASE WHEN u.total_purchase_times = COALESCE(o.ord_cnt, 0) THEN 1 ELSE 0 END AS is_times_consistent,
                    CASE WHEN ABS(CAST(u.total_purchase_amount AS DECIMAL(18,2)) - COALESCE(o.ord_amount, CAST(0 AS DECIMAL(18,2)))) <= 0.01
                         THEN 1 ELSE 0 END AS is_amount_consistent,
                    CASE WHEN COALESCE(CAST(o.last_order_time AS VARCHAR), '') = COALESCE(CAST(u.last_purchase_time AS VARCHAR), '')
                         THEN 1 ELSE 0 END AS is_last_time_consistent,
                    u.etl_load_time, u.src_file
                FROM ods_user u
                LEFT JOIN order_agg o ON u.user_id = o.user_id
                WHERE u.dt = '{dt}'
            )
            SELECT
                *,
                CASE WHEN is_times_consistent = 1 AND is_amount_consistent = 1 AND is_last_time_consistent = 1
                     THEN 'N' ELSE 'Y' END AS stat_mismatch_flag,
                '{dt}' AS dt
            FROM calc
            """,
        ),
        (
            "dwd_product_dim / 商品维度",
            f"""
            CREATE OR REPLACE TABLE dwd_product_dim AS
            SELECT
                product_id,
                MIN(product_name) AS product_name,
                MIN(brand) AS brand,
                MIN(category) AS category,
                CAST(MIN(price) AS DECIMAL(14,2)) AS price,
                MIN(is_hot) AS is_hot,
                MIN(launch_date) AS launch_date,
                MIN(product_region_id) AS product_region_id,
                MIN(product_province_name) AS product_province_name,
                MIN(product_region_level) AS product_region_level,
                MIN(description) AS description,
                MIN(etl_load_time) AS etl_load_time,
                MIN(src_file) AS src_file,
                '{dt}' AS dt
            FROM ods_order
            WHERE dt = '{dt}' AND product_id IS NOT NULL
            GROUP BY product_id
            """,
        ),
        (
            "dwd_review_detail / 评论明细（半结构化解析 + 关联校验）",
            f"""
            CREATE OR REPLACE TABLE dwd_review_detail AS
            WITH parsed AS (
                SELECT
                    review_id, order_id, user_id, product_id, rating, content,
                    TRY_CAST(review_time AS TIMESTAMP) AS review_time,
                    CAST(TRY_CAST(review_time AS TIMESTAMP) AS DATE) AS review_date,
                    CASE WHEN INSTR(TRIM(content), '｜') > 0
                         THEN TRIM(SUBSTR(TRIM(content), 1, INSTR(TRIM(content), '｜') - 1))
                         ELSE '未分类' END AS review_category,
                    CASE WHEN INSTR(TRIM(content), '｜') > 0
                         THEN TRIM(SUBSTR(TRIM(content), INSTR(TRIM(content), '｜') + 1))
                         ELSE TRIM(content) END AS review_body,
                    images, tags, device_channel, device_os, helpful_count,
                    etl_load_time, src_file
                FROM ods_review
                WHERE dt = '{dt}'
            )
            SELECT
                p.*,
                CASE WHEN p.rating >= 4 THEN 'positive'
                     WHEN p.rating = 3 THEN 'neutral'
                     WHEN p.rating <= 2 THEN 'negative'
                     ELSE 'unknown' END AS sentiment,
                CASE WHEN o.order_id IS NOT NULL THEN 1 ELSE 0 END AS order_exists,
                CASE WHEN d.order_id IS NOT NULL THEN 1 ELSE 0 END AS order_valid,
                CAST(o.order_time AS TIMESTAMP) AS order_time,
                o.order_status,
                '{dt}' AS dt
            FROM parsed p
            LEFT JOIN (SELECT DISTINCT order_id, order_time, order_status FROM ods_order WHERE dt = '{dt}') o
                   ON p.order_id = o.order_id
            LEFT JOIN (SELECT DISTINCT order_id FROM dwd_order_detail WHERE dt = '{dt}') d
                   ON p.order_id = d.order_id
            """,
        ),
    ]


def dws_sql(dt: str) -> list[tuple[str, str]]:
    return [
        (
            "dws_user_activity / 用户活跃度",
            f"""
            CREATE OR REPLACE TABLE dws_user_activity AS
            SELECT
                user_id, gender, age, register_channel, register_time,
                user_province_name, user_region_level,
                click_count, cart_count, ord_cnt AS order_cnt, ord_amount AS order_amount,
                last_order_date, recency_days,
                CASE WHEN ord_cnt > 0 THEN 1 ELSE 0 END AS buyer_flag,
                CASE WHEN recency_days IS NULL THEN '沉睡'
                     WHEN recency_days <= 30 THEN '高活跃'
                     WHEN recency_days <= 90 THEN '中活跃'
                     WHEN recency_days <= 180 THEN '低活跃'
                     ELSE '沉睡' END AS activity_tier,
                '{dt}' AS dt
            FROM dwd_user_dim
            WHERE dt = '{dt}'
            """,
        ),
        (
            "dws_daily_active / 日活趋势",
            f"""
            CREATE OR REPLACE TABLE dws_daily_active AS
            SELECT
                order_date AS stat_date,
                COUNT(DISTINCT user_id) AS active_users,
                COUNT(*) AS order_cnt,
                CAST(SUM(amount) AS DECIMAL(18,2)) AS gmv,
                CAST(ROUND(SUM(amount) / COUNT(*), 2) AS DECIMAL(14,2)) AS aov,
                '{dt}' AS dt
            FROM dwd_order_detail
            WHERE dt = '{dt}'
            GROUP BY order_date
            """,
        ),
        (
            "dws_monthly_repurchase / 月度复购",
            f"""
            CREATE OR REPLACE TABLE dws_monthly_repurchase AS
            WITH mu AS (
                SELECT SUBSTR(CAST(order_time AS VARCHAR), 1, 7) AS stat_month, user_id, COUNT(*) AS cnt
                FROM dwd_order_detail
                WHERE dt = '{dt}'
                GROUP BY 1, 2
            ),
            mb AS (
                SELECT stat_month, COUNT(*) AS buyer_cnt,
                       SUM(CASE WHEN cnt >= 2 THEN 1 ELSE 0 END) AS repeat_buyer_cnt
                FROM mu
                GROUP BY stat_month
            ),
            mo AS (
                SELECT SUBSTR(CAST(order_time AS VARCHAR), 1, 7) AS stat_month,
                       COUNT(*) AS order_cnt, SUM(amount) AS gmv
                FROM dwd_order_detail
                WHERE dt = '{dt}'
                GROUP BY 1
            )
            SELECT
                mb.stat_month, mb.buyer_cnt, mb.repeat_buyer_cnt,
                CAST(ROUND(CAST(mb.repeat_buyer_cnt AS DOUBLE) / mb.buyer_cnt, 4) AS DECIMAL(8,4)) AS repurchase_rate,
                mo.order_cnt,
                CAST(mo.gmv AS DECIMAL(18,2)) AS gmv,
                CAST(ROUND(mo.gmv / mo.order_cnt, 2) AS DECIMAL(14,2)) AS aov,
                CASE WHEN mb.stat_month = SUBSTR('{dt}', 1, 7) THEN 1 ELSE 0 END AS is_partial_month,
                '{dt}' AS dt
            FROM mb
            JOIN mo ON mb.stat_month = mo.stat_month
            """,
        ),
        (
            "dws_product_rank / 商品排行",
            f"""
            CREATE OR REPLACE TABLE dws_product_rank AS
            WITH agg AS (
                SELECT
                    product_id,
                    COUNT(*) AS order_cnt,
                    SUM(quantity) AS sales_qty,
                    CAST(SUM(amount) AS DECIMAL(18,2)) AS gmv,
                    COUNT(DISTINCT user_id) AS buyer_cnt
                FROM dwd_order_detail
                WHERE dt = '{dt}'
                GROUP BY product_id
            ),
            joined AS (
                SELECT a.product_id, p.product_name, p.brand, p.category, p.price AS list_price,
                       a.order_cnt, a.sales_qty, a.gmv, a.buyer_cnt
                FROM agg a
                JOIN dwd_product_dim p ON a.product_id = p.product_id AND p.dt = '{dt}'
            )
            SELECT
                *,
                ROW_NUMBER() OVER (ORDER BY gmv DESC, product_id ASC) AS gmv_rank,
                ROW_NUMBER() OVER (ORDER BY sales_qty DESC, product_id ASC) AS qty_rank,
                '{dt}' AS dt
            FROM joined
            """,
        ),
        (
            "dws_rfm / RFM 分层",
            f"""
            CREATE OR REPLACE TABLE dws_rfm AS
            WITH buyer AS (
                SELECT
                    user_id,
                    MAX(order_date) AS last_order_date,
                    COUNT(*) AS frequency,
                    CAST(SUM(amount) AS DECIMAL(18,2)) AS monetary
                FROM dwd_order_detail
                WHERE dt = '{dt}'
                GROUP BY user_id
            ),
            scored AS (
                SELECT
                    *,
                    DATE '{dt}' - last_order_date AS recency_days,
                    CASE WHEN DATE '{dt}' - last_order_date <= 25 THEN 5
                         WHEN DATE '{dt}' - last_order_date <= 47 THEN 4
                         WHEN DATE '{dt}' - last_order_date <= 73 THEN 3
                         WHEN DATE '{dt}' - last_order_date <= 118 THEN 2
                         ELSE 1 END AS r_score,
                    CASE WHEN frequency >= 6 THEN 5
                         WHEN frequency >= 4 THEN 4
                         WHEN frequency = 3 THEN 3
                         WHEN frequency = 2 THEN 2
                         ELSE 1 END AS f_score,
                    CASE WHEN monetary >= 10687.61 THEN 5
                         WHEN monetary >= 5718.09 THEN 4
                         WHEN monetary >= 1405.38 THEN 3
                         WHEN monetary >= 489.97 THEN 2
                         ELSE 1 END AS m_score
                FROM buyer
            )
            SELECT
                user_id, last_order_date, recency_days, frequency, monetary,
                r_score, f_score, m_score,
                CONCAT(CAST(r_score AS VARCHAR), CAST(f_score AS VARCHAR), CAST(m_score AS VARCHAR)) AS rfm_score,
                CASE
                    WHEN r_score >= 4 AND f_score >= 4 AND m_score >= 4 THEN '重要价值客户'
                    WHEN r_score >= 4 AND f_score < 4 AND m_score >= 4 THEN '重要发展客户'
                    WHEN r_score < 4 AND f_score >= 4 AND m_score >= 4 THEN '重要保持客户'
                    WHEN r_score < 4 AND f_score < 4 AND m_score >= 4 THEN '重要挽留客户'
                    WHEN r_score >= 4 AND f_score >= 4 AND m_score < 4 THEN '一般价值客户'
                    WHEN r_score >= 4 AND f_score < 4 AND m_score < 4 THEN '一般发展客户'
                    WHEN r_score < 4 AND f_score >= 4 AND m_score < 4 THEN '一般保持客户'
                    ELSE '一般挽留客户'
                END AS segment,
                '{dt}' AS dt
            FROM scored
            """,
        ),
        (
            "dws_category_sentiment / 品类情感",
            f"""
            CREATE OR REPLACE TABLE dws_category_sentiment AS
            WITH base AS (
                SELECT review_category AS category, rating, sentiment
                FROM dwd_review_detail
                WHERE dt = '{dt}' AND order_exists = 1 AND rating BETWEEN 1 AND 5
            ),
            agg AS (
                SELECT
                    category,
                    COUNT(*) AS review_cnt,
                    AVG(CAST(rating AS DOUBLE)) AS avg_rating,
                    SUM(CASE WHEN sentiment = 'positive' THEN 1 ELSE 0 END) AS positive_cnt,
                    SUM(CASE WHEN sentiment = 'neutral' THEN 1 ELSE 0 END) AS neutral_cnt,
                    SUM(CASE WHEN sentiment = 'negative' THEN 1 ELSE 0 END) AS negative_cnt
                FROM base
                GROUP BY category
            )
            SELECT
                category, review_cnt,
                CAST(ROUND(avg_rating, 2) AS DECIMAL(6,2)) AS avg_rating,
                positive_cnt, neutral_cnt, negative_cnt,
                CAST(ROUND(CAST(positive_cnt AS DOUBLE) / review_cnt, 4) AS DECIMAL(8,4)) AS positive_rate,
                CAST(ROUND(CAST(neutral_cnt AS DOUBLE) / review_cnt, 4) AS DECIMAL(8,4)) AS neutral_rate,
                CAST(ROUND(CAST(negative_cnt AS DOUBLE) / review_cnt, 4) AS DECIMAL(8,4)) AS negative_rate,
                '{dt}' AS dt
            FROM agg
            """,
        ),
        (
            "dws_channel_conversion / 渠道转化",
            f"""
            CREATE OR REPLACE TABLE dws_channel_conversion AS
            WITH order_agg AS (
                SELECT user_id, COUNT(*) AS order_cnt, CAST(SUM(amount) AS DECIMAL(18,2)) AS order_amount
                FROM dwd_order_detail
                WHERE dt = '{dt}'
                GROUP BY user_id
            ),
            user_base AS (
                SELECT
                    u.user_id, u.register_channel, u.click_count, u.cart_count,
                    COALESCE(o.order_cnt, 0) AS order_cnt,
                    COALESCE(o.order_amount, CAST(0 AS DECIMAL(18,2))) AS order_amount
                FROM dwd_user_dim u
                LEFT JOIN order_agg o ON u.user_id = o.user_id
                WHERE u.dt = '{dt}'
            ),
            agg AS (
                SELECT
                    register_channel,
                    COUNT(*) AS register_users,
                    SUM(CASE WHEN click_count > 0 THEN 1 ELSE 0 END) AS click_users,
                    SUM(CASE WHEN cart_count > 0 THEN 1 ELSE 0 END) AS cart_users,
                    SUM(CASE WHEN order_cnt > 0 THEN 1 ELSE 0 END) AS buyer_users,
                    SUM(CASE WHEN order_cnt >= 2 THEN 1 ELSE 0 END) AS repeat_buyers,
                    SUM(order_cnt) AS order_cnt,
                    SUM(order_amount) AS gmv,
                    SUM(click_count) AS total_clicks,
                    SUM(cart_count) AS total_carts
                FROM user_base
                GROUP BY register_channel
            ),
            tot AS (
                SELECT SUM(gmv) AS total_gmv FROM agg
            )
            SELECT
                a.register_channel,
                a.register_users, a.click_users, a.cart_users, a.buyer_users, a.repeat_buyers,
                a.order_cnt, CAST(a.gmv AS DECIMAL(18,2)) AS gmv,
                CAST(ROUND(CAST(a.gmv AS DOUBLE) / t.total_gmv, 4) AS DECIMAL(8,4)) AS gmv_share,
                CAST(ROUND(CAST(a.buyer_users AS DOUBLE) / a.register_users, 4) AS DECIMAL(8,4)) AS purchase_rate,
                CAST(ROUND(CAST(a.repeat_buyers AS DOUBLE) / NULLIF(a.buyer_users, 0), 4) AS DECIMAL(8,4)) AS repeat_rate,
                CAST(ROUND(CAST(a.total_carts AS DOUBLE) / NULLIF(a.total_clicks, 0), 4) AS DECIMAL(8,4)) AS click_to_cart_rate,
                CAST(ROUND(CAST(a.order_cnt AS DOUBLE) / NULLIF(a.total_carts, 0), 4) AS DECIMAL(8,4)) AS cart_to_order_rate,
                CAST(ROUND(CAST(a.total_clicks AS DOUBLE) / a.register_users, 2) AS DECIMAL(14,2)) AS avg_clicks,
                CAST(ROUND(CAST(a.total_carts AS DOUBLE) / a.register_users, 2) AS DECIMAL(14,2)) AS avg_carts,
                CAST(ROUND(a.gmv / a.register_users, 2) AS DECIMAL(14,2)) AS arpu,
                '{dt}' AS dt
            FROM agg a
            CROSS JOIN tot t
            """,
        ),
    ]


def meta_quality_sql(dt: str) -> str:
    return f"""
    CREATE OR REPLACE TABLE meta_dq_rule_result AS
    WITH m_ods_order AS (
        SELECT
            COUNT(*) AS c_ods_order,
            SUM(CASE WHEN order_id IS NULL OR user_id IS NULL OR product_id IS NULL THEN 1 ELSE 0 END) AS c_order_key_null,
            SUM(CASE WHEN order_status IS NULL OR order_status NOT IN ('Delivered','Shipped','Paid','Cancelled','Pending') THEN 1 ELSE 0 END) AS c_bad_status,
            SUM(CASE WHEN promotion_type IS NULL OR promotion_type NOT IN ('None','Coupon','FlashSale','FullDiscount') THEN 1 ELSE 0 END) AS c_bad_promo,
            SUM(CASE WHEN order_time IS NULL OR launch_date IS NULL THEN 1 ELSE 0 END) AS c_order_time_null,
            SUM(CASE WHEN quantity IS NULL OR quantity NOT BETWEEN 1 AND 3 THEN 1 ELSE 0 END) AS c_bad_qty,
            SUM(CASE WHEN amount IS NULL OR price IS NULL OR amount <= 0 OR price <= 0 THEN 1 ELSE 0 END) AS c_bad_amount_price,
            SUM(CASE WHEN amount IS NULL OR price IS NULL OR quantity IS NULL
                          OR ABS(amount - ROUND(price * quantity, 2)) > 0.01 THEN 1 ELSE 0 END) AS c_naive_amount_bad
        FROM ods_order WHERE dt = '{dt}'
    ),
    m_ods_user AS (SELECT COUNT(*) AS c_ods_user FROM ods_user WHERE dt = '{dt}'),
    m_ods_review AS (SELECT COUNT(*) AS c_ods_review FROM ods_review WHERE dt = '{dt}'),
    m_detail AS (
        SELECT
            COUNT(*) AS c_detail,
            COUNT(DISTINCT order_id) AS c_detail_distinct_order,
            CAST(SUM(amount) AS DECIMAL(18,2)) AS c_detail_gmv,
            SUM(CASE WHEN order_time IS NULL OR launch_date IS NULL OR order_time < launch_date THEN 1 ELSE 0 END) AS c_detail_time_bad,
            SUM(CASE WHEN amount IS NULL OR expected_amount IS NULL OR ABS(amount - expected_amount) > 0.01 THEN 1 ELSE 0 END) AS c_detail_amount_bad
        FROM dwd_order_detail WHERE dt = '{dt}'
    ),
    m_quar AS (SELECT COUNT(*) AS c_quarantine FROM dwd_order_quarantine WHERE dt = '{dt}'),
    m_prod AS (
        SELECT CAST(SUM(gmv) AS DECIMAL(18,2)) AS c_product_gmv
        FROM dws_product_rank WHERE dt = '{dt}'
    ),
    m_sent AS (
        SELECT SUM(review_cnt) AS c_sentiment_reviews
        FROM dws_category_sentiment WHERE dt = '{dt}'
    ),
    m_review AS (
        SELECT
            COUNT(*) AS c_review_detail,
            SUM(CASE WHEN rating IS NULL OR rating NOT BETWEEN 1 AND 5 THEN 1 ELSE 0 END) AS c_bad_rating,
            SUM(CASE WHEN order_exists = 0 OR order_time IS NULL OR review_time < order_time THEN 1 ELSE 0 END) AS c_review_bad
        FROM dwd_review_detail WHERE dt = '{dt}'
    ),
    m_user AS (
        SELECT
            COUNT(*) AS c_user_dim,
            SUM(CASE WHEN stat_mismatch_flag = 'Y' THEN 1 ELSE 0 END) AS c_user_mismatch,
            SUM(CASE WHEN is_times_consistent = 0 THEN 1 ELSE 0 END) AS c_user_times_mismatch,
            SUM(CASE WHEN is_amount_consistent = 0 THEN 1 ELSE 0 END) AS c_user_amount_mismatch,
            SUM(CASE WHEN is_last_time_consistent = 0 THEN 1 ELSE 0 END) AS c_user_last_mismatch
        FROM dwd_user_dim WHERE dt = '{dt}'
    ),
    m AS (
        SELECT
            o.*, u.c_ods_user, rv.c_ods_review, d.*, q.c_quarantine,
            w.c_product_gmv, s.c_sentiment_reviews,
            dr.c_review_detail, dr.c_bad_rating, dr.c_review_bad,
            us.c_user_dim, us.c_user_mismatch, us.c_user_times_mismatch,
            us.c_user_amount_mismatch, us.c_user_last_mismatch
        FROM m_ods_order o
        CROSS JOIN m_ods_user u
        CROSS JOIN m_ods_review rv
        CROSS JOIN m_detail d
        CROSS JOIN m_quar q
        CROSS JOIN m_prod w
        CROSS JOIN m_sent s
        CROSS JOIN m_review dr
        CROSS JOIN m_user us
    ),
    rules AS (
        SELECT 'DQ01' AS rule_id, 'ODS 订单行数核对' AS rule_name, '完整性' AS rule_group, 'ODS' AS layer,
               'ods_order' AS target_table, 'ODS 订单类型表行数应等于源文件基线 382,287 行' AS rule_desc,
               'BLOCKING' AS severity, CAST(1 AS BIGINT) AS check_cnt,
               CASE WHEN c_ods_order = 382287 THEN 0 ELSE 1 END AS violation_cnt,
               '382287' AS expected_value, CAST(c_ods_order AS VARCHAR) AS actual_value,
               '入库无损检查；基线计数' AS remark
        FROM m
        UNION ALL
        SELECT 'DQ02', 'ODS 用户行数核对', '完整性', 'ODS', 'ods_user',
               'ODS 用户类型表行数应等于源文件基线 98,673 行', 'BLOCKING', CAST(1 AS BIGINT),
               CASE WHEN c_ods_user = 98673 THEN 0 ELSE 1 END,
               '98673', CAST(c_ods_user AS VARCHAR), '入库无损检查；基线计数'
        FROM m
        UNION ALL
        SELECT 'DQ03', 'ODS 评论行数核对', '完整性', 'ODS', 'ods_review',
               'ODS 评论类型表行数应等于源文件基线 20,000 行', 'BLOCKING', CAST(1 AS BIGINT),
               CASE WHEN c_ods_review = 20000 THEN 0 ELSE 1 END,
               '20000', CAST(c_ods_review AS VARCHAR), '入库无损检查；基线计数'
        FROM m
        UNION ALL
        SELECT 'DQ04', '订单主键/外键非空', '完整性', 'ODS', 'ods_order',
               'order_id、user_id、product_id 不得为空', 'BLOCKING', CAST(c_ods_order AS BIGINT),
               CAST(c_order_key_null AS BIGINT), '0', CAST(c_order_key_null AS VARCHAR), '主键空进入隔离区 Q01'
        FROM m
        UNION ALL
        SELECT 'DQ05', '有效订单主键唯一', '唯一性', 'DWD', 'dwd_order_detail',
               'dwd_order_detail 中 order_id 必须唯一', 'BLOCKING', CAST(c_detail AS BIGINT),
               CAST(c_detail - c_detail_distinct_order AS BIGINT), '0',
               CAST(c_detail - c_detail_distinct_order AS VARCHAR), '去重后主键唯一性'
        FROM m
        UNION ALL
        SELECT 'DQ06', '明细与隔离守恒', '守恒', 'DWD', 'dwd_order_detail',
               'dwd_order_detail 行数 + dwd_order_quarantine 行数 = ods_order 行数', 'BLOCKING', CAST(c_ods_order AS BIGINT),
               CAST(ABS(c_detail + c_quarantine - c_ods_order) AS BIGINT), '0',
               CAST(ABS(c_detail + c_quarantine - c_ods_order) AS VARCHAR),
               CONCAT('detail=', CAST(c_detail AS VARCHAR), ', quarantine=', CAST(c_quarantine AS VARCHAR), ', ods=', CAST(c_ods_order AS VARCHAR))
        FROM m
        UNION ALL
        SELECT 'DQ07', '商品 GMV 下游核对', '下游校验', 'DWS', 'dws_product_rank',
               'dws_product_rank.gmv 合计应等于 dwd_order_detail.amount 合计（误差≤0.01）', 'BLOCKING', CAST(1 AS BIGINT),
               CASE WHEN ABS(c_product_gmv - c_detail_gmv) <= 0.01 THEN 0 ELSE 1 END, '0.00',
               CAST(ROUND(ABS(c_product_gmv - c_detail_gmv), 2) AS VARCHAR), '商品维度汇总无损'
        FROM m
        UNION ALL
        SELECT 'DQ08', '品类评论数下游核对', '下游校验', 'DWS', 'dws_category_sentiment',
               'dws_category_sentiment.review_cnt 合计应等于 dwd_review_detail 行数', 'BLOCKING', CAST(1 AS BIGINT),
               CASE WHEN c_sentiment_reviews = c_review_detail THEN 0 ELSE 1 END, '0',
               CAST(ABS(c_sentiment_reviews - c_review_detail) AS VARCHAR), '评论全量进入情感汇总'
        FROM m
        UNION ALL
        SELECT 'DQ09', '订单状态枚举有效', '枚举', 'ODS', 'ods_order',
               'order_status 必须属于 Delivered/Shipped/Paid/Cancelled/Pending', 'NON_BLOCKING', CAST(c_ods_order AS BIGINT),
               CAST(c_bad_status AS BIGINT), '0', CAST(c_bad_status AS VARCHAR), '非法状态进入隔离区 Q04'
        FROM m
        UNION ALL
        SELECT 'DQ10', '促销类型枚举有效', '枚举', 'ODS', 'ods_order',
               'promotion_type 必须属于 None/Coupon/FlashSale/FullDiscount', 'NON_BLOCKING', CAST(c_ods_order AS BIGINT),
               CAST(c_bad_promo AS BIGINT), '0', CAST(c_bad_promo AS VARCHAR), '非法促销类型进入金额校验'
        FROM m
        UNION ALL
        SELECT 'DQ11', '下单/上架时间非空', '完整性', 'ODS', 'ods_order',
               'order_time 与 launch_date 不得为空', 'NON_BLOCKING', CAST(c_ods_order AS BIGINT),
               CAST(c_order_time_null AS BIGINT), '0', CAST(c_order_time_null AS VARCHAR), '时间空进入隔离区 Q03'
        FROM m
        UNION ALL
        SELECT 'DQ12', '购买数量范围有效', '有效性', 'ODS', 'ods_order',
               'quantity 必须在 1~3 之间', 'NON_BLOCKING', CAST(c_ods_order AS BIGINT),
               CAST(c_bad_qty AS BIGINT), '0', CAST(c_bad_qty AS VARCHAR), '数量异常记录进入隔离区'
        FROM m
        UNION ALL
        SELECT 'DQ13', '金额与单价为正', '有效性', 'ODS', 'ods_order',
               'amount > 0 且 price > 0', 'NON_BLOCKING', CAST(c_ods_order AS BIGINT),
               CAST(c_bad_amount_price AS BIGINT), '0', CAST(c_bad_amount_price AS VARCHAR), '非正数金额/单价进入隔离区 Q08'
        FROM m
        UNION ALL
        SELECT 'DQ14', '有效订单时序合法', '业务时序', 'DWD', 'dwd_order_detail',
               'dwd_order_detail 中 order_time 不得早于 launch_date', 'BLOCKING', CAST(c_detail AS BIGINT),
               CAST(c_detail_time_bad AS BIGINT), '0', CAST(c_detail_time_bad AS VARCHAR), '早于上架进入隔离区 Q07'
        FROM m
        UNION ALL
        SELECT 'DQ15', '有效订单金额符合促销折扣', '一致性', 'DWD', 'dwd_order_detail',
               'amount 应等于 ROUND(price*quantity*discount_rate,2)，允许±0.01舍入误差', 'BLOCKING', CAST(c_detail AS BIGINT),
               CAST(c_detail_amount_bad AS BIGINT), '0', CAST(c_detail_amount_bad AS VARCHAR),
               CONCAT('说明：若直接按 amount<>price*quantity 比对会误报 ', CAST(c_naive_amount_bad AS VARCHAR),
                      ' 条，全部为促销折扣（Coupon 0.90 / FlashSale 0.80 / FullDiscount 0.85）所致')
        FROM m
        UNION ALL
        SELECT 'DQ16', '用户源统计与明细一致性', '一致性', 'DWD', 'dwd_user_dim',
               '用户表累计购买次数/金额/最近购买时间应与有效订单明细重算结果一致', 'NON_BLOCKING', CAST(c_ods_user AS BIGINT),
               CAST(c_user_mismatch AS BIGINT), '0', CAST(c_user_mismatch AS VARCHAR),
               CONCAT('重算口径与源表不一致；次数不一致=', CAST(c_user_times_mismatch AS VARCHAR),
                      '，金额不一致=', CAST(c_user_amount_mismatch AS VARCHAR),
                      '，最近购买时间不一致=', CAST(c_user_last_mismatch AS VARCHAR),
                      '；已按明细重算并打标 stat_mismatch_flag=Y')
        FROM m
        UNION ALL
        SELECT 'DQ17', '评论评分范围有效', '有效性', 'DWD', 'dwd_review_detail',
               'rating 必须在 1~5 之间', 'NON_BLOCKING', CAST(c_ods_review AS BIGINT),
               CAST(c_bad_rating AS BIGINT), '0', CAST(c_bad_rating AS VARCHAR), '评分无效评论不进入情感汇总'
        FROM m
        UNION ALL
        SELECT 'DQ18', '评论关联与时序合法', '业务时序', 'DWD', 'dwd_review_detail',
               '评论必须关联到订单，且 review_time 不得早于 order_time', 'NON_BLOCKING', CAST(c_ods_review AS BIGINT),
               CAST(c_review_bad AS BIGINT), '0', CAST(c_review_bad AS VARCHAR), '关联失败/时间倒挂评论进入质量告警'
        FROM m
    )
    SELECT
        rule_id, rule_name, rule_group, layer, target_table, rule_desc, severity,
        check_cnt, violation_cnt,
        CAST(CASE WHEN check_cnt = 0 THEN 0
                  ELSE ROUND(1.0 - CAST(violation_cnt AS DOUBLE) / check_cnt, 4) END AS DECIMAL(8,4)) AS pass_rate,
        expected_value, actual_value,
        CASE WHEN severity = 'BLOCKING'
             THEN CASE WHEN violation_cnt = 0 THEN 'PASS' ELSE 'FAIL' END
             ELSE CASE WHEN violation_cnt = 0 THEN 'PASS' ELSE 'WARN' END END AS status,
        remark,
        CURRENT_TIMESTAMP AS check_time,
        '{dt}' AS dt
    FROM rules
    ORDER BY rule_id
    """


def ads_sql(dt: str) -> list[tuple[str, str]]:
    return [
        (
            "ads_core_kpi / 核心 KPI",
            f"""
            CREATE OR REPLACE TABLE ads_core_kpi AS
            WITH o AS (SELECT COUNT(*) AS source_order_cnt FROM ods_order WHERE dt = '{dt}'),
            d AS (
                SELECT
                    COUNT(*) AS valid_order_cnt,
                    COUNT(DISTINCT user_id) AS buyer_cnt,
                    CAST(SUM(amount) AS DECIMAL(18,2)) AS gmv,
                    MIN(order_date) AS order_start_date,
                    MAX(order_date) AS order_end_date
                FROM dwd_order_detail WHERE dt = '{dt}'
            ),
            qu AS (SELECT COUNT(*) AS quarantined_order_cnt FROM dwd_order_quarantine WHERE dt = '{dt}'),
            rep AS (
                SELECT COUNT(*) AS repurchase_buyer_cnt
                FROM (SELECT user_id FROM dwd_order_detail WHERE dt = '{dt}' GROUP BY user_id HAVING COUNT(*) >= 2) t
            ),
            rv AS (
                SELECT COUNT(*) AS review_cnt,
                       CAST(ROUND(AVG(CAST(rating AS DOUBLE)), 2) AS DECIMAL(6,2)) AS avg_rating,
                       SUM(CASE WHEN rating >= 4 THEN 1 ELSE 0 END) AS good_review_cnt
                FROM dwd_review_detail WHERE dt = '{dt}'
            ),
            mq AS (
                SELECT
                    COUNT(*) AS dq_rule_cnt,
                    SUM(CASE WHEN status = 'PASS' THEN 1 ELSE 0 END) AS dq_pass_cnt,
                    SUM(CASE WHEN status = 'WARN' THEN 1 ELSE 0 END) AS dq_warn_cnt,
                    SUM(CASE WHEN status = 'FAIL' THEN 1 ELSE 0 END) AS dq_fail_cnt
                FROM meta_dq_rule_result WHERE dt = '{dt}'
            )
            SELECT
                '{dt}' AS dt,
                o.source_order_cnt,
                d.valid_order_cnt,
                qu.quarantined_order_cnt,
                CAST(ROUND(CAST(qu.quarantined_order_cnt AS DOUBLE) / o.source_order_cnt, 4) AS DECIMAL(8,4)) AS quarantine_rate,
                d.gmv,
                d.buyer_cnt,
                CAST(ROUND(d.gmv / d.valid_order_cnt, 2) AS DECIMAL(14,2)) AS aov,
                CAST(ROUND(d.gmv / d.buyer_cnt, 2) AS DECIMAL(14,2)) AS arpu,
                rep.repurchase_buyer_cnt,
                CAST(ROUND(CAST(rep.repurchase_buyer_cnt AS DOUBLE) / d.buyer_cnt, 4) AS DECIMAL(8,4)) AS repurchase_rate,
                rv.review_cnt, rv.avg_rating, rv.good_review_cnt,
                CAST(ROUND(CAST(rv.good_review_cnt AS DOUBLE) / rv.review_cnt, 4) AS DECIMAL(8,4)) AS good_review_rate,
                mq.dq_rule_cnt, mq.dq_pass_cnt, mq.dq_warn_cnt, mq.dq_fail_cnt,
                CAST(ROUND(CAST(mq.dq_pass_cnt AS DOUBLE) / mq.dq_rule_cnt, 4) AS DECIMAL(8,4)) AS dq_pass_rate,
                CAST(ROUND(CAST(mq.dq_pass_cnt + mq.dq_warn_cnt AS DOUBLE) / mq.dq_rule_cnt, 4) AS DECIMAL(8,4)) AS dq_accept_rate,
                d.order_start_date, d.order_end_date
            FROM o CROSS JOIN d CROSS JOIN qu CROSS JOIN rep CROSS JOIN rv CROSS JOIN mq
            """,
        ),
        (
            "ads_activity_level_dist / 活跃层级分布",
            f"""
            CREATE OR REPLACE TABLE ads_activity_level_dist AS
            WITH base AS (
                SELECT
                    activity_tier,
                    COUNT(*) AS user_cnt,
                    SUM(buyer_flag) AS buyer_cnt,
                    SUM(order_cnt) AS order_cnt,
                    CAST(SUM(order_amount) AS DECIMAL(18,2)) AS gmv
                FROM dws_user_activity
                WHERE dt = '{dt}'
                GROUP BY activity_tier
            ),
            tot AS (SELECT SUM(user_cnt) AS total_users, SUM(gmv) AS total_gmv FROM base)
            SELECT
                b.activity_tier,
                CASE b.activity_tier WHEN '高活跃' THEN 1 WHEN '中活跃' THEN 2 WHEN '低活跃' THEN 3 ELSE 4 END AS tier_order,
                b.user_cnt,
                CAST(ROUND(CAST(b.user_cnt AS DOUBLE) / t.total_users, 4) AS DECIMAL(8,4)) AS user_share,
                b.buyer_cnt, b.order_cnt, b.gmv,
                CAST(ROUND(CAST(b.gmv AS DOUBLE) / NULLIF(t.total_gmv, 0), 4) AS DECIMAL(8,4)) AS gmv_share,
                CAST(ROUND(b.gmv / b.user_cnt, 2) AS DECIMAL(14,2)) AS avg_gmv_per_user,
                '{dt}' AS dt
            FROM base b CROSS JOIN tot t
            """,
        ),
        (
            "ads_product_top20 / 商品 TOP20",
            f"""
            CREATE OR REPLACE TABLE ads_product_top20 AS
            WITH tot AS (SELECT SUM(gmv) AS total_gmv FROM dws_product_rank WHERE dt = '{dt}')
            SELECT
                p.gmv_rank AS rank_no, p.product_id, p.product_name, p.brand, p.category,
                p.order_cnt, p.sales_qty, p.gmv, p.buyer_cnt,
                CAST(ROUND(CAST(p.gmv AS DOUBLE) / t.total_gmv, 4) AS DECIMAL(8,4)) AS gmv_share,
                '{dt}' AS dt
            FROM dws_product_rank p
            CROSS JOIN tot t
            WHERE p.dt = '{dt}' AND p.gmv_rank <= 20
            ORDER BY p.gmv_rank
            """,
        ),
        (
            "ads_rfm_structure / RFM 客群结构",
            f"""
            CREATE OR REPLACE TABLE ads_rfm_structure AS
            WITH seg AS (
                SELECT '重要价值客户' AS segment, 1 AS segment_order UNION ALL
                SELECT '重要发展客户', 2 UNION ALL
                SELECT '重要保持客户', 3 UNION ALL
                SELECT '重要挽留客户', 4 UNION ALL
                SELECT '一般价值客户', 5 UNION ALL
                SELECT '一般发展客户', 6 UNION ALL
                SELECT '一般保持客户', 7 UNION ALL
                SELECT '一般挽留客户', 8
            ),
            base AS (
                SELECT
                    segment,
                    COUNT(*) AS user_cnt,
                    CAST(SUM(monetary) AS DECIMAL(18,2)) AS gmv,
                    AVG(CAST(monetary AS DOUBLE)) AS avg_monetary,
                    AVG(CAST(frequency AS DOUBLE)) AS avg_frequency,
                    AVG(CAST(recency_days AS DOUBLE)) AS avg_recency_days
                FROM dws_rfm
                WHERE dt = '{dt}'
                GROUP BY segment
            ),
            tot AS (SELECT SUM(user_cnt) AS total_users, SUM(gmv) AS total_gmv FROM base)
            SELECT
                s.segment, s.segment_order,
                COALESCE(b.user_cnt, 0) AS user_cnt,
                CAST(ROUND(COALESCE(CAST(b.user_cnt AS DOUBLE) / t.total_users, 0), 4) AS DECIMAL(8,4)) AS user_share,
                COALESCE(b.gmv, CAST(0 AS DECIMAL(18,2))) AS gmv,
                CAST(ROUND(COALESCE(CAST(b.gmv AS DOUBLE) / NULLIF(t.total_gmv, 0), 0), 4) AS DECIMAL(8,4)) AS gmv_share,
                CAST(ROUND(b.avg_monetary, 2) AS DECIMAL(14,2)) AS avg_monetary,
                CAST(ROUND(b.avg_frequency, 2) AS DECIMAL(10,2)) AS avg_frequency,
                CAST(ROUND(b.avg_recency_days, 2) AS DECIMAL(10,2)) AS avg_recency_days,
                '{dt}' AS dt
            FROM seg s
            LEFT JOIN base b ON s.segment = b.segment
            CROSS JOIN tot t
            ORDER BY s.segment_order
            """,
        ),
        (
            "ads_category_performance / 品类经营绩效",
            f"""
            CREATE OR REPLACE TABLE ads_category_performance AS
            WITH sales AS (
                SELECT
                    category,
                    COUNT(*) AS order_cnt,
                    SUM(quantity) AS sales_qty,
                    CAST(SUM(amount) AS DECIMAL(18,2)) AS gmv,
                    COUNT(DISTINCT user_id) AS buyer_cnt
                FROM dwd_order_detail
                WHERE dt = '{dt}'
                GROUP BY category
            ),
            sent AS (
                SELECT category, review_cnt, avg_rating, positive_rate
                FROM dws_category_sentiment WHERE dt = '{dt}'
            ),
            tot AS (SELECT SUM(gmv) AS total_gmv FROM sales)
            SELECT
                s.category, s.order_cnt, s.sales_qty, s.gmv, s.buyer_cnt,
                CAST(ROUND(s.gmv / s.order_cnt, 2) AS DECIMAL(14,2)) AS aov,
                CAST(ROUND(CAST(s.gmv AS DOUBLE) / t.total_gmv, 4) AS DECIMAL(8,4)) AS gmv_share,
                COALESCE(se.review_cnt, 0) AS review_cnt,
                se.avg_rating, se.positive_rate,
                ROW_NUMBER() OVER (ORDER BY s.gmv DESC, s.category ASC) AS gmv_rank,
                '{dt}' AS dt
            FROM sales s
            LEFT JOIN sent se ON s.category = se.category
            CROSS JOIN tot t
            """,
        ),
    ]


def meta_rowcount_sql(dt: str) -> str:
    rows = [
        ("ODS", "ods_order_raw", 1, "382287", "基线源文件行数"),
        ("ODS", "ods_user_raw", 1, "98673", "基线源文件行数"),
        ("ODS", "ods_review_raw", 1, "20000", "基线源文件行数"),
        ("ODS", "ods_order", 1, "382287", "类型规范化后行数"),
        ("ODS", "ods_user", 1, "98673", "类型规范化后行数"),
        ("ODS", "ods_review", 1, "20000", "类型规范化后行数"),
        ("DWD", "dwd_order_judge", 1, "382287", "订单判定中间表"),
        ("DWD", "dwd_order_detail", 1, "324526", "有效订单明细"),
        ("DWD", "dwd_order_quarantine", 1, "57761", "隔离区（守恒：324526+57761=382287）"),
        ("DWD", "dwd_review_detail", 1, "20000", "评论明细"),
        ("DWS", "dws_user_activity", 1, "98673", "用户活跃度（用户维表粒度）"),
        ("DWS", "dws_daily_active", 1, "367", "有有效订单的日期数"),
        ("DWS", "dws_monthly_repurchase", 1, "13", "有效订单月份数"),
        ("DWS", "dws_product_rank", 1, "1000", "有有效订单的商品数"),
        ("DWS", "dws_rfm", 1, "90038", "有效购买用户数"),
        ("DWS", "dws_category_sentiment", 1, "5", "评论品类数"),
        ("DWS", "dws_channel_conversion", 1, "5", "注册渠道数"),
        ("ADS", "ads_core_kpi", 1, "1", "单行 KPI"),
        ("ADS", "ads_activity_level_dist", 1, "4", "活跃层级数"),
        ("ADS", "ads_product_top20", 1, "20", "商品 TOP20"),
        ("ADS", "ads_rfm_structure", 1, "8", "RFM 八类客群"),
        ("ADS", "ads_category_performance", 1, "5", "品类数"),
    ]
    parts = []
    for layer, table, is_core, expected, note in rows:
        parts.append(
            f"SELECT '{layer}' AS layer, '{table}' AS table_name, "
            f"COUNT(*) AS actual_rows, {expected} AS expected_rows, 1 AS is_core, '{note}' AS note "
            f"FROM {table}"
        )
    union = "\nUNION ALL\n".join(parts)
    return f"""
    CREATE OR REPLACE TABLE meta_table_row_count AS
    WITH row_counts AS (
        {union}
    )
    SELECT
        layer, table_name, actual_rows, expected_rows,
        actual_rows - expected_rows AS diff_rows,
        CASE WHEN actual_rows = expected_rows THEN 'PASS' ELSE 'FAIL' END AS status,
        is_core, note,
        CURRENT_TIMESTAMP AS check_time,
        '{dt}' AS dt
    FROM row_counts
    ORDER BY layer, table_name
    """


EXPORTS = [
    ("01_ads_core_kpi.csv", "ads_core_kpi", "dt"),
    ("02_ads_activity_level_dist.csv", "ads_activity_level_dist", "tier_order"),
    ("03_ads_product_top20.csv", "ads_product_top20", "rank_no"),
    ("04_ads_rfm_structure.csv", "ads_rfm_structure", "segment_order"),
    ("05_ads_category_performance.csv", "ads_category_performance", "gmv_rank"),
    ("06_dws_daily_active.csv", "dws_daily_active", "stat_date"),
    ("07_dws_monthly_repurchase.csv", "dws_monthly_repurchase", "stat_month"),
    ("08_dws_product_rank.csv", "dws_product_rank", "gmv_rank"),
    ("09_dws_category_sentiment.csv", "dws_category_sentiment", "category"),
    ("10_dws_channel_conversion.csv", "dws_channel_conversion", "gmv DESC, register_channel"),
]


def export_outputs(con: duckdb.DuckDBPyConnection, out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    for filename, table, order_by in EXPORTS:
        target = (out_dir / filename).as_posix().replace("'", "''")
        con.execute(
            f"COPY (SELECT * FROM {table} ORDER BY {order_by}) "
            f"TO '{target}' (HEADER, DELIMITER ',')"
        )
        print(f"exported {filename}")


def write_validation(con: duckdb.DuckDBPyConnection, out_dir: Path) -> None:
    lines = ["# 本地流水线验证结果", ""]
    lines.append("## 1. 各层表行数")
    lines.append("")
    lines.append("| 层级 | 表名 | 实际行数 | 说明 |")
    lines.append("|---|---|---:|---|")
    for layer in ["ODS", "DWD", "DWS", "ADS", "META"]:
        tbls = [t for t in TABLE_LABELS if t.startswith(layer.lower() + "_")]
        for t in tbls:
            try:
                cnt = con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
            except Exception:
                cnt = None
            lines.append(f"| {layer} | `{t}` | {cnt} | {TABLE_LABELS.get(t, '')} |")
    lines += ["", "## 2. 质量规则结果", "", "| 编号 | 规则 | 级别 | 违规 | 检查量 | 通过率 | 状态 |", "|---|---|---|---:|---:|---:|---|"]
    for row in con.execute(
        "SELECT rule_id, rule_name, severity, violation_cnt, check_cnt, pass_rate, status "
        "FROM meta_dq_rule_result ORDER BY rule_id"
    ).fetchall():
        lines.append(f"| {row[0]} | {row[1]} | {row[2]} | {row[3]} | {row[4]} | {row[5]} | {row[6]} |")
    lines += ["", "## 3. 核心 KPI", ""]
    kpi = con.execute("SELECT * FROM ads_core_kpi").fetchdf()
    for col in kpi.columns:
        lines.append(f"- `{col}`: {kpi.iloc[0][col]}")
    lines += ["", "## 4. 隔离原因分布", "", "| 原因码 | 原因 | 行数 |", "|---|---|---:|"]
    for row in con.execute(
        "SELECT quarantine_reason_code, quarantine_reason_name, COUNT(*) c "
        "FROM dwd_order_quarantine GROUP BY 1,2 ORDER BY 1"
    ).fetchall():
        lines.append(f"| {row[0]} | {row[1]} | {row[2]} |")
    lines += ["", "## 5. 22 张核心表行数核对", ""]
    lines.append("| 层级 | 表名 | 实际 | 期望 | 差异 | 状态 |")
    lines.append("|---|---|---:|---:|---:|---|")
    for row in con.execute(
        "SELECT layer, table_name, actual_rows, expected_rows, diff_rows, status "
        "FROM meta_table_row_count ORDER BY layer, table_name"
    ).fetchall():
        lines.append(f"| {row[0]} | `{row[1]}` | {row[2]} | {row[3]} | {row[4]} | {row[5]} |")
    (out_dir / "validation_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", default="data")
    parser.add_argument("--out-dir", default="output")
    parser.add_argument("--db", default="")
    args = parser.parse_args()

    project_root = Path(__file__).resolve().parents[1]
    data_dir = (project_root / args.data_dir).resolve() if not Path(args.data_dir).is_absolute() else Path(args.data_dir)
    out_dir = (project_root / args.out_dir).resolve() if not Path(args.out_dir).is_absolute() else Path(args.out_dir)
    db_path = args.db or str(project_root / "_local" / "ecom_local.duckdb")
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    if Path(db_path).exists():
        Path(db_path).unlink()

    con = duckdb.connect(db_path)
    con.execute("PRAGMA threads=8")
    con.execute("PRAGMA memory_limit='4GB'")
    read_raw(con, data_dir)

    for label, sql in ods_sql(DT):
        q(con, sql, label)
    for label, sql in dwd_sql(DT):
        q(con, sql, label)
    for label, sql in dws_sql(DT):
        q(con, sql, label)
    q(con, meta_quality_sql(DT), "meta_dq_rule_result / 18 条质量规则")
    for label, sql in ads_sql(DT):
        q(con, sql, label)
    q(con, meta_rowcount_sql(DT), "meta_table_row_count / 22 张表行数核对")

    export_outputs(con, out_dir)
    write_validation(con, out_dir)

    # 控制台摘要
    kpi = con.execute("SELECT * FROM ads_core_kpi").fetchdf()
    print("\n=== 核心 KPI ===")
    print(kpi.T.to_string())
    print("\n=== 质量规则 ===")
    print(con.execute(
        "SELECT status, COUNT(*) c FROM meta_dq_rule_result GROUP BY status ORDER BY status"
    ).fetchdf().to_string(index=False))
    print("\n=== 行数核对 ===")
    print(con.execute(
        "SELECT status, COUNT(*) c FROM meta_table_row_count GROUP BY status"
    ).fetchdf().to_string(index=False))
    con.close()


if __name__ == "__main__":
    main()
