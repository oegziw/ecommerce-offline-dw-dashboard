---
title: ETL 手册
subtitle: 电商订单与用户行为离线数仓及经营看板
date: 2026 年 12 月
---

# 1 运行环境与前置条件

## 1.1 必需组件

| 组件 | 版本/要求 | 用途 |
| ------------------ | ---------------------------------------- | ---------------------------------------------- |
| CentOS | 7/8 虚拟机 | Hadoop / Hive 运行环境 |
| Hadoop | 3.4.1，HDFS + YARN | HDFS 存储贴源文件、Hive 执行引擎 |
| Hive | 3.1.3，HiveServer2 已启动 | ODS→ADS 计算 |
| JDK | 1.8 | Hadoop / Hive |
| MySQL | 8.0 | Hive 元数据库 + 结果库 `ecom_dw` |
| Beeline | 与 Hive 3.1.3 配套 | 执行 SQL、导出 CSV |
| Python | 3.9+ | MySQL 装载、看板数据导出 |
| 浏览器 | Chrome / Edge 等现代浏览器 | 打开离线看板 |

环境安装、MySQL 元数据库初始化、HiveServer2 启动见《00_环境搭建与运行手册》。如果已有可用的课程虚拟机，直接跳到第 2 节做连通性检查。

## 1.2 目录约定

```text
ecom-dw/
├─ data/                     # 本地源文件（提交包不含原始大文件）
├─ hive_dw/
│  ├─ sql/                   # 建库、ODS、DWD、DWS、META、ADS、导出
│  └─ scripts/               # prepare_data.sh / run_all.sh / quality_gate.sh / export_outputs.sh
├─ viz_mysql/
│  ├─ sql/01_ecom_dw_schema.sql
│  ├─ scripts/load_results.py
│  ├─ scripts/export_dashboard_data.py
│  └─ web/                   # 离线看板
├─ output/                   # 10 类结果 CSV + validation_report.md
├─ tools/local_pipeline.py   # DuckDB 本地验证流水线
└─ docs/                     # 文档与图
```

## 1.3 连通性检查

在虚拟机中依次执行：

```bash
java -version
hadoop version
hive --version
hdfs dfs -ls /
beeline -u jdbc:hive2://localhost:10000/default -e "SHOW DATABASES;"
mysql -uroot -p -e "SHOW DATABASES;"
```

确认 HDFS、HiveServer2、MySQL 元数据库均可访问后，再执行下面的步骤。

# 2 一键运行

## 2.1 上传三份源文件

将 `order.csv`、`user.csv`、`reviews.csv` 放到虚拟机某个目录，例如 `/root/ecom-data/`。执行：

```bash
bash hive_dw/scripts/prepare_data.sh /root/ecom-data
```

`prepare_data.sh` 会：

1. 去掉 UTF-8 BOM；
2. 将 CRLF 转为 LF；
3. 上传到 HDFS：
   - `/data/ecom_dw/raw/order/order.csv`
   - `/data/ecom_dw/raw/user/user.csv`
   - `/data/ecom_dw/raw/review/reviews.csv`

## 2.2 一键执行建库 → 质检 → 结果导出

```bash
cd ecom-dw/hive_dw
DT=2025-01-05 \
HIVE_JDBC_URL='jdbc:hive2://localhost:10000/default' \
bash scripts/run_all.sh
```

`run_all.sh` 会按顺序执行：

| 顺序 | 文件 | 作用 |
| -------------: | ------------------------------------ | -------------------------------------------------------- |
| 1 | `00_init_database.sql` | 创建数据库 `ecom_dw` |
| 2 | `01_ods_ddl.sql` | 3 张贴源文本表 + 3 张 ORC 分区表 |
| 3 | `02_ods_load.sql` | 读取文本表，强类型写入 dt 分区 |
| 4 | `03_dwd_ddl.sql` | 6 张 DWD 表 |
| 5 | `04_dwd_etl.sql` | 去重/隔离/用户维度/商品维度/评论解析 |
| 6 | `05_dws_ddl.sql` | 7 张 DWS 表 |
| 7 | `06_dws_etl.sql` | 活跃、日活、复购、商品、RFM、情感、渠道 |
| 8 | `07_meta_ddl.sql` | 质量结果表与行数核对表 |
| 9 | `08_meta_dq.sql` | 18 条质量规则 |
| 10 | `quality_gate.sh` | 阻断级 FAIL 则退出，不执行 ADS |
| 11 | `09_ads_ddl.sql` | 5 张 ADS 表 |
| 12 | `10_ads_etl.sql` | 核心 KPI、活跃分布、TOP20、RFM 结构、品类绩效 |
| 13 | `11_meta_rowcount.sql` | 22 张核心表行数核对 |
| 14 | `export_outputs.sh` | 用 Beeline 导出 10 个带表头的 CSV 到 `output/` |

