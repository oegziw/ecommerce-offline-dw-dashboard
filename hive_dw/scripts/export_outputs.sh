#!/usr/bin/env bash
# 将 10 张结果表通过 Beeline 导出为带表头的 CSV（输出目录默认 ../../output）
# 用法：bash export_outputs.sh
set -euo pipefail

DT="${DT:-2025-01-05}"
HIVE_JDBC_URL="${HIVE_JDBC_URL:-jdbc:hive2://localhost:10000/default}"
BEELINE="${BEELINE:-beeline}"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
OUT_DIR="${OUT_DIR:-${SCRIPT_DIR}/../../output}"
mkdir -p "${OUT_DIR}"

export_one() {
  local filename="$1"
  local query="$2"
  local out="${OUT_DIR}/${filename}"
  echo "export ${filename}"
  "${BEELINE}" -u "${HIVE_JDBC_URL}" \
    --silent=true --outputformat=csv2 --showHeader=true \
    -e "${query}" 2>/dev/null > "${out}"
  if [[ ! -s "${out}" ]]; then
    echo "导出失败，文件为空: ${out}" >&2
    exit 1
  fi
}

export_one 01_ads_core_kpi.csv \
  "SELECT * FROM ecom_dw.ads_core_kpi WHERE dt='${DT}';"
export_one 02_ads_activity_level_dist.csv \
  "SELECT * FROM ecom_dw.ads_activity_level_dist WHERE dt='${DT}' ORDER BY tier_order;"
export_one 03_ads_product_top20.csv \
  "SELECT * FROM ecom_dw.ads_product_top20 WHERE dt='${DT}' ORDER BY rank_no;"
export_one 04_ads_rfm_structure.csv \
  "SELECT * FROM ecom_dw.ads_rfm_structure WHERE dt='${DT}' ORDER BY segment_order;"
export_one 05_ads_category_performance.csv \
  "SELECT * FROM ecom_dw.ads_category_performance WHERE dt='${DT}' ORDER BY gmv_rank;"
export_one 06_dws_daily_active.csv \
  "SELECT * FROM ecom_dw.dws_daily_active WHERE dt='${DT}' ORDER BY stat_date;"
export_one 07_dws_monthly_repurchase.csv \
  "SELECT * FROM ecom_dw.dws_monthly_repurchase WHERE dt='${DT}' ORDER BY stat_month;"
export_one 08_dws_product_rank.csv \
  "SELECT * FROM ecom_dw.dws_product_rank WHERE dt='${DT}' ORDER BY gmv_rank;"
export_one 09_dws_category_sentiment.csv \
  "SELECT * FROM ecom_dw.dws_category_sentiment WHERE dt='${DT}' ORDER BY category;"
export_one 10_dws_channel_conversion.csv \
  "SELECT * FROM ecom_dw.dws_channel_conversion WHERE dt='${DT}' ORDER BY gmv DESC, register_channel;"

echo "导出完成：${OUT_DIR}"
