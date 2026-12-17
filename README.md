# 电商订单与用户行为离线数仓及经营看板

《电商数据分析综合实践》课程设计（2026 年 12 月）  
河南工程学院 · 软件学院 · 数据科学与大数据技术 2444  
管铭佳（202410917438） · 指导教师：武泽

本项目用 Hive SQL 搭建 ODS → DWD → DWS → ADS 四层离线数仓，并补充 META 层做质量治理；结果落到 MySQL `ecom_dw`，再用 HTML + ECharts 渲染成可双击打开的离线经营看板。

## 1 成果速览

| 内容 | 结果 |
|---|---|
| 数仓表 | 26 张：ODS 6 / DWD 6 / DWS 7 / ADS 5 / META 2 |
| 质量规则 | 18 条：17 PASS、1 WARN（DQ16）、0 FAIL（阻断级） |
| 行数核对 | 22 张核心表 22/22 PASS；DWD 明细 + 隔离 = 382,287 |
| 数据源 | order.csv 382,287 × 24；user.csv 98,673 × 16；reviews.csv 20,000 × 12 |
| 看板 | 7 个区块、14 张 ECharts 图表；离线、无外网依赖 |
| 批次 | dt = 2025-01-05 |

核心 KPI（本批）：

- GMV **565,810,300.39 元**；有效订单 **324,526** 笔；购买用户 **90,038** 人
- AOV **1,743.50 元**；ARPU **6,284.13 元**；复购用户占比 **82.73%**
- 隔离订单 **57,761** 笔，隔离率 **15.11%**
- 评论 **20,000** 条；平均评分 **4.20**；好评率 **79.84%**
- 严格质量通过率 **94.44%**；接受率 **100%**

## 2 目录结构

```text
ecom-dw/
├─ README.md
├─ data/                         # 放置课程提供的 3 个 CSV（提交包不重复附带原始数据）
├─ hive_dw/
│  ├─ sql/                       # 00 建库 → 01 ODS DDL → … → 11 行数核对 → 12 导出（可选）
│  └─ scripts/                   # prepare_data.sh / run_all.sh / quality_gate.sh / export_outputs.sh
├─ viz_mysql/
│  ├─ sql/01_ecom_dw_schema.sql  # 结果库 10 张表
│  ├─ scripts/load_results.py
│  ├─ scripts/export_dashboard_data.py
│  └─ web/                       # index.html + CSS + JS + 本地 echarts + dashboard_data.js
├─ output/                       # 10 类结果 CSV + validation_report.md
├─ tools/                        # local_pipeline.py（DuckDB 本地验证/物化）
├─ env/                          # check_env.sh、hive-site.xml.example
├─ docs/                         # Markdown 与 DOCX：需求、设计、口径、ETL、质量、环境手册、图
└─ deliverables/                 # 实践报告、实践日志、答辩 PPT、录屏稿、最终压缩包
```

## 3 快速开始（Windows，无 Hive 也能看结果）

### 3.1 复现数据结果

把课程提供的 `order.csv`、`user.csv`、`reviews.csv` 放入 `data/`，执行：

```powershell
python -m pip install duckdb
python tools\local_pipeline.py --data-dir data --out-dir output
```

会生成 `_local/ecom_local.duckdb`、`output/` 下 10 类 CSV 和 `output/validation_report.md`。本地流水线与 Hive 脚本使用同一套表名、字段、计算逻辑和 18 条规则，用于没有 Hadoop/Hive 时验证口径。

### 3.2 装载 MySQL

准备 MySQL 8.0 数据库，并安装 PyMySQL：

```powershell
python -m pip install -r viz_mysql\requirements.txt
python viz_mysql\scripts\load_results.py `
  --host 127.0.0.1 --port 3306 --user root --password 你的密码 `
  --database ecom_dw --data-dir output
```

脚本默认会执行 `viz_mysql/sql/01_ecom_dw_schema.sql`（重建 10 张结果表），再把 `output/` 中的 CSV 装载进去，并打印每张表行数和 KPI。

### 3.3 生成离线看板并打开

```powershell
python viz_mysql\scripts\export_dashboard_data.py `
  --host 127.0.0.1 --port 3306 --user root --password 你的密码 `
  --database ecom_dw --dt 2025-01-05
```

然后双击 `viz_mysql\web\index.html`。看板数据来自 `static/data/dashboard_data.js`，ECharts 已本地化，不依赖服务器或外网。

## 4 Hive 目标环境运行