如果希望跳过自动导出（例如先只跑 SQL）：

```bash
SKIP_EXPORT=1 bash scripts/run_all.sh
```

## 2.3 质量门禁

`08_meta_dq.sql` 产出 18 条规则结果后，`quality_gate.sh` 查询：

```sql
SELECT COUNT(*)
FROM ecom_dw.meta_dq_rule_result
WHERE dt = '2025-01-05'
  AND severity = 'BLOCKING'
  AND status = 'FAIL';
```

只要计数大于 0，脚本以非 0 退出，`09_ads_ddl.sql` / `10_ads_etl.sql` 不会执行，实现“阻断级规则失败即中止下游”。

本批运行结果：**17 PASS / 1 WARN / 0 FAIL**，门禁通过。

## 2.4 仅执行导出

```bash
cd ecom-dw/hive_dw
OUT_DIR=/root/ecom-dw/output bash scripts/export_outputs.sh
```

导出文件为：

```text
01_ads_core_kpi.csv
02_ads_activity_level_dist.csv
03_ads_product_top20.csv
04_ads_rfm_structure.csv
05_ads_category_performance.csv
06_dws_daily_active.csv
07_dws_monthly_repurchase.csv
08_dws_product_rank.csv
09_dws_category_sentiment.csv
10_dws_channel_conversion.csv
```

也可以用纯 Hive 的 `12_export_results.sql` 写入本地目录（无表头），但推荐使用带表头的 Beeline 导出脚本，后续 MySQL 装载更直接。

# 3 MySQL 结果库与看板数据

## 3.1 把 CSV 从虚拟机拷贝到 Windows

可用 Xftp、WinSCP 或 `scp`：

```powershell
scp root@虚拟机IP:/root/ecom-dw/output/*.csv .\output\
```

在 Windows 上确认 Python 3.9+ 和 PyMySQL：

```powershell
python -m pip install -r viz_mysql/requirements.txt
```

## 3.2 建表并装载 MySQL

在项目根目录执行：

```powershell
python viz_mysql\scripts\load_results.py `
  --host 127.0.0.1 --port 3306 --user root --password 你的密码 `
  --database ecom_dw `
  --data-dir output
```

脚本默认会执行 `viz_mysql/sql/01_ecom_dw_schema.sql`：创建 `ecom_dw` 库、DROP 并重建 10 张结果表、装载 CSV、打印每张表行数和 KPI。`--skip-schema` 可跳过建表，只做装载（会 TRUNCATE）。

## 3.3 从 MySQL 导出看板数据

看板不直连 MySQL，而是由脚本把 10 张表冻结成一个 JS 数据文件：

```powershell
python viz_mysql\scripts\export_dashboard_data.py `
  --host 127.0.0.1 --port 3306 --user root --password 你的密码 `
  --database ecom_dw --dt 2025-01-05
