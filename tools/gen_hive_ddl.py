#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从本地 DuckDB 表的字段清单生成 Hive DDL 骨架（仅内部使用，生成后人工审阅）。"""
from __future__ import annotations

import duckdb
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "_local" / "ecom_local.duckdb"
OUT = ROOT / "hive_dw" / "sql"
OUT.mkdir(parents=True, exist_ok=True)

RAW = {
    "order": "orders",
    "user": "users",
    "review": "reviews",
}

TABLES = {
    "ODS": ["ods_order", "ods_user", "ods_review"],
    "DWD": ["dwd_order_judge", "dwd_order_detail", "dwd_order_quarantine", "dwd_user_dim", "dwd_product_dim", "dwd_review_detail"],
    "DWS": ["dws_user_activity", "dws_daily_active", "dws_monthly_repurchase", "dws_product_rank", "dws_rfm", "dws_category_sentiment", "dws_channel_conversion"],
    "ADS": ["ads_core_kpi", "ads_activity_level_dist", "ads_product_top20", "ads_rfm_structure", "ads_category_performance"],
    "META": ["meta_dq_rule_result", "meta_table_row_count"],
}

COMMENTS = {
    "ods_order_raw": "订单贴源文本表：保留原始字段，全部 STRING，按逗号分隔，跳过表头",
    "ods_user_raw": "用户贴源文本表：保留原始字段，全部 STRING，按逗号分隔，跳过表头",
    "ods_review_raw": "评论贴源文本表：保留原始字段，全部 STRING，按逗号分隔，跳过表头",
    "ods_order": "订单类型规范化 ORC 分区表：dt 为批次日期，附 etl_load_time 与 src_file",
    "ods_user": "用户类型规范化 ORC 分区表：dt 为批次日期，附 etl_load_time 与 src_file",
    "ods_review": "评论类型规范化 ORC 分区表：dt 为批次日期，附 etl_load_time 与 src_file",
    "dwd_order_judge": "订单判定中间表：主键去重序号、8 类隔离原因打标、金额按促销折扣校验",
    "dwd_order_detail": "有效订单明细：订单判定中 is_valid=1 的记录，附加毛额/折扣额/促销标记",
    "dwd_order_quarantine": "订单隔离区：保留被剔除记录及原因码，不物理删除",
    "dwd_user_dim": "用户维度：源统计与明细重算统计并存，stat_mismatch_flag 标记不一致",
    "dwd_product_dim": "商品维度：商品、品牌、品类、上架时间、商品产地等属性",
    "dwd_review_detail": "评论明细：解析评论前缀品类与正文，生成情感标签并校验订单关联",
    "dws_user_activity": "用户活跃度：每用户一行的购买、互动与活跃层级",
    "dws_daily_active": "日活趋势：每日有效购买用户数、订单数、GMV、客单价",
    "dws_monthly_repurchase": "月度复购：每月购买用户数、复购用户数、复购率与 GMV",
    "dws_product_rank": "商品排行：每商品订单数、销量、GMV、买家数、GMV/销量排名",
    "dws_rfm": "RFM 分层：每用户 R/F/M 得分与八类客群",
    "dws_category_sentiment": "品类情感：每品类评论数、均分、正/中/负评价数与占比",
    "dws_channel_conversion": "渠道转化：每注册渠道的用户、购买、复购与事件转化率",
    "ads_core_kpi": "核心 KPI：一行汇总 GMV、订单、用户、复购、口碑与质量得分",
    "ads_activity_level_dist": "活跃层级分布：高/中/低活跃/沉睡用户数与 GMV 贡献",
    "ads_product_top20": "商品 TOP20：按有效订单 GMV 排名",
    "ads_rfm_structure": "RFM 客群结构：八类客群的用户数、GMV、占比与平均 RFM",
    "ads_category_performance": "品类经营绩效：品类销售、GMV 份额与评论情感",
    "meta_dq_rule_result": "18 条数据质量规则结果：规则分组、阻断级别、违规数、通过率、状态",
    "meta_table_row_count": "22 张核心表行数核对：实际行数与基线期望行数、差异与状态",
}

PARTITION_TABLES = {"ods_order", "ods_user", "ods_review"}


def map_type(d: str) -> str:
    d = d.upper()
    if d.startswith("DECIMAL"):
        return d
    if d == "VARCHAR":
        return "STRING"
    if d == "INTEGER":
        return "INT"
    if d == "HUGEINT":
        return "BIGINT"
    if d.startswith("TIMESTAMP"):
        return "TIMESTAMP"
    if d in ("BIGINT", "INT", "DATE", "TINYINT", "DOUBLE"):
        return d
    return d


def columns(con: duckdb.DuckDBPyConnection, table: str) -> list[tuple[str, str]]:
    return con.execute(
        "SELECT column_name, data_type FROM information_schema.columns "
        "WHERE table_name=? ORDER BY ordinal_position",
        [table],
    ).fetchall()


