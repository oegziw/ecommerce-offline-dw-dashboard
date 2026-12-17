#!/usr/bin/env bash
# 环境连通性检查脚本：java / hadoop / hive / hdfs / beeline / mysql / 端口
# 用法：bash env/check_env.sh
set -u

red() { printf '\033[31m%s\033[0m\n' "$1"; }
green() { printf '\033[32m%s\033[0m\n' "$1"; }
check_cmd() {
  if command -v "$1" >/dev/null 2>&1; then
    green "[OK] command found: $1"
    "$1" "$2" 2>&1 | head -n 3
  else
    red "[MISS] command not found: $1"
  fi
}
check_port() {
  local port="$1"
  if command -v ss >/dev/null 2>&1; then
    if ss -lnt 2>/dev/null | grep -qE "[:.]${port}[[:space:]]"; then
      green "[OK] port ${port} listening"
    else
      red "[MISS] port ${port} not listening"
    fi
  else
    red "[SKIP] ss not found; check port ${port} manually"
  fi
}

echo "===== Java / Hadoop / Hive ====="
check_cmd java -version
check_cmd hadoop version
check_cmd hive --version

echo "===== HDFS ====="
if command -v hdfs >/dev/null 2>&1; then
  hdfs dfs -ls / 2>&1 | head -n 10 || red "[FAIL] HDFS not reachable"
  if hdfs dfs -test -d /data/ecom_dw/raw; then
    green "[OK] /data/ecom_dw/raw exists"
    hdfs dfs -ls -R /data/ecom_dw/raw | head -n 20
  else
    red "[MISS] /data/ecom_dw/raw not found; run prepare_data.sh first"
  fi
else
  red "[MISS] hdfs command not found"
fi

echo "===== Ports ====="
check_port 8020
check_port 10000
check_port 3306

echo "===== HiveServer2 / Beeline ====="
if command -v beeline >/dev/null 2>&1; then
  beeline -u jdbc:hive2://localhost:10000/default -e "SHOW DATABASES;" 2>&1 | head -n 20 || red "[FAIL] Beeline connection failed"
else
  red "[MISS] beeline not found"
fi

echo "===== MySQL ====="
if command -v mysql >/dev/null 2>&1; then
  echo "MySQL client found. Test manually: mysql -h127.0.0.1 -uroot -p -e 'SHOW DATABASES;'"
else
  red "[MISS] mysql client not found"
fi

echo "===== jps ====="
if command -v jps >/dev/null 2>&1; then
  jps
else
  red "[MISS] jps not found"
fi

echo "检查完成。红色项修复后重新执行本脚本。"