```

生成的 `viz_mysql/web/static/data/dashboard_data.js` 包含 `window.DASHBOARD_DATA = {...}`。直接用浏览器双击打开：

```text
viz_mysql/web/index.html
```

看板不依赖服务器、不依赖外网；ECharts 已放在本地 `static/js/echarts.min.js`。

# 4 本地（无 Hive）验证路径

当前 Windows 机器未安装 Hadoop/Hive 时，可以使用 `tools/local_pipeline.py` 做口径验证和结果物化。它用 DuckDB 复刻 Hive 脚本中的表名、字段、计算逻辑和 18 条规则：

```powershell
python tools\local_pipeline.py --data-dir data --out-dir output
```

该命令生成 `_local/ecom_local.duckdb`、`output/*.csv` 和 `output/validation_report.md`。后续 MySQL 装载、看板数据导出与 Hive 路径完全一致。

本地验证结果（2026-12-15）：

| 检查 | 结果 |
| ----------------------------------- | --------------------------------------------------------------------- |
| ODS 行数 | 382,287 / 98,673 / 20,000 |
| DWD 明细 + 隔离 | 324,526 + 57,761 = 382,287 |
| 质量规则 | 17 PASS，1 WARN，0 FAIL |
| 22 张核心表 | 22/22 PASS |
| 看板图表 | 14 个 ECharts 容器全部有数据，无 console error |

> 说明：Windows 本地生产出的 CSV 与看板数据用于验证和交付预览；正式验收时以 CentOS + Hive 环境的 `run_all.sh` 结果为准。建议在虚拟机中连续跑两次，确认各层行数与核心指标完全一致。

# 5 复跑、清理与一致性核对

## 5.1 幂等复跑

同一 `DT` 重复执行 `run_all.sh` 即可覆盖各表；ODS 类型规范化表使用静态分区覆盖。建议连续执行两次并比较：

```bash
bash scripts/export_outputs.sh
sha256sum output/*.csv > /tmp/run1.sha
# 再次执行 run_all.sh 后
sha256sum output/*.csv > /tmp/run2.sha
diff /tmp/run1.sha /tmp/run2.sha
```

除 `check_time` 等运行时间字段外，结果应一致。当前 10 类导出文件本身不含运行时间。

## 5.2 清空重建

```bash
beeline -u jdbc:hive2://localhost:10000/default --hivevar dt=2025-01-05 \
  -f hive_dw/sql/99_drop_database.sql
```

然后重新执行 `prepare_data.sh`（如 HDFS 还在可跳过）和 `run_all.sh`。

## 5.3 关键核对 SQL

```sql
-- 行数
SELECT 'ods_order' t, COUNT(*) c FROM ods_order WHERE dt='2025-01-05'
UNION ALL SELECT 'dwd_detail', COUNT(*) FROM dwd_order_detail WHERE dt='2025-01-05'
UNION ALL SELECT 'dwd_quarantine', COUNT(*) FROM dwd_order_quarantine WHERE dt='2025-01-05';

-- 隔离原因
SELECT quarantine_reason_code, quarantine_reason_name, COUNT(*)
FROM dwd_order_quarantine
WHERE dt='2025-01-05'
GROUP BY 1,2
ORDER BY 1;

-- 质量规则
SELECT rule_id, rule_name, severity, violation_cnt, status
FROM meta_dq_rule_result
WHERE dt='2025-01-05'
ORDER BY rule_id;

-- 22 张表行数核对
SELECT layer, table_name, actual_rows, expected_rows, status
FROM meta_table_row_count
WHERE dt='2025-01-05'
ORDER BY layer, table_name;
```

# 6 常见问题排查

| 现象 | 排查与处理 |
| ------------------------------------- | ------------------------------------------------------------------- |
| HDFS 报文件不存在 | 先执行 `prepare_data.sh`，确认 `/data/ecom_dw/raw/order/order.csv`、`user/`、`review/` 存在 |
| ODS 行数多 1 行 | 检查 CSV 是否带表头/BOM；本项目的文本表使用 `skip.header.line.count=1`，并已去 BOM |
| Beeline 报变量未替换 | 确认命令带 `--hivevar dt=2025-01-05`；`run_all.sh` 已自动传入 |
| Hive 执行 CTE + INSERT 报语法错 | 确认使用 Hive 3.1.3；执行脚本时不要拆成不完整的单条 SQL；检查是否为旧版本 Hive |
| `CROSS JOIN` 被拒 | 在 `hive-site.xml` 设置 `hive.strict.checks.cartesian.product=false`，并确认 `hive.mapred.mode` 非 strict |
| Hive 启动时报 Guava / NoSuchMethodError | 检查 Hive lib 与 Hadoop lib 的 guava 版本冲突，保留一边版本并保持 HiveServer2 与客户端一致 |
| MySQL 8 连接报 auth plugin | 使用 MySQL 8 驱动；必要时将 Hive 元数据库用户改为 `mysql_native_password` |
| `load_results.py` 报缺少 CSV | 先在 Hive 环境导出，或使用本地 `tools/local_pipeline.py` 物化到 `output/` |
| 看板空白 / 图无数据 | 先运行 `export_dashboard_data.py`；确认 `dashboard_data.js` 存在且不为空；打开浏览器控制台查看报错 |
| 看板双开有缓存 | 浏览器强制刷新；确认新生成的 `dashboard_data.js` 时间戳正确 |

# 7 运行顺序备忘

```text
prepare_data.sh
  → run_all.sh（00 → 11 + 质量门禁 + 导出）
    → 拷贝 output/*.csv 到 Windows
      → load_results.py（MySQL ecom_dw + 10 张结果表）
        → export_dashboard_data.py（dashboard_data.js）
          → 双击 viz_mysql/web/index.html
```

另：`02_ods_load.sql` 之后 `04_dwd_etl.sql` 之前如果需要单独核对，可直接运行 `08_meta_dq.sql` 的全部 18 条规则；但正式质量门禁在 DWS 产出后、ADS 之前执行，因为其中两条规则核对 DWS 结果。
