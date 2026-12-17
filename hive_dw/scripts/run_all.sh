#!/usr/bin/env bash
# 一键重建数仓（ODS -> DWD -> DWS -> META 质检 -> ADS -> 行数核对 -> 看板结果导出）
# 前提：三份 CSV 已通过 prepare_data.sh 上传到 HDFS，HiveServer2 与 MySQL 元数据库可用
# 用法：DT=2025-01-05 bash run_all.sh
set -euo pipefail

DT="${DT:-2025-01-05}"
# 贴源文件的 HDFS 根目录，与 prepare_data.sh 的 HDFS_RAW 保持一致
HDFS_RAW="${HDFS_RAW:-/data/ecom_dw/raw}"
HIVE_JDBC_URL="${HIVE_JDBC_URL:-jdbc:hive2://localhost:10000/default}"
BEELINE="${BEELINE:-beeline}"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SQL_DIR="${SCRIPT_DIR}/../sql"

run_sql() {
  local file="$1"
  echo "====> ${file}"
  "${BEELINE}" -u "${HIVE_JDBC_URL}" --hivevar dt="${DT}" --hivevar raw_root="${HDFS_RAW}" -f "${SQL_DIR}/${file}"
}

run_sql 00_init_database.sql
run_sql 01_ods_ddl.sql
run_sql 02_ods_load.sql
run_sql 03_dwd_ddl.sql
run_sql 04_dwd_etl.sql
run_sql 05_dws_ddl.sql
run_sql 06_dws_etl.sql
run_sql 07_meta_ddl.sql
run_sql 08_meta_dq.sql

# 阻断级规则失败则在此中止，ADS 不执行
DT="${DT}" bash "${SCRIPT_DIR}/quality_gate.sh"

run_sql 09_ads_ddl.sql
run_sql 10_ads_etl.sql
run_sql 11_meta_rowcount.sql

if [[ "${SKIP_EXPORT:-0}" != "1" ]]; then
  DT="${DT}" bash "${SCRIPT_DIR}/export_outputs.sh"
fi

echo "全部完成。请检查 output/validation_report.md 与质量规则表。"
