-- ADS 层结果：面向看板的 5 张应用表
-- 依赖：DWD 明细/维度、DWS 主题表、META 质量规则结果（核心 KPI 的质量得分）
USE ecom_dw;

-- =====================================================================
-- 1. 核心 KPI（单行）
--    GMV=有效订单 amount 合计；有效订单=Paid/Shipped/Delivered 且不在隔离区；
--    AOV=GMV/有效订单数；ARPU=GMV/有效购买用户数；
--    复购率=有效订单数>=2 的购买用户数/有效购买用户数；
--    好评率=评分>=4 的评论数/全部评论数；
--    dq_pass_rate=严格 PASS 规则数/规则总数；dq_accept_rate=(PASS+WARN)/规则总数。
-- =====================================================================
WITH o AS (
    SELECT COUNT(*) AS source_order_cnt
    FROM ods_order
    WHERE dt = '${hivevar:dt}'
),
d AS (
    SELECT
        COUNT(*) AS valid_order_cnt,
        COUNT(DISTINCT user_id) AS buyer_cnt,
        CAST(SUM(amount) AS DECIMAL(18,2)) AS gmv,
        MIN(order_date) AS order_start_date,
        MAX(order_date) AS order_end_date
    FROM dwd_order_detail
    WHERE dt = '${hivevar:dt}'
),
qu AS (
    SELECT COUNT(*) AS quarantined_order_cnt
    FROM dwd_order_quarantine
    WHERE dt = '${hivevar:dt}'
),
rep AS (
    SELECT COUNT(*) AS repurchase_buyer_cnt
    FROM (
        SELECT user_id
        FROM dwd_order_detail
        WHERE dt = '${hivevar:dt}'
        GROUP BY user_id
        HAVING COUNT(*) >= 2
    ) t
),
rv AS (
    SELECT
        COUNT(*) AS review_cnt,
        CAST(ROUND(AVG(CAST(rating AS DOUBLE)), 2) AS DECIMAL(6,2)) AS avg_rating,
        SUM(CASE WHEN rating >= 4 THEN 1 ELSE 0 END) AS good_review_cnt
    FROM dwd_review_detail
    WHERE dt = '${hivevar:dt}'
),
mq AS (
    SELECT
        COUNT(*) AS dq_rule_cnt,
        SUM(CASE WHEN status = 'PASS' THEN 1 ELSE 0 END) AS dq_pass_cnt,
        SUM(CASE WHEN status = 'WARN' THEN 1 ELSE 0 END) AS dq_warn_cnt,
        SUM(CASE WHEN status = 'FAIL' THEN 1 ELSE 0 END) AS dq_fail_cnt
    FROM meta_dq_rule_result
    WHERE dt = '${hivevar:dt}'
)
INSERT OVERWRITE TABLE ads_core_kpi
SELECT
    '${hivevar:dt}' AS dt,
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
    rv.review_cnt,
    rv.avg_rating,
    CAST(rv.good_review_cnt AS BIGINT) AS good_review_cnt,
    CAST(ROUND(CAST(rv.good_review_cnt AS DOUBLE) / rv.review_cnt, 4) AS DECIMAL(8,4)) AS good_review_rate,
    mq.dq_rule_cnt,
    CAST(mq.dq_pass_cnt AS BIGINT) AS dq_pass_cnt,
    CAST(mq.dq_warn_cnt AS BIGINT) AS dq_warn_cnt,
    CAST(mq.dq_fail_cnt AS BIGINT) AS dq_fail_cnt,
    CAST(ROUND(CAST(mq.dq_pass_cnt AS DOUBLE) / mq.dq_rule_cnt, 4) AS DECIMAL(8,4)) AS dq_pass_rate,
    CAST(ROUND(CAST(mq.dq_pass_cnt + mq.dq_warn_cnt AS DOUBLE) / mq.dq_rule_cnt, 4) AS DECIMAL(8,4)) AS dq_accept_rate,
    d.order_start_date,
    d.order_end_date
FROM o
CROSS JOIN d
CROSS JOIN qu
CROSS JOIN rep
CROSS JOIN rv
CROSS JOIN mq;

-- =====================================================================
-- 2. 活跃层级分布
-- =====================================================================
WITH base AS (
    SELECT
        activity_tier,
        COUNT(*) AS user_cnt,
        SUM(buyer_flag) AS buyer_cnt,
        SUM(order_cnt) AS order_cnt,
        CAST(SUM(order_amount) AS DECIMAL(18,2)) AS gmv
    FROM dws_user_activity
    WHERE dt = '${hivevar:dt}'
    GROUP BY activity_tier
),
tot AS (
    SELECT SUM(user_cnt) AS total_users, SUM(gmv) AS total_gmv FROM base
)
INSERT OVERWRITE TABLE ads_activity_level_dist
SELECT
    b.activity_tier,
    CASE b.activity_tier WHEN '高活跃' THEN 1 WHEN '中活跃' THEN 2 WHEN '低活跃' THEN 3 ELSE 4 END AS tier_order,
    b.user_cnt,
    CAST(ROUND(CAST(b.user_cnt AS DOUBLE) / t.total_users, 4) AS DECIMAL(8,4)) AS user_share,
    CAST(b.buyer_cnt AS BIGINT) AS buyer_cnt,
    CAST(b.order_cnt AS BIGINT) AS order_cnt,
    b.gmv,
    CAST(ROUND(CAST(b.gmv AS DOUBLE) / NULLIF(t.total_gmv, 0), 4) AS DECIMAL(8,4)) AS gmv_share,
    CAST(ROUND(b.gmv / b.user_cnt, 2) AS DECIMAL(14,2)) AS avg_gmv_per_user,
    '${hivevar:dt}' AS dt