def ddl_cols(cols: list[tuple[str, str]]) -> str:
    return ",\n".join(f"    `{c}` {map_type(t)}" for c, t in cols)


def main() -> None:
    con = duckdb.connect(str(DB), read_only=True)

    # 00 init
    (OUT / "00_init_database.sql").write_text(
        "-- 电商离线数仓：初始化数据库与批次变量\n"
        "-- 运行方式：hive --hivevar dt=2025-01-05 -f 00_init_database.sql\n"
        "CREATE DATABASE IF NOT EXISTS ecom_dw\n"
        "COMMENT '电商订单与用户行为离线数仓';\n"
        "USE ecom_dw;\n",
        encoding="utf-8",
    )

    # 01 ODS DDL
    parts = [
        "-- ODS 层 DDL：3 张贴源文本表 + 3 张类型规范化 ORC 分区表\n"
        "-- 文本表全部字段为 STRING；类型规范化表带 etl_load_time、src_file，按 dt 分区\n"
        "USE ecom_dw;\n",
    ]
    for source in ("order", "user", "review"):
        raw = f"ods_{source}_raw"
        cols = columns(con, raw)
        parts.append(
            f"-- 贴源文本表：{COMMENTS[raw]}\n"
            f"CREATE EXTERNAL TABLE IF NOT EXISTS {raw} (\n{ddl_cols(cols)}\n)\n"
            f"COMMENT '{COMMENTS[raw]}'\n"
            f"ROW FORMAT SERDE 'org.apache.hadoop.hive.serde2.OpenCSVSerde'\n"
            f"WITH SERDEPROPERTIES (\n"
            f"    'separatorChar' = ',',\n"
            f"    'quoteChar' = '\"',\n"
            f"    'escapeChar' = '\\\\'\n"
            f")\n"
            f"STORED AS TEXTFILE\n"
            f"LOCATION '/data/ecom_dw/raw/{source}'\n"
            f"TBLPROPERTIES ('skip.header.line.count' = '1');\n"
        )
    for table in TABLES["ODS"]:
        cols = [(c, t) for c, t in columns(con, table) if c != "dt"]
        parts.append(
            f"-- 类型规范化 ORC 分区表\n"
            f"CREATE TABLE IF NOT EXISTS {table} (\n{ddl_cols(cols)}\n)\n"
            f"COMMENT '{COMMENTS[table]}'\n"
            f"PARTITIONED BY (`dt` STRING)\n"
            f"STORED AS ORC;\n"
        )
    (OUT / "01_ods_ddl.sql").write_text("\n".join(parts) + "\n", encoding="utf-8")

    # 03 DWD DDL
    parts = ["-- DWD 层 DDL：6 张表\nUSE ecom_dw;\n"]
    for table in TABLES["DWD"]:
        parts.append(
            f"CREATE TABLE IF NOT EXISTS {table} (\n{ddl_cols(columns(con, table))}\n)\n"
            f"COMMENT '{COMMENTS[table]}'\nSTORED AS ORC;\n"
        )
    (OUT / "03_dwd_ddl.sql").write_text("\n".join(parts) + "\n", encoding="utf-8")

    # 05 DWS DDL
    parts = ["-- DWS 层 DDL：7 张主题汇总表\nUSE ecom_dw;\n"]
    for table in TABLES["DWS"]:
        parts.append(
            f"CREATE TABLE IF NOT EXISTS {table} (\n{ddl_cols(columns(con, table))}\n)\n"
            f"COMMENT '{COMMENTS[table]}'\nSTORED AS ORC;\n"
        )
    (OUT / "05_dws_ddl.sql").write_text("\n".join(parts) + "\n", encoding="utf-8")

    # 07 META DDL
    parts = ["-- META 层 DDL：18 条质量规则结果 + 22 张表行数核对\nUSE ecom_dw;\n"]
    for table in TABLES["META"]:
        parts.append(
            f"CREATE TABLE IF NOT EXISTS {table} (\n{ddl_cols(columns(con, table))}\n)\n"
            f"COMMENT '{COMMENTS[table]}'\nSTORED AS ORC;\n"
        )
    (OUT / "07_meta_ddl.sql").write_text("\n".join(parts) + "\n", encoding="utf-8")

    # 09 ADS DDL
    parts = ["-- ADS 层 DDL：5 张应用结果表\nUSE ecom_dw;\n"]
    for table in TABLES["ADS"]:
        parts.append(
            f"CREATE TABLE IF NOT EXISTS {table} (\n{ddl_cols(columns(con, table))}\n)\n"
            f"COMMENT '{COMMENTS[table]}'\nSTORED AS ORC;\n"
        )
    (OUT / "09_ads_ddl.sql").write_text("\n".join(parts) + "\n", encoding="utf-8")

    print("DDL written to", OUT)


if __name__ == "__main__":
    main()