目标环境：CentOS 7/8 + Hadoop 3.4.1 + Hive 3.1.3 + MySQL 8.0 + JDK 1.8。环境搭建见 `docs/00_环境搭建与运行手册.docx`（及同名 `.md`）。

```bash
# 1) 上传数据到 HDFS：order.csv / user.csv / reviews.csv 放到 /opt/ecom-data
bash hive_dw/scripts/prepare_data.sh /opt/ecom-data

# 2) 建库、ETL、质量门禁、ADS、行数核对、导出
cd hive_dw
DT=2025-01-05 HIVE_JDBC_URL='jdbc:hive2://localhost:10000/default' \
  bash scripts/run_all.sh

# 3) 把 output/*.csv 拷到 Windows 后，按第 3.2、3.3 节装载 MySQL 并生成看板数据
```

`run_all.sh` 顺序：00 建库 → 01/02 ODS → 03/04 DWD → 05/06 DWS → 07/08 META 质量 → **质量门禁** → 09/10 ADS → 11 行数核对 → 导出 10 个 CSV。阻断级 FAIL 会在门禁处退出，不执行 ADS。

也可用 `beeline --hivevar dt=2025-01-05 -f hive_dw/sql/<file>.sql` 逐段执行；详见 `docs/04_ETL手册`。

## 5 关键口径与治理判断

1. **有效订单** = Paid / Shipped / Delivered 且不在隔离区；Cancelled、Pending、早于上架等进入隔离区。
2. **金额异常不能直接按 `amount <> price × quantity` 判断**。本批 115,025 条差异全部由促销折扣解释（Coupon 0.90 / FlashSale 0.80 / FullDiscount 0.85）；按促销折扣校验后金额异常为 0，避免误隔离 30.09% 的促销订单。
3. **用户表统计失真**：98,673 名用户的累计购买次数/金额/最近购买时间与明细不一致；DWD 按有效订单明细重算并打标 `stat_mismatch_flag='Y'`，下游使用重算列。
4. **8 类隔离原因码**：Q01 主键空、Q02 重复、Q03 时间空、Q04 状态非法、Q05 取消、Q06 待支付、Q07 早于上架、Q08 金额异常；本批触发 Q05/Q06/Q07，合计 57,761 条。
5. **守恒**：明细 324,526 + 隔离 57,761 = 源订单 382,287。
6. **月度复购 ≠ 整批复购**：看板和文档分别标注；2025-01 为部分月，月度趋势剔除。
7. **点击/加购是累计值**：全量用户均大于 0，用户级漏斗无区分度；行为转化采用次数口径并在看板说明。

更完整定义见 `docs/03_指标口径` 与 `docs/05_质量规则`。

## 6 验证记录

2026-12-15 在当前 Windows 环境（DuckDB 2.0.1、MySQL 8.0.46）完成：

- ODS 行数 382,287 / 98,673 / 20,000；
- 明细 + 隔离守恒；
- 18 条质量规则：17 PASS、1 WARN、0 FAIL；
- 22 张核心表行数核对：22/22 PASS；
- MySQL 装载 10 张结果表；看板 14 个图表渲染，无 console error；
- 本地流水线连续运行两次，10 个导出 CSV 的 SHA-256 一致。

当前机器没有 Hadoop/Hive，Hive 侧的实际执行请在课程虚拟机中按第 4 节复跑；Hive SQL 按 Hive 3.1.3 语法编写，表名、字段与规则编号与本地验证流水线一致。

## 7 交付物

- 代码：`hive_dw/`、`viz_mysql/`、`tools/`
- 结果：`output/`（10 类 CSV + validation_report.md）、`viz_mysql/sql/`
- 文档：`docs/`（需求分析、数仓设计、指标口径、ETL 手册、质量规则、环境搭建与运行手册，MD + DOCX）
- 个人报告：`deliverables/202410917438_管铭佳_课程设计报告.docx`（及 PDF）
- 小组答辩材料：`deliverables/` 下的答辩 PPT、实践日志、录屏稿；另附组员报告与录屏填写模板
- 最终提交压缩包：`deliverables/202410917438_管铭佳_电商订单与用户行为离线数仓及经营看板.zip`（不含原始 CSV，按要求只提交源码、结果、文档与答辩材料）

> 原始数据为课程提供的仿真数据，结论只在 dt=2025-01-05 这批数据范围内成立。任务书 1.3 的基线值单元格为空白，本项目以实际运行结果登记为本批基线。
