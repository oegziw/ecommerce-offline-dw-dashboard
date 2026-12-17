#!/usr/bin/env bash
# 质量门禁：META 质量规则中任一阻断级（BLOCKING）规则 FAIL 时，退出码非 0，后续 ADS 不执行
# 用法：bash quality_gate.sh
set -euo pipefail

DT="${DT:-2025-01-05}"
HIVE_JDBC_URL="${HIVE_JDBC_URL:-jdbc:hive2://localhost:10000/default}"
BEELINE="${BEELINE:-beeline}"

FAIL_CNT="$("${BEELINE}" -u "${HIVE_JDBC_URL}" \
  --silent=true --outputformat=csv2 --showHeader=false \
  -e "SELECT COUNT(*) FROM ecom_dw.meta_dq_rule_result WHERE dt='${DT}' AND severity='BLOCKING' AND status='FAIL';" \
  2>/dev/null | grep -E '^[0-9]+$' | tail -n 1 || true)"

if [[ -z "${FAIL_CNT}" ]]; then
  echo "质量门禁执行失败：无法读取 meta_dq_rule_result 的 FAIL 计数" >&2
  exit 2
fi

if [[ "${FAIL_CNT}" != "0" ]]; then
  echo "质量门禁未通过：阻断级 FAIL 规则数=${FAIL_CNT}，已中止下游 ADS 产出" >&2
  exit 1
fi

echo "质量门禁通过：阻断级 FAIL 规则数=0"
