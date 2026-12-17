-- DWS 层汇总：只读 DWD/ODS 维度与明细，面向 7 个分析主题
USE ecom_dw;

-- =====================================================================
-- 1. 用户活跃度（grain: user_id）
--    活跃层级：按距基线日期的最近一次有效购买天数划分
--    高活跃 <=30 天；中活跃 31~90 天；低活跃 91~180 天；沉睡 >180 天或从未有效购买
-- =====================================================================
INSERT OVERWRITE TABLE dws_user_activity
SELECT
    user_id,
    gender,
    age,
    register_channel,
    register_time,
    user_province_name,
    user_region_level,
    click_count,
    cart_count,
    ord_cnt AS order_cnt,
    ord_amount AS order_amount,
    last_order_date,
    recency_days,
    CASE WHEN ord_cnt > 0 THEN 1 ELSE 0 END AS buyer_flag,
    CASE WHEN recency_days IS NULL THEN '沉睡'
         WHEN recency_days <= 30 THEN '高活跃'
         WHEN recency_days <= 90 THEN '中活跃'
         WHEN recency_days <= 180 THEN '低活跃'
         ELSE '沉睡' END AS activity_tier,
    '${hivevar:dt}' AS dt
FROM dwd_user_dim
WHERE dt = '${hivevar:dt}';

-- =====================================================================
-- 2. 日活趋势（grain: stat_date）
--    日活口径：当日有至少一笔有效订单的去重用户数（active_users）
-- =====================================================================
INSERT OVERWRITE TABLE dws_daily_active
SELECT
    order_date AS stat_date,
    COUNT(DISTINCT user_id) AS active_users,
    COUNT(*) AS order_cnt,
    CAST(SUM(amount) AS DECIMAL(18,2)) AS gmv,
    CAST(ROUND(SUM(amount) / COUNT(*), 2) AS DECIMAL(14,2)) AS aov,
    '${hivevar:dt}' AS dt
FROM dwd_order_detail
WHERE dt = '${hivevar:dt}'
GROUP BY order_date;

-- =====================================================================
-- 3. 月度复购（grain: stat_month）
--    月度复购率 = 当月有效订单数 >= 2 的购买用户数 / 当月购买用户数
--    dt 所在月份标记为部分月（本批为 2025-01，仅 1~2 日数据）
-- =====================================================================
WITH mu AS (
    SELECT
        SUBSTR(CAST(order_time AS STRING), 1, 7) AS stat_month,
        user_id,
        COUNT(*) AS cnt
    FROM dwd_order_detail
    WHERE dt = '${hivevar:dt}'
    GROUP BY SUBSTR(CAST(order_time AS STRING), 1, 7), user_id
),
mb AS (
    SELECT
        stat_month,
        COUNT(*) AS buyer_cnt,
        SUM(CASE WHEN cnt >= 2 THEN 1 ELSE 0 END) AS repeat_buyer_cnt
    FROM mu
    GROUP BY stat_month
),
mo AS (
    SELECT
        SUBSTR(CAST(order_time AS STRING), 1, 7) AS stat_month,
        COUNT(*) AS order_cnt,
        SUM(amount) AS gmv
    FROM dwd_order_detail
    WHERE dt = '${hivevar:dt}'
    GROUP BY SUBSTR(CAST(order_time AS STRING), 1, 7)
)
INSERT OVERWRITE TABLE dws_monthly_repurchase
SELECT
    mb.stat_month,
    mb.buyer_cnt,
    mb.repeat_buyer_cnt,
    CAST(ROUND(CAST(mb.repeat_buyer_cnt AS DOUBLE) / mb.buyer_cnt, 4) AS DECIMAL(8,4)) AS repurchase_rate,
    mo.order_cnt,
    CAST(mo.gmv AS DECIMAL(18,2)) AS gmv,
    CAST(ROUND(mo.gmv / mo.order_cnt, 2) AS DECIMAL(14,2)) AS aov,
    CASE WHEN mb.stat_month = SUBSTR('${hivevar:dt}', 1, 7) THEN 1 ELSE 0 END AS is_partial_month,
    '${hivevar:dt}' AS dt
