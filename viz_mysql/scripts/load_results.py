#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
把 output/ 下 10 类结果 CSV 装载到 MySQL ecom_dw 数据库。

默认会先执行 viz_mysql/sql/01_ecom_dw_schema.sql（会 DROP 重建 10 张结果表）。
用完即走，不需要在 MySQL 中保留原始数据。

示例：
  python load_results.py --host 127.0.0.1 --port 3306 --user root --password xxx
也可以用环境变量 MYSQL_HOST / MYSQL_PORT / MYSQL_USER / MYSQL_PASSWORD / MYSQL_DATABASE。
"""
from __future__ import annotations

import argparse
import csv
import os
import re
from pathlib import Path

import pymysql

ROOT = Path(__file__).resolve().parents[2]
SCHEMA_FILE = ROOT / "viz_mysql" / "sql" / "01_ecom_dw_schema.sql"

FILES = [
    ("ads_core_kpi", "01_ads_core_kpi.csv"),
    ("ads_activity_level_dist", "02_ads_activity_level_dist.csv"),
    ("ads_product_top20", "03_ads_product_top20.csv"),
    ("ads_rfm_structure", "04_ads_rfm_structure.csv"),
    ("ads_category_performance", "05_ads_category_performance.csv"),
    ("dws_daily_active", "06_dws_daily_active.csv"),
    ("dws_monthly_repurchase", "07_dws_monthly_repurchase.csv"),
    ("dws_product_rank", "08_dws_product_rank.csv"),
    ("dws_category_sentiment", "09_dws_category_sentiment.csv"),
    ("dws_channel_conversion", "10_dws_channel_conversion.csv"),
]


def schema_statements(sql_text: str) -> list[str]:
    lines = [line for line in sql_text.splitlines() if not line.strip().startswith("--")]
    return [s.strip() for s in "\n".join(lines).split(";") if s.strip()]


def main() -> None:
    parser = argparse.ArgumentParser(description="装载电商数仓结果到 MySQL")
    parser.add_argument("--host", default=os.getenv("MYSQL_HOST", "127.0.0.1"))
    parser.add_argument("--port", type=int, default=int(os.getenv("MYSQL_PORT", "3306")))
    parser.add_argument("--user", default=os.getenv("MYSQL_USER", "root"))
    parser.add_argument("--password", default=os.getenv("MYSQL_PASSWORD", ""))
    parser.add_argument("--database", default=os.getenv("MYSQL_DATABASE", "ecom_dw"))
    parser.add_argument("--data-dir", default=str(ROOT / "output"))
    parser.add_argument("--schema-file", default=str(SCHEMA_FILE))
    parser.add_argument("--skip-schema", action="store_true", help="不执行建库建表 SQL（表必须已存在）")
    args = parser.parse_args()

    data_dir = Path(args.data_dir)
    conn = pymysql.connect(
        host=args.host,
        port=args.port,
        user=args.user,
        password=args.password,
        charset="utf8mb4",
        autocommit=False,
    )
    cur = conn.cursor()

    if not args.skip_schema:
        for stmt in schema_statements(Path(args.schema_file).read_text(encoding="utf-8")):
            cur.execute(stmt)
        conn.commit()
        print(f"schema initialized: {args.schema_file}")

    cur.execute(f"USE `{args.database}`")
    for table, filename in FILES:
        path = data_dir / filename
        if not path.exists():
            raise FileNotFoundError(f"缺少结果文件: {path}")
        with path.open("r", encoding="utf-8-sig", newline="") as f:
            reader = csv.reader(f)
            try:
                header = [h.strip() for h in next(reader)]
            except StopIteration as exc:
                raise ValueError(f"空 CSV: {path}") from exc
            rows = [[None if (v is None or v == "") else v for v in row] for row in reader if row]

        cur.execute(f"SHOW COLUMNS FROM `{table}`")
        db_cols = {r[0] for r in cur.fetchall()}
        missing = [c for c in header if c not in db_cols]
        if missing:
            raise ValueError(f"{table} 表缺少字段: {missing}")

        cur.execute(f"TRUNCATE TABLE `{table}`")
        col_sql = ", ".join(f"`{c}`" for c in header)
        placeholders = ", ".join(["%s"] * len(header))
        sql = f"INSERT INTO `{table}` ({col_sql}) VALUES ({placeholders})"
        cur.executemany(sql, rows)
        conn.commit()
        print(f"loaded {table:28s} rows={len(rows):6d} from {filename}")

    print("\nMySQL 结果库行数：")
    for table, _ in FILES:
        cur.execute(f"SELECT COUNT(*) FROM `{table}`")
        print(f"  {table:28s} {cur.fetchone()[0]}")
    cur.execute("SELECT dt, gmv, valid_order_cnt, buyer_cnt FROM ads_core_kpi")
    print("KPI:", cur.fetchone())

    cur.close()
    conn.close()


if __name__ == "__main__":
    main()
