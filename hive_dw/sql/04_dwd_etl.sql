-- DWD 层加工：去重、维度关联、派生字段、有效性过滤、隔离区
USE ecom_dw;

-- =====================================================================
-- 1. 订单判定中间表
--    去重口径：同一 order_id 按 order_time 最新、launch_date 最新、amount 最大保留 rn=1；
--    8 类隔离原因按优先级取第一条：Q01 主键空 > Q02 重复 > Q03 时间空 > Q04 状态非法 >
--    Q05 取消 > Q06 待支付 > Q07 早于上架 > Q08 金额异常
--    金额异常口径：amount 与 ROUND(price*quantity*促销折扣,2) 比较，允许 ±0.01 舍入误差；
--    促销折扣：Coupon 0.90、FlashSale 0.80、FullDiscount 0.85、None 1.00。
--    （不能直接拿 amount 与 price*quantity 比，否则会把促销折扣误判为金额异常）
-- =====================================================================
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
    WHERE o.dt = '${hivevar:dt}'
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
INSERT OVERWRITE TABLE dwd_order_judge
SELECT
    order_id,
    user_id,
    product_id,
    order_time,
    CAST(order_time AS DATE) AS order_date,
    SUBSTR(CAST(order_time AS STRING), 1, 7) AS order_month,
    quantity,
    amount,
    payment_method,
    promotion_type,
    order_status,
    shipping_city,
    fulfillment_time,
    gender,
    age,
    user_province_name,
    product_name,
    brand,
    category,
    price,
    is_hot,
    launch_date,
    product_region_id,
    product_province_name,
    product_region_level,
    description,
    discount_rate,
    expected_amount,
    CAST(amount - expected_amount AS DECIMAL(14,2)) AS amount_diff,
    rn,
    flag_key_null,
    flag_duplicate,
    flag_time_null,
    flag_status_invalid,
    flag_cancelled,
    flag_pending,
    flag_before_launch,
    flag_amount_abnormal,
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
    etl_load_time,
    src_file,
    '${hivevar:dt}' AS dt
FROM prepared;

-- =====================================================================
-- 2. 有效订单明细：is_valid = 1
-- =====================================================================
INSERT OVERWRITE TABLE dwd_order_detail
SELECT
    order_id,
    user_id,
    product_id,
    order_time,
    order_date,
    order_month,
    CAST(SUBSTR(CAST(order_time AS STRING), 12, 2) AS INT) AS order_hour,
    quantity,
    amount,
    payment_method,
    promotion_type,
    order_status,
    shipping_city,
    fulfillment_time,
    gender,
    age,
    user_province_name,
    product_name,
    brand,
    category,
    price,
    is_hot,
    launch_date,
    product_region_id,
    product_province_name,
    product_region_level,
    description,
    discount_rate,
    expected_amount,
    CAST(ROUND(price * quantity, 2) AS DECIMAL(14,2)) AS gross_amount,
    CAST(ROUND(price * quantity - amount, 2) AS DECIMAL(14,2)) AS discount_amount,
    CASE WHEN promotion_type <> 'None' THEN 1 ELSE 0 END AS is_promotion,
    etl_load_time,
    src_file,
    '${hivevar:dt}' AS dt
FROM dwd_order_judge
WHERE dt = '${hivevar:dt}' AND is_valid = 1;

-- =====================================================================
-- 3. 订单隔离区：is_valid = 0，保留原因与关键上下文，不物理删除
-- =====================================================================
INSERT OVERWRITE TABLE dwd_order_quarantine
SELECT
    order_id,
    user_id,
    product_id,
    order_time,
    order_date,
    order_month,
    quantity,
    amount,
    payment_method,
    promotion_type,
    order_status,
    shipping_city,
    fulfillment_time,
    gender,
    age,
    user_province_name,
    product_name,
    brand,
    category,
    price,
    is_hot,
    launch_date,
    product_region_id,
    product_province_name,
    product_region_level,
    description,
    discount_rate,
    expected_amount,
    amount_diff,
    rn,
    quarantine_reason_code,
    quarantine_reason_name,
    CASE
        WHEN quarantine_reason_code = 'Q02' THEN CONCAT('重复记录，保留序号 rn=1，当前 rn=', CAST(rn AS STRING))
        WHEN quarantine_reason_code = 'Q07' THEN CONCAT('order_time=', CAST(order_time AS STRING), '; launch_date=', CAST(launch_date AS STRING))
        WHEN quarantine_reason_code = 'Q08' THEN CONCAT('amount=', CAST(amount AS STRING), '; expected_amount=', CAST(expected_amount AS STRING), '; diff=', CAST(amount_diff AS STRING))
        ELSE NULL
    END AS reason_detail,
    etl_load_time,
    src_file,
    '${hivevar:dt}' AS dt
FROM dwd_order_judge
WHERE dt = '${hivevar:dt}' AND is_valid = 0;