FROM mb
JOIN mo ON mb.stat_month = mo.stat_month;

-- =====================================================================
-- 4. 商品排行（grain: product_id）
--    gmv_rank 按 GMV 降序；qty_rank 按销量降序；同值用 product_id 打破平局
-- =====================================================================
WITH agg AS (
    SELECT
        product_id,
        COUNT(*) AS order_cnt,
        SUM(quantity) AS sales_qty,
        CAST(SUM(amount) AS DECIMAL(18,2)) AS gmv,
        COUNT(DISTINCT user_id) AS buyer_cnt
    FROM dwd_order_detail
    WHERE dt = '${hivevar:dt}'
    GROUP BY product_id
),
joined AS (
    SELECT
        a.product_id,
        p.product_name,
        p.brand,
        p.category,
        p.price AS list_price,
        a.order_cnt,
        a.sales_qty,
        a.gmv,
        a.buyer_cnt
    FROM agg a
    JOIN dwd_product_dim p ON a.product_id = p.product_id AND p.dt = '${hivevar:dt}'
)
INSERT OVERWRITE TABLE dws_product_rank
SELECT
    product_id,
    product_name,
    brand,
    category,
    list_price,
    order_cnt,
    sales_qty,
    gmv,
    buyer_cnt,
    ROW_NUMBER() OVER (ORDER BY gmv DESC, product_id ASC) AS gmv_rank,
    ROW_NUMBER() OVER (ORDER BY sales_qty DESC, product_id ASC) AS qty_rank,
    '${hivevar:dt}' AS dt
FROM joined;

