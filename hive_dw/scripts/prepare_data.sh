#!/usr/bin/env bash
# 将三份源 CSV 规范化（去 BOM、CRLF -> LF）并上传到 HDFS 贴源目录
# 用法：bash prepare_data.sh /path/to/data
set -euo pipefail

DATA_DIR="${1:?用法: bash prepare_data.sh /path/to/data}"
# 可在外部用环境变量覆盖：HDFS_RAW=/your/hdfs/path bash prepare_data.sh data
HDFS_RAW="${HDFS_RAW:-/data/ecom_dw/raw}"
TMP_DIR="$(mktemp -d)"
trap 'rm -rf "${TMP_DIR}"' EXIT

upload_one() {
  local src_name="$1"   # order.csv
  local dst_dir="$2"    # order
  local src="${DATA_DIR}/${src_name}"
  local tmp="${TMP_DIR}/${src_name}"

  if [[ ! -f "${src}" ]]; then
    echo "找不到源文件: ${src}" >&2
    exit 1
  fi

  # 去掉首行 BOM 和每行结尾 CR（Windows 生成的 CSV 常见问题）
  sed -e '1s/^\xEF\xBB\xBF//' -e 's/\r$//' "${src}" > "${tmp}"
  hdfs dfs -mkdir -p "${HDFS_RAW}/${dst_dir}"
  hdfs dfs -put -f "${tmp}" "${HDFS_RAW}/${dst_dir}/${src_name}"
  echo "uploaded ${src_name} -> ${HDFS_RAW}/${dst_dir}/${src_name}"
}

upload_one order.csv order
upload_one user.csv user
upload_one reviews.csv review

echo "---- HDFS 贴源目录 ----"
hdfs dfs -ls -R "${HDFS_RAW}"
