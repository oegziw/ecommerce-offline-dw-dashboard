# 本地流水线验证结果

## 1. 各层表行数

| 层级 | 表名 | 实际行数 | 说明 |
|---|---|---:|---|
| ODS | `ods_order_raw` | 382287 | ODS 订单贴源文本表 |
| ODS | `ods_user_raw` | 98673 | ODS 用户贴源文本表 |
| ODS | `ods_review_raw` | 20000 | ODS 评论贴源文本表 |
| ODS | `ods_order` | 382287 | ODS 订单 ORC 分区表(dt) |
| ODS | `ods_user` | 98673 | ODS 用户 ORC 分区表(dt) |
| ODS | `ods_review` | 20000 | ODS 评论 ORC 分区表(dt) |
| DWD | `dwd_order_judge` | 382287 | DWD 订单判定中间表 |
| DWD | `dwd_order_detail` | 324526 | DWD 有效订单明细 |
| DWD | `dwd_order_quarantine` | 57761 | DWD 订单隔离区 |
| DWD | `dwd_user_dim` | 98673 | DWD 用户维度 |
| DWD | `dwd_product_dim` | 1000 | DWD 商品维度 |
| DWD | `dwd_review_detail` | 20000 | DWD 评论明细 |
| DWS | `dws_user_activity` | 98673 | DWS 用户活跃度 |
| DWS | `dws_daily_active` | 367 | DWS 日活趋势 |
| DWS | `dws_monthly_repurchase` | 13 | DWS 月度复购 |
| DWS | `dws_product_rank` | 1000 | DWS 商品排行 |
| DWS | `dws_rfm` | 90038 | DWS RFM 分层 |
| DWS | `dws_category_sentiment` | 5 | DWS 品类情感 |
| DWS | `dws_channel_conversion` | 5 | DWS 渠道转化 |
| ADS | `ads_core_kpi` | 1 | ADS 核心 KPI |
| ADS | `ads_activity_level_dist` | 4 | ADS 活跃层级分布 |
| ADS | `ads_product_top20` | 20 | ADS 商品 TOP20 |
| ADS | `ads_rfm_structure` | 8 | ADS RFM 客群结构 |
| ADS | `ads_category_performance` | 5 | ADS 品类经营绩效 |
| META | `meta_dq_rule_result` | 18 | META 数据质量规则结果 |
| META | `meta_table_row_count` | 22 | META 各层行数核对 |

## 2. 质量规则结果

| 编号 | 规则 | 级别 | 违规 | 检查量 | 通过率 | 状态 |
|---|---|---|---:|---:|---:|---|
| DQ01 | ODS 订单行数核对 | BLOCKING | 0 | 1 | 1.0000 | PASS |
| DQ02 | ODS 用户行数核对 | BLOCKING | 0 | 1 | 1.0000 | PASS |
| DQ03 | ODS 评论行数核对 | BLOCKING | 0 | 1 | 1.0000 | PASS |
| DQ04 | 订单主键/外键非空 | BLOCKING | 0 | 382287 | 1.0000 | PASS |
| DQ05 | 有效订单主键唯一 | BLOCKING | 0 | 324526 | 1.0000 | PASS |
| DQ06 | 明细与隔离守恒 | BLOCKING | 0 | 382287 | 1.0000 | PASS |
| DQ07 | 商品 GMV 下游核对 | BLOCKING | 0 | 1 | 1.0000 | PASS |
| DQ08 | 品类评论数下游核对 | BLOCKING | 0 | 1 | 1.0000 | PASS |
| DQ09 | 订单状态枚举有效 | NON_BLOCKING | 0 | 382287 | 1.0000 | PASS |
| DQ10 | 促销类型枚举有效 | NON_BLOCKING | 0 | 382287 | 1.0000 | PASS |
| DQ11 | 下单/上架时间非空 | NON_BLOCKING | 0 | 382287 | 1.0000 | PASS |
| DQ12 | 购买数量范围有效 | NON_BLOCKING | 0 | 382287 | 1.0000 | PASS |
| DQ13 | 金额与单价为正 | NON_BLOCKING | 0 | 382287 | 1.0000 | PASS |
| DQ14 | 有效订单时序合法 | BLOCKING | 0 | 324526 | 1.0000 | PASS |
| DQ15 | 有效订单金额符合促销折扣 | BLOCKING | 0 | 324526 | 1.0000 | PASS |
| DQ16 | 用户源统计与明细一致性 | NON_BLOCKING | 98673 | 98673 | 0.0000 | WARN |
| DQ17 | 评论评分范围有效 | NON_BLOCKING | 0 | 20000 | 1.0000 | PASS |
| DQ18 | 评论关联与时序合法 | NON_BLOCKING | 0 | 20000 | 1.0000 | PASS |

