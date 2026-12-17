-- META 层 DDL：18 条质量规则结果 + 22 张表行数核对
USE ecom_dw;

CREATE TABLE IF NOT EXISTS meta_dq_rule_result (
    `rule_id` STRING,
    `rule_name` STRING,
    `rule_group` STRING,
    `layer` STRING,
    `target_table` STRING,
    `rule_desc` STRING,
    `severity` STRING,
    `check_cnt` BIGINT,
    `violation_cnt` BIGINT,
    `pass_rate` DECIMAL(8,4),
    `expected_value` STRING,
    `actual_value` STRING,
    `status` STRING,
    `remark` STRING,
    `check_time` TIMESTAMP,
    `dt` STRING
)
COMMENT '18 条数据质量规则结果：规则分组、阻断级别、违规数、通过率、状态'
STORED AS ORC;

CREATE TABLE IF NOT EXISTS meta_table_row_count (
    `layer` STRING,
    `table_name` STRING,
    `actual_rows` BIGINT,
    `expected_rows` INT,
    `diff_rows` BIGINT,
    `status` STRING,
    `is_core` INT,
    `note` STRING,
    `check_time` TIMESTAMP,
    `dt` STRING
)
COMMENT '22 张核心表行数核对：实际行数与基线期望行数、差异与状态'
STORED AS ORC;