FROM base b
CROSS JOIN tot t;

-- =====================================================================
-- 3. 商品 TOP20（按 GMV）
-- =====================================================================
WITH tot AS (
    SELECT SUM(gmv) AS total_gmv
    FROM dws_product_rank
    WHERE dt = '${hivevar:dt}'
)
INSERT OVERWRITE TABLE ads_product_top20
SELECT
    p.gmv_rank AS rank_no,
    p.product_id,
    p.product_name,
    p.brand,
    p.category,
    p.order_cnt,
    p.sales_qty,
    p.gmv,
    p.buyer_cnt,
    CAST(ROUND(CAST(p.gmv AS DOUBLE) / t.total_gmv, 4) AS DECIMAL(8,4)) AS gmv_share,
    '${hivevar:dt}' AS dt
FROM dws_product_rank p
CROSS JOIN tot t
WHERE p.dt = '${hivevar:dt}' AND p.gmv_rank <= 20
ORDER BY p.gmv_rank;

-- =====================================================================
-- 4. RFM 客群结构（固定输出 8 类，缺失类补 0）
-- =====================================================================
WITH seg AS (
    SELECT '重要价值客户' AS segment, 1 AS segment_order
    UNION ALL SELECT '重要发展客户', 2
    UNION ALL SELECT '重要保持客户', 3
    UNION ALL SELECT '重要挽留客户', 4
    UNION ALL SELECT '一般价值客户', 5
    UNION ALL SELECT '一般发展客户', 6
    UNION ALL SELECT '一般保持客户', 7
    UNION ALL SELECT '一般挽留客户', 8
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
    WHERE dt = '${hivevar:dt}'
    GROUP BY segment
),
tot AS (
    SELECT SUM(user_cnt) AS total_users, SUM(gmv) AS total_gmv FROM base
)
INSERT OVERWRITE TABLE ads_rfm_structure
SELECT
    s.segment,
    s.segment_order,
    COALESCE(b.user_cnt, 0) AS user_cnt,
    CAST(ROUND(COALESCE(CAST(b.user_cnt AS DOUBLE) / t.total_users, 0), 4) AS DECIMAL(8,4)) AS user_share,
    COALESCE(b.gmv, CAST(0 AS DECIMAL(18,2))) AS gmv,
    CAST(ROUND(COALESCE(CAST(b.gmv AS DOUBLE) / NULLIF(t.total_gmv, 0), 0), 4) AS DECIMAL(8,4)) AS gmv_share,
    CAST(ROUND(b.avg_monetary, 2) AS DECIMAL(14,2)) AS avg_monetary,
    CAST(ROUND(b.avg_frequency, 2) AS DECIMAL(10,2)) AS avg_frequency,
    CAST(ROUND(b.avg_recency_days, 2) AS DECIMAL(10,2)) AS avg_recency_days,
    '${hivevar:dt}' AS dt
FROM seg s
LEFT JOIN base b ON s.segment = b.segment
CROSS JOIN tot t
ORDER BY s.segment_order;

-- =====================================================================
-- 5. 品类经营绩效：销售指标 + 评论情感
-- =====================================================================
WITH sales AS (
    SELECT
        category,
        COUNT(*) AS order_cnt,
        SUM(quantity) AS sales_qty,
        CAST(SUM(amount) AS DECIMAL(18,2)) AS gmv,
        COUNT(DISTINCT user_id) AS buyer_cnt
    FROM dwd_order_detail
    WHERE dt = '${hivevar:dt}'
    GROUP BY category
),
sent AS (
    SELECT category, review_cnt, avg_rating, positive_rate
    FROM dws_category_sentiment
    WHERE dt = '${hivevar:dt}'
),
tot AS (
    SELECT SUM(gmv) AS total_gmv FROM sales
)
INSERT OVERWRITE TABLE ads_category_performance
SELECT
    s.category,
    s.order_cnt,
    s.sales_qty,
    s.gmv,
    s.buyer_cnt,
    CAST(ROUND(s.gmv / s.order_cnt, 2) AS DECIMAL(14,2)) AS aov,
    CAST(ROUND(CAST(s.gmv AS DOUBLE) / t.total_gmv, 4) AS DECIMAL(8,4)) AS gmv_share,
    COALESCE(se.review_cnt, 0) AS review_cnt,
    se.avg_rating,
    se.positive_rate,
    ROW_NUMBER() OVER (ORDER BY s.gmv DESC, s.category ASC) AS gmv_rank,
    '${hivevar:dt}' AS dt
FROM sales s
LEFT JOIN sent se ON s.category = se.category
CROSS JOIN tot t;