## 3. 核心 KPI

- `dt`: 2025-01-05
- `source_order_cnt`: 382287
- `valid_order_cnt`: 324526
- `quarantined_order_cnt`: 57761
- `quarantine_rate`: 0.1511
- `gmv`: 565810300.39
- `buyer_cnt`: 90038
- `aov`: 1743.5
- `arpu`: 6284.13
- `repurchase_buyer_cnt`: 74488
- `repurchase_rate`: 0.8273
- `review_cnt`: 20000
- `avg_rating`: 4.2
- `good_review_cnt`: 15969.0
- `good_review_rate`: 0.7984
- `dq_rule_cnt`: 18
- `dq_pass_cnt`: 17.0
- `dq_warn_cnt`: 1.0
- `dq_fail_cnt`: 0.0
- `dq_pass_rate`: 0.9444
- `dq_accept_rate`: 1.0
- `order_start_date`: 2024-01-02 00:00:00
- `order_end_date`: 2025-01-02 00:00:00

## 4. 隔离原因分布

| 原因码 | 原因 | 行数 |
|---|---|---:|
| Q05 | 取消 | 19265 |
| Q06 | 待支付 | 19222 |
| Q07 | 早于上架 | 19274 |

## 5. 22 张核心表行数核对

| 层级 | 表名 | 实际 | 期望 | 差异 | 状态 |
|---|---|---:|---:|---:|---|
| ADS | `ads_activity_level_dist` | 4 | 4 | 0 | PASS |
| ADS | `ads_category_performance` | 5 | 5 | 0 | PASS |
| ADS | `ads_core_kpi` | 1 | 1 | 0 | PASS |
| ADS | `ads_product_top20` | 20 | 20 | 0 | PASS |
| ADS | `ads_rfm_structure` | 8 | 8 | 0 | PASS |
| DWD | `dwd_order_detail` | 324526 | 324526 | 0 | PASS |
| DWD | `dwd_order_judge` | 382287 | 382287 | 0 | PASS |
| DWD | `dwd_order_quarantine` | 57761 | 57761 | 0 | PASS |
| DWD | `dwd_review_detail` | 20000 | 20000 | 0 | PASS |
| DWS | `dws_category_sentiment` | 5 | 5 | 0 | PASS |
| DWS | `dws_channel_conversion` | 5 | 5 | 0 | PASS |
| DWS | `dws_daily_active` | 367 | 367 | 0 | PASS |
| DWS | `dws_monthly_repurchase` | 13 | 13 | 0 | PASS |
| DWS | `dws_product_rank` | 1000 | 1000 | 0 | PASS |
| DWS | `dws_rfm` | 90038 | 90038 | 0 | PASS |
| DWS | `dws_user_activity` | 98673 | 98673 | 0 | PASS |
| ODS | `ods_order` | 382287 | 382287 | 0 | PASS |
| ODS | `ods_order_raw` | 382287 | 382287 | 0 | PASS |
| ODS | `ods_review` | 20000 | 20000 | 0 | PASS |
| ODS | `ods_review_raw` | 20000 | 20000 | 0 | PASS |
| ODS | `ods_user` | 98673 | 98673 | 0 | PASS |
| ODS | `ods_user_raw` | 98673 | 98673 | 0 | PASS |
