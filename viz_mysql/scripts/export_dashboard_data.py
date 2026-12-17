#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
从 MySQL ecom_dw 读取 10 张结果表，生成离线看板可直接加载的
viz_mysql/web/static/data/dashboard_data.js（window.DASHBOARD_DATA = {...}）。

前端不直连 Hive、也不需要服务器，双击 index.html 即可打开。
数据刷新流程：Hive 导出 CSV -> load_results.py 入 MySQL -> 本脚本导出 JS。
"""
from __future__ import annotations

import argparse
import json
import os
from datetime import date, datetime, time
from decimal import Decimal
from pathlib import Path

import pymysql

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_OUT = ROOT / "viz_mysql" / "web" / "static" / "data" / "dashboard_data.js"

# (表名, 排序)
TABLES = [
    ("ads_core_kpi", "dt"),
    ("ads_activity_level_dist", "tier_order"),
    ("ads_product_top20", "rank_no"),
    ("ads_rfm_structure", "segment_order"),
    ("ads_category_performance", "gmv_rank"),
    ("dws_daily_active", "stat_date"),
    ("dws_monthly_repurchase", "stat_month"),
    ("dws_product_rank", "gmv_rank"),
    ("dws_category_sentiment", "category"),
    ("dws_channel_conversion", "gmv DESC, register_channel"),
]


def json_default(obj):
    if isinstance(obj, Decimal):
        return float(obj)
    if isinstance(obj, (datetime, date, time)):
        return obj.isoformat()
    return str(obj)


def main() -> None:
    parser = argparse.ArgumentParser(description="导出离线看板数据 JS")
    parser.add_argument("--host", default=os.getenv("MYSQL_HOST", "127.0.0.1"))
    parser.add_argument("--port", type=int, default=int(os.getenv("MYSQL_PORT", "3306")))
    parser.add_argument("--user", default=os.getenv("MYSQL_USER", "root"))
    parser.add_argument("--password", default=os.getenv("MYSQL_PASSWORD", ""))
    parser.add_argument("--database", default=os.getenv("MYSQL_DATABASE", "ecom_dw"))
    parser.add_argument("--dt", default=os.getenv("DW_DT", "2025-01-05"))
    parser.add_argument("--out", default=str(DEFAULT_OUT))
    args = parser.parse_args()

    conn = pymysql.connect(
        host=args.host,
        port=args.port,
        user=args.user,
        password=args.password,
        database=args.database,
        charset="utf8mb4",
        cursorclass=pymysql.cursors.DictCursor,
        autocommit=True,
    )
    cur = conn.cursor()
    tables: dict[str, list[dict]] = {}
    counts: dict[str, int] = {}
    for table, order_by in TABLES:
        cur.execute(f"SELECT * FROM `{table}` WHERE dt = %s ORDER BY {order_by}", (args.dt,))
        rows = cur.fetchall()
        tables[table] = rows
        counts[table] = len(rows)
        print(f"{table:28s} rows={len(rows)}")
    if not tables["ads_core_kpi"]:
        raise RuntimeError(f"MySQL 中没有 dt={args.dt} 的 KPI 数据，请先运行 load_results.py")

    payload = {
        "meta": {
            "dt": args.dt,
            "generated_at": datetime.now().isoformat(timespec="seconds"),
            "source": f"MySQL {args.database} 结果库",
            "mysql_host": args.host,
            "mysql_port": args.port,
            "table_counts": counts,
        },
        "tables": tables,
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    text = "window.DASHBOARD_DATA = " + json.dumps(payload, ensure_ascii=False, default=json_default) + ";\n"
    out.write_text(text, encoding="utf-8")
    print(f"\nwritten {out} ({out.stat().st_size} bytes)")
    cur.close()
    conn.close()


if __name__ == "__main__":
    main()
