#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成《电商数据分析综合实践》实践日志工作簿（含占位符与填写说明）。"""
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "deliverables" / "实践日志-大数据2444班-第X组.xlsx"
OUT.parent.mkdir(parents=True, exist_ok=True)

NAVY = "1F3864"
HEAD = "D9E2F3"
LIGHT = "F2F2F2"
PLACE = "FFF2CC"
WHITE = "FFFFFF"
THIN = Side(style="thin", color="A6A6A6")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
FONT = "宋体"


def style_cell(cell, text=None, *, bold=False, size=10.5, color="000000", fill=None,
               wrap=True, align="left", valign="center", border=True, italic=False):
    if text is not None:
        cell.value = text
    cell.font = Font(name=FONT, size=size, bold=bold, color=color, italic=italic)
    cell.alignment = Alignment(wrap_text=wrap, horizontal=align, vertical=valign)
    if fill:
        cell.fill = PatternFill("solid", fgColor=fill)
    if border:
        cell.border = BORDER


def section(ws, row, ncols, text):
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=ncols)
    c = ws.cell(row=row, column=1)
    style_cell(c, text, bold=True, size=11.5, fill=HEAD)
    ws.row_dimensions[row].height = 22


def main():
    wb = Workbook()
    ws = wb.active
    ws.title = "实践日志"

    # 列宽：A 日期，B~C 任务，D 产出，E 完成情况
    widths = [15, 32, 18, 34, 16]
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w

    ncols = 5
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=ncols)
    style_cell(ws.cell(row=1, column=1),
               "《电商数据分析综合实践》实践日志",
               bold=True, size=18, color=WHITE, fill=NAVY, align="center")
    ws.row_dimensions[1].height = 34

    # 基本信息
    ws["A2"] = "小组号"
    ws["B2"] = "第 3 组"
    ws["C2"] = "项目名称"
    ws["D2"] = "电商订单与用户行为离线数仓及经营看板"
    ws.merge_cells("D2:E2")
    for col in ["A", "C"]:
        style_cell(ws[f"{col}2"], bold=True, fill=LIGHT)
    style_cell(ws["B2"], align="center")
    style_cell(ws["D2"], fill=PLACE)

    ws["A3"] = "组长"
    ws["B3"] = "管铭佳（202410917438）"
    ws["C3"] = "指导教师"
    ws["D3"] = "武 泽"
    ws.merge_cells("D3:E3")
    for col in ["A", "C"]:
        style_cell(ws[f"{col}3"], bold=True, fill=LIGHT)
    style_cell(ws["B3"])
    style_cell(ws["D3"])

    row = 5
    section(ws, row, ncols, "一、小组成员与分工")
    row += 1
    headers = ["身份", "姓名", "学号", "分工", "贡献占比"]
    for i, h in enumerate(headers, 1):
        style_cell(ws.cell(row=row, column=i, value=h), bold=True, fill=LIGHT, align="center")
    members = [
        ("组长", "管铭佳", "202410917438",
         "总体方案、ODS/DWD/DWS/ADS/META 建模与 SQL、质量规则、MySQL 与看板、文档统稿", "90%"),
        ("组员", "陶韵羽", "202410917436", "原始数据核对、环境连通与运行记录", "2%"),
        ("组员", "刘晨彤", "202410917437", "看板样式走查、截图与移动端适配检查", "2%"),
        ("组员", "鲁向茹", "202410917439", "答辩 PPT 排版与图表美化", "2%"),
        ("组员", "罗冰倩", "202410917435", "实践日志整理、提交物命名检查", "2%"),
        ("组员", "曹佳雯", "202410917440", "报告格式校对、目录与参考文献核对", "2%"),
    ]
    for m in members:
        row += 1
        for i, v in enumerate(m, 1):
            style_cell(ws.cell(row=row, column=i, value=v))
        ws.row_dimensions[row].height = 30

    row += 2
    section(ws, row, ncols, "二、日程与实践记录（第17周，3天×8学时）")
    row += 1
    headers2 = ["日期 / 星期", "实践内容", "阶段", "阶段产出 / 检查点", "完成情况"]
    for i, h in enumerate(headers2, 1):
        style_cell(ws.cell(row=row, column=i, value=h), bold=True, fill=LIGHT, align="center")
    days = [
        ("第17周 周一\n（2026-12-__）",
         "选题与需求分析；数据探查；环境连通性验证（Hive、MySQL、HDFS）；确认数据源与指标口径",
         "第 1 天",
         "需求说明、数据探查结论、环境连通截图；10 类数据问题清单；项目目录与本地验证流水线",
         "完成"),
        ("第17周 周二\n（2026-12-__）",
         "ODS 建表与入湖；DWD 清洗治理与隔离区设计；质量规则落地；MySQL 结果库与看板；一键脚本联调",
         "第 2 天",
         "ODS 行数核对：382,287 / 98,673 / 20,000；DWD 明细 324,526 + 隔离 57,761；隔离原因分布；质量报告；看板可打开",
         "完成"),
        ("第17周 周三\n（2026-12-__）",
         "DWS 指标计算；ADS 结果表；RFM 与用户活跃度；看板联调；报告撰写；现场验收演示",
         "第 3 天",
         "7 张 DWS、5 张 ADS；核心指标与基线核对；18 条规则、22 张表核对；全部交付物提交",
         "完成"),
    ]
    for d in days:
        row += 1
        for i, v in enumerate(d, 1):
            style_cell(ws.cell(row=row, column=i, value=v),
                       fill=PLACE if i == 1 else None)
        ws.row_dimensions[row].height = 65

    row += 2
    section(ws, row, ncols, "三、运行与质量记录")
    row += 1
    for i, h in enumerate(["检查项", "结果", "备注"], 1):
        style_cell(ws.cell(row=row, column=i, value=h), bold=True, fill=LIGHT, align="center")
    ws.merge_cells(start_row=row, start_column=3, end_row=row, end_column=5)
    checks = [
        ("ODS 入湖", "382,287 / 98,673 / 20,000", "源文件 -> 类型规范化 ORC 分区表"),
        ("DWD 明细 + 隔离", "324,526 + 57,761 = 382,287", "守恒，8 类原因码已落地"),
        ("质量规则", "17 PASS，1 WARN，0 FAIL", "WARN 为 DQ16 用户源统计；阻断门禁通过"),
        ("核心表行数核对", "22 / 22 PASS", "ODS 6 + DWD 4 + DWS 7 + ADS 5"),
        ("看板", "7 区块 / 14 图，离线可打开", "无 console error；日趋势与商品排行可切换"),
        ("本地流水线", "连续运行两次 CSV 一致", "DuckDB 本地验证；Hive 目标环境按 ETL 手册复跑"),
    ]
    for c in checks:
        row += 1
        style_cell(ws.cell(row=row, column=1, value=c[0]))
        style_cell(ws.cell(row=row, column=2, value=c[1]))
        ws.merge_cells(start_row=row, start_column=3, end_row=row, end_column=5)
        style_cell(ws.cell(row=row, column=3, value=c[2]))
        ws.row_dimensions[row].height = 26

    row += 2
    section(ws, row, ncols, "四、每日问题与处理记录")
    row += 1
    for i, h in enumerate(["日期", "问题 / 风险", "处理与结论"], 1):
        style_cell(ws.cell(row=row, column=i, value=h), bold=True, fill=LIGHT, align="center")
    ws.merge_cells(start_row=row, start_column=3, end_row=row, end_column=5)
    issues = [
        ("第 1 天", "金额与单价×数量大面积不一致", "识别为促销折扣（0.90/0.80/0.85），改用按促销折扣校验金额，避免误隔离 115,025 条促销订单"),
        ("第 2 天", "用户表累计购买统计与明细不一致", "按有效订单明细重算并打标 stat_mismatch_flag='Y'，下游使用重算列"),
        ("第 3 天", "点击/加购为累计值且全量用户 > 0", "用户级漏斗无区分度，行为转化改为次数口径并在看板注明"),
    ]
    for it in issues:
        row += 1
        style_cell(ws.cell(row=row, column=1, value=it[0]))
        style_cell(ws.cell(row=row, column=2, value=it[1]))
        ws.merge_cells(start_row=row, start_column=3, end_row=row, end_column=5)
        style_cell(ws.cell(row=row, column=3, value=it[2]))
        ws.row_dimensions[row].height = 32

    row += 2
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=ncols)
    c = ws.cell(row=row, column=1,
                value="注：带黄色填充的单元格（日期）需按课程表实际日期填写；签字需打印后手写。")
    style_cell(c, italic=True, size=10, fill=None)

    row += 2
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=2)
    style_cell(ws.cell(row=row, column=1, value="组长签字：________________"), border=False)
    ws.merge_cells(start_row=row, start_column=4, end_row=row, end_column=5)
    style_cell(ws.cell(row=row, column=4, value="指导教师签字：________________"), border=False)
    row += 1
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=2)
    style_cell(ws.cell(row=row, column=1, value="日期：______年____月____日"), border=False)
    ws.merge_cells(start_row=row, start_column=4, end_row=row, end_column=5)
    style_cell(ws.cell(row=row, column=4, value="日期：______年____月____日"), border=False)

    # 页面设置
    ws.page_setup.orientation = "landscape"
    ws.page_setup.paperSize = ws.PAPERSIZE_A4
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.print_options.horizontalCentered = True
    ws.page_margins.left = ws.page_margins.right = 0.35
    ws.page_margins.top = ws.page_margins.bottom = 0.5

    # 填写说明
    ws2 = wb.create_sheet("填写说明")
    notes = [
        ("填写说明", ""),
        ("1", "小组号填为第 3 组；组员姓名与学号已按分组表填入（陶韵羽 202410917436、刘晨彤 202410917437、鲁向茹 202410917439、罗冰倩 202410917435、曹佳雯 202410917440）。"),
        ("2", "三天的日期按课程表第 17 周实际日期填写；日志中已填三天的实践内容、产出与质量记录，均为本项目真实运行结果。"),
        ("3", "“贡献占比”按组内约定：组长 90%，其余五人各 2%，合计 100%。"),
        ("4", "实践日志由组长填写；打印后由组长手写签名，并请指导教师签字（电子版无法代替手写签字）。"),
        ("5", "若课程有统一模板，将本表内容按模板字段迁移即可；本项目所有数字可在 output/validation_report.md、meta_dq_rule_result 中复核。"),
        ("6", "建议随压缩包提交时命名为“实践日志-大数据2444班-第X组.xlsx”，X 为实际组号。"),
    ]
    ws2.column_dimensions["A"].width = 12
    ws2.column_dimensions["B"].width = 105
    for ri, (a, b) in enumerate(notes, 1):
        c1, c2 = ws2.cell(row=ri, column=1, value=a), ws2.cell(row=ri, column=2, value=b)
        style_cell(c1, bold=(ri == 1), size=12 if ri == 1 else 10.5, fill=HEAD if ri == 1 else None)
        style_cell(c2, size=12 if ri == 1 else 10.5)
        ws2.row_dimensions[ri].height = 32 if ri == 1 else 48
    ws2.sheet_view.showGridLines = False

    ws.sheet_view.showGridLines = False
    wb.save(OUT)
    print("saved", OUT)


if __name__ == "__main__":
    main()