-- =====================================================================
-- 4. 用户维度：源统计保留；按有效订单明细重算并打一致性标记
--    重算口径：ord_cnt / ord_amount / last_order_time 均取 dwd_order_detail；
--    源表 total_purchase_times / total_purchase_amount / last_purchase_time 与重算不一致时
--    stat_mismatch_flag = 'Y'，下游统一使用重算列。
-- =====================================================================
WITH order_agg AS (
    SELECT
        user_id,
        COUNT(*) AS ord_cnt,
        CAST(SUM(amount) AS DECIMAL(18,2)) AS ord_amount,
        MAX(order_time) AS last_order_time
    FROM dwd_order_detail
    WHERE dt = '${hivevar:dt}'
    GROUP BY user_id
),
calc AS (
    SELECT
        u.user_id,
        u.user_name,
        u.gender,
        u.age,
        u.register_time,
        u.register_channel,
        u.user_region_id,
        u.user_province_name,
        u.user_region_level,
        u.user_province_population,
        u.user_province_gdp,
        u.total_purchase_times AS src_total_purchase_times,
        u.total_purchase_amount AS src_total_purchase_amount,
        u.last_purchase_time AS src_last_purchase_time,
        u.click_count,
        u.cart_count,
        COALESCE(o.ord_cnt, 0) AS ord_cnt,
        CAST(COALESCE(o.ord_amount, CAST(0 AS DECIMAL(18,2))) AS DECIMAL(18,2)) AS ord_amount,
        o.last_order_time,
        CAST(o.last_order_time AS DATE) AS last_order_date,
        CASE WHEN o.last_order_time IS NULL THEN NULL
             ELSE DATEDIFF('${hivevar:dt}', SUBSTR(CAST(o.last_order_time AS STRING), 1, 10)) END AS recency_days,
        CASE WHEN u.total_purchase_times = COALESCE(o.ord_cnt, 0) THEN 1 ELSE 0 END AS is_times_consistent,
        CASE WHEN ABS(CAST(u.total_purchase_amount AS DECIMAL(18,2)) - COALESCE(o.ord_amount, CAST(0 AS DECIMAL(18,2)))) <= 0.01
             THEN 1 ELSE 0 END AS is_amount_consistent,
        CASE WHEN COALESCE(CAST(o.last_order_time AS STRING), '') = COALESCE(CAST(u.last_purchase_time AS STRING), '')
             THEN 1 ELSE 0 END AS is_last_time_consistent,
        u.etl_load_time,
        u.src_file
    FROM ods_user u
    LEFT JOIN order_agg o ON u.user_id = o.user_id
    WHERE u.dt = '${hivevar:dt}'
)
INSERT OVERWRITE TABLE dwd_user_dim
SELECT
    user_id,
    user_name,
    gender,
    age,
    register_time,
    register_channel,
    user_region_id,
    user_province_name,
    user_region_level,
    user_province_population,
    user_province_gdp,
    src_total_purchase_times,
    src_total_purchase_amount,
    src_last_purchase_time,
    click_count,
    cart_count,
    ord_cnt,
    ord_amount,
    last_order_time,
    last_order_date,
    recency_days,
    is_times_consistent,
    is_amount_consistent,
    is_last_time_consistent,
    etl_load_time,
    src_file,
    CASE WHEN is_times_consistent = 1 AND is_amount_consistent = 1 AND is_last_time_consistent = 1
         THEN 'N' ELSE 'Y' END AS stat_mismatch_flag,
    '${hivevar:dt}' AS dt
FROM calc;

-- =====================================================================
-- 5. 商品维度：按 product_id 取属性（本批属性一致，取 MIN 保证确定性）
-- =====================================================================
INSERT OVERWRITE TABLE dwd_product_dim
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
    '${hivevar:dt}' AS dt
FROM ods_order
WHERE dt = '${hivevar:dt}' AND product_id IS NOT NULL
GROUP BY product_id;

-- =====================================================================
-- 6. 评论明细：解析 content 的半结构化前缀（品类｜正文），生成情感标签，校验订单关联
--    情感口径：rating >= 4 为 positive，=3 为 neutral，<=2 为 negative
--    评论进入品类情感汇总的口径：全部通过评分范围校验且能关联订单的评论
-- =====================================================================
WITH base AS (
    SELECT
        review_id,
        order_id,
        user_id,
        product_id,
        rating,
        content,
        review_time,
        CAST(review_time AS DATE) AS review_date,
        CASE WHEN INSTR(TRIM(content), '｜') > 0
             THEN TRIM(SUBSTR(TRIM(content), 1, INSTR(TRIM(content), '｜') - 1))
             ELSE '未分类' END AS review_category,
        CASE WHEN INSTR(TRIM(content), '｜') > 0
             THEN TRIM(SUBSTR(TRIM(content), INSTR(TRIM(content), '｜') + 1))
             ELSE TRIM(content) END AS review_body,
        images,
        tags,
        device_channel,
        device_os,
        helpful_count,
        etl_load_time,
        src_file
    FROM ods_review
    WHERE dt = '${hivevar:dt}'
),
orders AS (
    SELECT DISTINCT order_id, order_time, order_status
    FROM ods_order
    WHERE dt = '${hivevar:dt}'
),
valid_orders AS (
    SELECT DISTINCT order_id
    FROM dwd_order_detail
    WHERE dt = '${hivevar:dt}'
)
INSERT OVERWRITE TABLE dwd_review_detail
SELECT
    b.review_id,
    b.order_id,
    b.user_id,
    b.product_id,
    b.rating,
    b.content,
    b.review_time,
    b.review_date,
    b.review_category,
    b.review_body,
    b.images,
    b.tags,
    b.device_channel,
    b.device_os,
    b.helpful_count,
    b.etl_load_time,
    b.src_file,
    CASE WHEN b.rating >= 4 THEN 'positive'
         WHEN b.rating = 3 THEN 'neutral'
         WHEN b.rating <= 2 THEN 'negative'
         ELSE 'unknown' END AS sentiment,
    CASE WHEN o.order_id IS NOT NULL THEN 1 ELSE 0 END AS order_exists,
    CASE WHEN d.order_id IS NOT NULL THEN 1 ELSE 0 END AS order_valid,
    o.order_time,
    o.order_status,
    '${hivevar:dt}' AS dt
FROM base b
LEFT JOIN orders o ON b.order_id = o.order_id
LEFT JOIN valid_orders d ON b.order_id = d.order_id;