-- =====================================================================
-- 5. RFM 分层（grain: user_id，限定有效购买用户）
--    R：距基线日期的最近购买天数，<=25/47/73/118 分别打 5/4/3/2 分，否则 1 分
--    F：有效订单数，>=6 得 5 分；4~5 得 4；3 得 3；2 得 2；1 得 1
--    M：有效订单金额，>=10687.61/5718.09/1405.38/489.97 分别得 5/4/3/2 分，否则 1 分
--    阈值取自本批购买用户的五分位；R 分数越高越近期，F/M 越高越活跃/高价值
--    高价值判定：对应分数 >=4
-- =====================================================================
WITH buyer AS (
    SELECT
        user_id,
        MAX(order_date) AS last_order_date,
        COUNT(*) AS frequency,
        CAST(SUM(amount) AS DECIMAL(18,2)) AS monetary
    FROM dwd_order_detail
    WHERE dt = '${hivevar:dt}'
    GROUP BY user_id
),
scored AS (
    SELECT
        *,
        DATEDIFF('${hivevar:dt}', CAST(last_order_date AS STRING)) AS recency_days,
        CASE WHEN DATEDIFF('${hivevar:dt}', CAST(last_order_date AS STRING)) <= 25 THEN 5
             WHEN DATEDIFF('${hivevar:dt}', CAST(last_order_date AS STRING)) <= 47 THEN 4
             WHEN DATEDIFF('${hivevar:dt}', CAST(last_order_date AS STRING)) <= 73 THEN 3
             WHEN DATEDIFF('${hivevar:dt}', CAST(last_order_date AS STRING)) <= 118 THEN 2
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
INSERT OVERWRITE TABLE dws_rfm
SELECT
    user_id,
    last_order_date,
    recency_days,
    frequency,
    monetary,
    r_score,
    f_score,
    m_score,
    CONCAT(CAST(r_score AS STRING), CAST(f_score AS STRING), CAST(m_score AS STRING)) AS rfm_score,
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
    '${hivevar:dt}' AS dt
FROM scored;

-- =====================================================================
-- 6. 品类情感（grain: category）
--    品类来自评论 content 的前缀（品类｜正文），评分 1~5；
--    正面 = 4~5 星，中性 = 3 星，负面 = 1~2 星
-- =====================================================================
WITH base AS (
    SELECT
        review_category AS category,
        rating,
        sentiment
    FROM dwd_review_detail
    WHERE dt = '${hivevar:dt}' AND order_exists = 1 AND rating BETWEEN 1 AND 5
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
INSERT OVERWRITE TABLE dws_category_sentiment
SELECT
    category,
    review_cnt,
    CAST(ROUND(avg_rating, 2) AS DECIMAL(6,2)) AS avg_rating,
    positive_cnt,
    neutral_cnt,
    negative_cnt,
    CAST(ROUND(CAST(positive_cnt AS DOUBLE) / review_cnt, 4) AS DECIMAL(8,4)) AS positive_rate,
    CAST(ROUND(CAST(neutral_cnt AS DOUBLE) / review_cnt, 4) AS DECIMAL(8,4)) AS neutral_rate,
    CAST(ROUND(CAST(negative_cnt AS DOUBLE) / review_cnt, 4) AS DECIMAL(8,4)) AS negative_rate,
    '${hivevar:dt}' AS dt
FROM agg;

-- =====================================================================
-- 7. 渠道转化（grain: register_channel）
--    注册用户 -> 有效购买用户 -> 复购用户；
--    另给出累计行为口径：点击->加购、加购->下单（点击/加购次数取用户表累计值）
-- =====================================================================
WITH order_agg AS (
    SELECT
        user_id,
        COUNT(*) AS order_cnt,
        CAST(SUM(amount) AS DECIMAL(18,2)) AS order_amount
    FROM dwd_order_detail
    WHERE dt = '${hivevar:dt}'
    GROUP BY user_id
),
user_base AS (
    SELECT
        u.user_id,
        u.register_channel,
        u.click_count,
        u.cart_count,
        COALESCE(o.order_cnt, 0) AS order_cnt,
        COALESCE(o.order_amount, CAST(0 AS DECIMAL(18,2))) AS order_amount
    FROM dwd_user_dim u
    LEFT JOIN order_agg o ON u.user_id = o.user_id
    WHERE u.dt = '${hivevar:dt}'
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
INSERT OVERWRITE TABLE dws_channel_conversion
SELECT
    a.register_channel,
    a.register_users,
    a.click_users,
    a.cart_users,
    a.buyer_users,
    a.repeat_buyers,
    a.order_cnt,
    CAST(a.gmv AS DECIMAL(18,2)) AS gmv,
    CAST(ROUND(CAST(a.gmv AS DOUBLE) / t.total_gmv, 4) AS DECIMAL(8,4)) AS gmv_share,
    CAST(ROUND(CAST(a.buyer_users AS DOUBLE) / a.register_users, 4) AS DECIMAL(8,4)) AS purchase_rate,
    CAST(ROUND(CAST(a.repeat_buyers AS DOUBLE) / NULLIF(a.buyer_users, 0), 4) AS DECIMAL(8,4)) AS repeat_rate,
    CAST(ROUND(CAST(a.total_carts AS DOUBLE) / NULLIF(a.total_clicks, 0), 4) AS DECIMAL(8,4)) AS click_to_cart_rate,
    CAST(ROUND(CAST(a.order_cnt AS DOUBLE) / NULLIF(a.total_carts, 0), 4) AS DECIMAL(8,4)) AS cart_to_order_rate,
    CAST(ROUND(CAST(a.total_clicks AS DOUBLE) / a.register_users, 2) AS DECIMAL(14,2)) AS avg_clicks,
    CAST(ROUND(CAST(a.total_carts AS DOUBLE) / a.register_users, 2) AS DECIMAL(14,2)) AS avg_carts,
    CAST(ROUND(a.gmv / a.register_users, 2) AS DECIMAL(14,2)) AS arpu,
    '${hivevar:dt}' AS dt
FROM agg a
CROSS JOIN tot t;
