-- META 层数据质量：18 条规则结果
-- 阻断级（BLOCKING）失败 -> 终止后续 ADS 产出；非阻断级（NON_BLOCKING）违规 -> WARN 并继续
-- 覆盖：完整性、唯一性、有效性、一致性、业务时序、枚举、守恒、下游校验
USE ecom_dw;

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
    FROM ods_order
    WHERE dt = '${hivevar:dt}'
),
m_ods_user AS (
    SELECT COUNT(*) AS c_ods_user FROM ods_user WHERE dt = '${hivevar:dt}'
),
m_ods_review AS (
    SELECT COUNT(*) AS c_ods_review FROM ods_review WHERE dt = '${hivevar:dt}'
),
m_detail AS (
    SELECT
        COUNT(*) AS c_detail,
        COUNT(DISTINCT order_id) AS c_detail_distinct_order,
        CAST(SUM(amount) AS DECIMAL(18,2)) AS c_detail_gmv,
        SUM(CASE WHEN order_time IS NULL OR launch_date IS NULL OR order_time < launch_date THEN 1 ELSE 0 END) AS c_detail_time_bad,
        SUM(CASE WHEN amount IS NULL OR expected_amount IS NULL OR ABS(amount - expected_amount) > 0.01 THEN 1 ELSE 0 END) AS c_detail_amount_bad
    FROM dwd_order_detail
    WHERE dt = '${hivevar:dt}'
),
m_quar AS (
    SELECT COUNT(*) AS c_quarantine FROM dwd_order_quarantine WHERE dt = '${hivevar:dt}'
),
m_prod AS (
    SELECT CAST(SUM(gmv) AS DECIMAL(18,2)) AS c_product_gmv
    FROM dws_product_rank
    WHERE dt = '${hivevar:dt}'
),
m_sent AS (
    SELECT SUM(review_cnt) AS c_sentiment_reviews
    FROM dws_category_sentiment
    WHERE dt = '${hivevar:dt}'
),
m_review AS (
    SELECT
        COUNT(*) AS c_review_detail,
        SUM(CASE WHEN rating IS NULL OR rating NOT BETWEEN 1 AND 5 THEN 1 ELSE 0 END) AS c_bad_rating,
        SUM(CASE WHEN order_exists = 0 OR order_time IS NULL OR review_time < order_time THEN 1 ELSE 0 END) AS c_review_bad
    FROM dwd_review_detail
    WHERE dt = '${hivevar:dt}'
),
m_user AS (
    SELECT
        COUNT(*) AS c_user_dim,
        SUM(CASE WHEN stat_mismatch_flag = 'Y' THEN 1 ELSE 0 END) AS c_user_mismatch,
        SUM(CASE WHEN is_times_consistent = 0 THEN 1 ELSE 0 END) AS c_user_times_mismatch,
        SUM(CASE WHEN is_amount_consistent = 0 THEN 1 ELSE 0 END) AS c_user_amount_mismatch,
        SUM(CASE WHEN is_last_time_consistent = 0 THEN 1 ELSE 0 END) AS c_user_last_mismatch
    FROM dwd_user_dim
    WHERE dt = '${hivevar:dt}'
),
m AS (
    SELECT
        o.c_ods_order,
        o.c_order_key_null,
        o.c_bad_status,
        o.c_bad_promo,
        o.c_order_time_null,
        o.c_bad_qty,
        o.c_bad_amount_price,
        o.c_naive_amount_bad,
        u.c_ods_user,
        rv.c_ods_review,
        d.c_detail,
        d.c_detail_distinct_order,
        d.c_detail_gmv,
        d.c_detail_time_bad,
        d.c_detail_amount_bad,
        q.c_quarantine,
        p.c_product_gmv,
        s.c_sentiment_reviews,
        dr.c_review_detail,
        dr.c_bad_rating,
        dr.c_review_bad,
        us.c_user_dim,
        us.c_user_mismatch,
        us.c_user_times_mismatch,
        us.c_user_amount_mismatch,
        us.c_user_last_mismatch
    FROM m_ods_order o
    CROSS JOIN m_ods_user u
    CROSS JOIN m_ods_review rv
    CROSS JOIN m_detail d
    CROSS JOIN m_quar q
    CROSS JOIN m_prod p
    CROSS JOIN m_sent s
    CROSS JOIN m_review dr
    CROSS JOIN m_user us
),
rules AS (
    SELECT 'DQ01' AS rule_id, 'ODS 订单行数核对' AS rule_name, '完整性' AS rule_group, 'ODS' AS layer,
           'ods_order' AS target_table, 'ODS 订单类型表行数应等于源文件基线 382,287 行' AS rule_desc,
           'BLOCKING' AS severity, CAST(1 AS BIGINT) AS check_cnt,
           CAST(CASE WHEN c_ods_order = 382287 THEN 0 ELSE 1 END AS BIGINT) AS violation_cnt,
           '382287' AS expected_value, CAST(c_ods_order AS STRING) AS actual_value,
           '入库无损检查；基线计数' AS remark
    FROM m
    UNION ALL
    SELECT 'DQ02', 'ODS 用户行数核对', '完整性', 'ODS', 'ods_user',
           'ODS 用户类型表行数应等于源文件基线 98,673 行', 'BLOCKING', CAST(1 AS BIGINT),
           CAST(CASE WHEN c_ods_user = 98673 THEN 0 ELSE 1 END AS BIGINT),
           '98673', CAST(c_ods_user AS STRING), '入库无损检查；基线计数'
    FROM m
    UNION ALL
    SELECT 'DQ03', 'ODS 评论行数核对', '完整性', 'ODS', 'ods_review',
           'ODS 评论类型表行数应等于源文件基线 20,000 行', 'BLOCKING', CAST(1 AS BIGINT),
           CAST(CASE WHEN c_ods_review = 20000 THEN 0 ELSE 1 END AS BIGINT),
           '20000', CAST(c_ods_review AS STRING), '入库无损检查；基线计数'
    FROM m
    UNION ALL
    SELECT 'DQ04', '订单主键/外键非空', '完整性', 'ODS', 'ods_order',
           'order_id、user_id、product_id 不得为空', 'BLOCKING', CAST(c_ods_order AS BIGINT),
           CAST(c_order_key_null AS BIGINT), '0', CAST(c_order_key_null AS STRING), '主键空进入隔离区 Q01'
    FROM m
    UNION ALL
    SELECT 'DQ05', '有效订单主键唯一', '唯一性', 'DWD', 'dwd_order_detail',
           'dwd_order_detail 中 order_id 必须唯一', 'BLOCKING', CAST(c_detail AS BIGINT),
           CAST(c_detail - c_detail_distinct_order AS BIGINT), '0',
           CAST(c_detail - c_detail_distinct_order AS STRING), '去重后主键唯一性'
    FROM m
    UNION ALL
    SELECT 'DQ06', '明细与隔离守恒', '守恒', 'DWD', 'dwd_order_detail',
           'dwd_order_detail 行数 + dwd_order_quarantine 行数 = ods_order 行数', 'BLOCKING', CAST(c_ods_order AS BIGINT),
           CAST(ABS(c_detail + c_quarantine - c_ods_order) AS BIGINT), '0',
           CAST(ABS(c_detail + c_quarantine - c_ods_order) AS STRING),
           CONCAT('detail=', CAST(c_detail AS STRING), ', quarantine=', CAST(c_quarantine AS STRING), ', ods=', CAST(c_ods_order AS STRING))
    FROM m
    UNION ALL
    SELECT 'DQ07', '商品 GMV 下游核对', '下游校验', 'DWS', 'dws_product_rank',
           'dws_product_rank.gmv 合计应等于 dwd_order_detail.amount 合计（误差≤0.01）', 'BLOCKING', CAST(1 AS BIGINT),
           CAST(CASE WHEN ABS(c_product_gmv - c_detail_gmv) <= 0.01 THEN 0 ELSE 1 END AS BIGINT), '0.00',
           CAST(ROUND(ABS(c_product_gmv - c_detail_gmv), 2) AS STRING), '商品维度汇总无损'
    FROM m
    UNION ALL
    SELECT 'DQ08', '品类评论数下游核对', '下游校验', 'DWS', 'dws_category_sentiment',
           'dws_category_sentiment.review_cnt 合计应等于 dwd_review_detail 行数', 'BLOCKING', CAST(1 AS BIGINT),
           CAST(CASE WHEN c_sentiment_reviews = c_review_detail THEN 0 ELSE 1 END AS BIGINT), '0',
           CAST(ABS(c_sentiment_reviews - c_review_detail) AS STRING), '评论全量进入情感汇总'
    FROM m
    UNION ALL
    SELECT 'DQ09', '订单状态枚举有效', '枚举', 'ODS', 'ods_order',
           'order_status 必须属于 Delivered/Shipped/Paid/Cancelled/Pending', 'NON_BLOCKING', CAST(c_ods_order AS BIGINT),
           CAST(c_bad_status AS BIGINT), '0', CAST(c_bad_status AS STRING), '非法状态进入隔离区 Q04'
    FROM m
    UNION ALL
    SELECT 'DQ10', '促销类型枚举有效', '枚举', 'ODS', 'ods_order',
           'promotion_type 必须属于 None/Coupon/FlashSale/FullDiscount', 'NON_BLOCKING', CAST(c_ods_order AS BIGINT),
           CAST(c_bad_promo AS BIGINT), '0', CAST(c_bad_promo AS STRING), '非法促销类型进入金额校验'
    FROM m
    UNION ALL
    SELECT 'DQ11', '下单/上架时间非空', '完整性', 'ODS', 'ods_order',
           'order_time 与 launch_date 不得为空', 'NON_BLOCKING', CAST(c_ods_order AS BIGINT),
           CAST(c_order_time_null AS BIGINT), '0', CAST(c_order_time_null AS STRING), '时间空进入隔离区 Q03'
    FROM m
    UNION ALL
    SELECT 'DQ12', '购买数量范围有效', '有效性', 'ODS', 'ods_order',
           'quantity 必须在 1~3 之间', 'NON_BLOCKING', CAST(c_ods_order AS BIGINT),
           CAST(c_bad_qty AS BIGINT), '0', CAST(c_bad_qty AS STRING), '数量异常记录进入隔离区'
    FROM m
    UNION ALL
    SELECT 'DQ13', '金额与单价为正', '有效性', 'ODS', 'ods_order',
           'amount > 0 且 price > 0', 'NON_BLOCKING', CAST(c_ods_order AS BIGINT),
           CAST(c_bad_amount_price AS BIGINT), '0', CAST(c_bad_amount_price AS STRING), '非正数金额/单价进入隔离区 Q08'
    FROM m
    UNION ALL
    SELECT 'DQ14', '有效订单时序合法', '业务时序', 'DWD', 'dwd_order_detail',
           'dwd_order_detail 中 order_time 不得早于 launch_date', 'BLOCKING', CAST(c_detail AS BIGINT),
           CAST(c_detail_time_bad AS BIGINT), '0', CAST(c_detail_time_bad AS STRING), '早于上架进入隔离区 Q07'
    FROM m
    UNION ALL
    SELECT 'DQ15', '有效订单金额符合促销折扣', '一致性', 'DWD', 'dwd_order_detail',
           'amount 应等于 ROUND(price*quantity*discount_rate,2)，允许±0.01舍入误差', 'BLOCKING', CAST(c_detail AS BIGINT),
           CAST(c_detail_amount_bad AS BIGINT), '0', CAST(c_detail_amount_bad AS STRING),
           CONCAT('说明：若直接按 amount<>price*quantity 比对会误报 ', CAST(c_naive_amount_bad AS STRING),
                  ' 条，全部为促销折扣（Coupon 0.90 / FlashSale 0.80 / FullDiscount 0.85）所致')
    FROM m
    UNION ALL
    SELECT 'DQ16', '用户源统计与明细一致性', '一致性', 'DWD', 'dwd_user_dim',
           '用户表累计购买次数/金额/最近购买时间应与有效订单明细重算结果一致', 'NON_BLOCKING', CAST(c_ods_user AS BIGINT),
           CAST(c_user_mismatch AS BIGINT), '0', CAST(c_user_mismatch AS STRING),
           CONCAT('重算口径与源表不一致；次数不一致=', CAST(c_user_times_mismatch AS STRING),
                  '，金额不一致=', CAST(c_user_amount_mismatch AS STRING),
                  '，最近购买时间不一致=', CAST(c_user_last_mismatch AS STRING),
                  '；已按明细重算并打标 stat_mismatch_flag=Y')
    FROM m
    UNION ALL
    SELECT 'DQ17', '评论评分范围有效', '有效性', 'DWD', 'dwd_review_detail',
           'rating 必须在 1~5 之间', 'NON_BLOCKING', CAST(c_ods_review AS BIGINT),
           CAST(c_bad_rating AS BIGINT), '0', CAST(c_bad_rating AS STRING), '评分无效评论不进入情感汇总'
    FROM m
    UNION ALL
    SELECT 'DQ18', '评论关联与时序合法', '业务时序', 'DWD', 'dwd_review_detail',
           '评论必须关联到订单，且 review_time 不得早于 order_time', 'NON_BLOCKING', CAST(c_ods_review AS BIGINT),
           CAST(c_review_bad AS BIGINT), '0', CAST(c_review_bad AS STRING), '关联失败/时间倒挂评论进入质量告警'
    FROM m
)
INSERT OVERWRITE TABLE meta_dq_rule_result
SELECT
    rule_id,
    rule_name,
    rule_group,
    layer,
    target_table,
    rule_desc,
    severity,
    check_cnt,
    violation_cnt,
    CAST(CASE WHEN check_cnt = 0 THEN 0
              ELSE ROUND(1.0 - CAST(violation_cnt AS DOUBLE) / check_cnt, 4) END AS DECIMAL(8,4)) AS pass_rate,
    expected_value,
    actual_value,
    CASE WHEN severity = 'BLOCKING'
         THEN CASE WHEN violation_cnt = 0 THEN 'PASS' ELSE 'FAIL' END
         ELSE CASE WHEN violation_cnt = 0 THEN 'PASS' ELSE 'WARN' END END AS status,
    remark,
    CURRENT_TIMESTAMP() AS check_time,
    '${hivevar:dt}' AS dt
FROM rules
ORDER BY rule_id;
