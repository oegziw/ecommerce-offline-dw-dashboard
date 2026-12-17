#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成《电商数据分析综合实践》课程设计报告（个人报告）。"""
from __future__ import annotations

import re
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "docs" / "figures"
OUT = ROOT / "deliverables" / "202410917438_管铭佳_课程设计报告.docx"
OUT.parent.mkdir(parents=True, exist_ok=True)

BODY_FONT = "宋体"
HEAD_FONT = "宋体"
LATIN = "Times New Roman"

fig_no = 0
tab_no = 0


def set_run_font(run, east=BODY_FONT, size=12, bold=None, italic=None, color=None, latin=LATIN):
    run.font.name = latin
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    rfonts.set(qn("w:ascii"), latin)
    rfonts.set(qn("w:hAnsi"), latin)
    rfonts.set(qn("w:eastAsia"), east)
    rfonts.set(qn("w:cs"), latin)
    run.font.size = Pt(size)
    if bold is not None:
        run.bold = bold
    if italic is not None:
        run.italic = italic
    if color is not None:
        run.font.color.rgb = RGBColor.from_string(color)


def add_rich_text(paragraph, text, size=12, east=BODY_FONT, color=None):
    """支持 **加粗** 的简单文本写入。"""
    parts = re.split(r"(\*\*.*?\*\*)", text)
    for part in parts:
        if not part:
            continue
        bold = part.startswith("**") and part.endswith("**")
        content = part[2:-2] if bold else part
        run = paragraph.add_run(content)
        set_run_font(run, east=east, size=size, bold=bold if bold else None, color=color)


def setup_styles(doc: Document) -> None:
    styles = doc.styles
    normal = styles["Normal"]
    normal.font.name = LATIN
    normal.font.size = Pt(12)
    rpr = normal.element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    rfonts.set(qn("w:ascii"), LATIN)
    rfonts.set(qn("w:hAnsi"), LATIN)
    rfonts.set(qn("w:eastAsia"), BODY_FONT)
    rfonts.set(qn("w:cs"), LATIN)
    pf = normal.paragraph_format
    pf.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
    pf.space_before = Pt(0)
    pf.space_after = Pt(0)
    pf.first_line_indent = Pt(24)
    pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

    for name, size, before, after in [
        ("Heading 1", 16, 12, 8),
        ("Heading 2", 15, 10, 5),
        ("Heading 3", 14, 8, 4),
    ]:
        st = styles[name]
        st.font.name = LATIN
        st.font.size = Pt(size)
        st.font.bold = True
        st.font.italic = False
        st.font.color.rgb = RGBColor(0, 0, 0)
        rpr = st.element.get_or_add_rPr()
        rfonts = rpr.find(qn("w:rFonts"))
        if rfonts is None:
            rfonts = OxmlElement("w:rFonts")
            rpr.append(rfonts)
        rfonts.set(qn("w:ascii"), LATIN)
        rfonts.set(qn("w:hAnsi"), LATIN)
        rfonts.set(qn("w:eastAsia"), HEAD_FONT)
        rfonts.set(qn("w:cs"), LATIN)
        pf = st.paragraph_format
        pf.space_before = Pt(before)
        pf.space_after = Pt(after)
        pf.first_line_indent = Pt(0)
        pf.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
        pf.keep_with_next = True
        pf.alignment = WD_ALIGN_PARAGRAPH.LEFT

    cap = styles["Caption"]
    cap.font.size = Pt(10.5)
    cap.font.name = LATIN
    rpr = cap.element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    rfonts.set(qn("w:eastAsia"), BODY_FONT)
    rfonts.set(qn("w:ascii"), LATIN)
    rfonts.set(qn("w:hAnsi"), LATIN)
    cap.paragraph_format.first_line_indent = Pt(0)
    cap.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap.paragraph_format.space_before = Pt(3)
    cap.paragraph_format.space_after = Pt(8)

    # 页边距与纸张
    for section in doc.sections:
        section.page_width = Cm(21)
        section.page_height = Cm(29.7)
        section.top_margin = Cm(2.5)
        section.bottom_margin = Cm(2.3)
        section.left_margin = Cm(2.8)
        section.right_margin = Cm(2.5)


def configure_section(section, *, footer_mode: str = "decimal", start: int = 1, blank_footer: bool = False):
    section.page_width = Cm(21)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(2.5)
    section.bottom_margin = Cm(2.3)
    section.left_margin = Cm(2.8)
    section.right_margin = Cm(2.5)
    section.header.is_linked_to_previous = False
    section.footer.is_linked_to_previous = False
    # 清空 header/footer 原有内容
    for p in section.header.paragraphs:
        for r in list(p.runs):
            r._element.getparent().remove(r._element)
    for p in section.footer.paragraphs:
        for r in list(p.runs):
            r._element.getparent().remove(r._element)
    if blank_footer:
        return
    # 页码格式
    sectPr = section._sectPr
    for old in sectPr.findall(qn("w:pgNumType")):
        sectPr.remove(old)
    pgNum = OxmlElement("w:pgNumType")
    pgNum.set(qn("w:start"), str(start))
    if footer_mode == "lowerRoman":
        pgNum.set(qn("w:fmt"), "lowerRoman")
    elif footer_mode == "upperRoman":
        pgNum.set(qn("w:fmt"), "upperRoman")
    else:
        pgNum.set(qn("w:fmt"), "decimal")
    sectPr.append(pgNum)
    # 页脚：第 X 页
    p = section.footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Pt(0)
    r1 = p.add_run("第 ")
    set_run_font(r1, size=9)
    run = p.add_run()
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = "PAGE"
    fld_sep = OxmlElement("w:fldChar")
    fld_sep.set(qn("w:fldCharType"), "separate")
    fld_value = OxmlElement("w:t")
    fld_value.text = "1"
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    run._r.append(fld_begin)
    run._r.append(instr)
    run._r.append(fld_sep)
    run._r.append(fld_value)
    run._r.append(fld_end)
    set_run_font(run, size=9)
    r2 = p.add_run(" 页")
    set_run_font(r2, size=9)


def add_page_break(doc):
    p = doc.add_paragraph()
    run = p.add_run()
    run._r.append(OxmlElement("w:br"))
    run._r[-1].set(qn("w:type"), "page")
    return p


def add_heading(doc, text: str, level: int):
    p = doc.add_heading(level=level)
    run = p.add_run(text)
    set_run_font(run, size={1: 16, 2: 15, 3: 14}[level], bold=True, color="000000")
    return p


def add_para(doc, text: str):
    p = doc.add_paragraph(style="Normal")
    add_rich_text(p, text, size=12)
    return p


def add_bullet(doc, text: str):
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.first_line_indent = Pt(0)
    p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    add_rich_text(p, text, size=12)
    return p


def add_numbered(doc, text: str):
    p = doc.add_paragraph(style="List Number")
    p.paragraph_format.first_line_indent = Pt(0)
    p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    add_rich_text(p, text, size=12)
    return p


def set_cell_text(cell, text: str, bold=False, size=9.5, align=WD_ALIGN_PARAGRAPH.LEFT, color="000000"):
    cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
    p = cell.paragraphs[0]
    p.paragraph_format.first_line_indent = Pt(0)
    p.paragraph_format.line_spacing = 1.0
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    p.alignment = align
    # 清空原段落
    for r in list(p.runs):
        r._element.getparent().remove(r._element)
    add_rich_text(p, text, size=size, color=color)
    for r in p.runs:
        r.bold = bold if bold else r.bold


def shade_cell(cell, fill="DCE6F1"):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = tcPr.find(qn("w:shd"))
    if shd is None:
        shd = OxmlElement("w:shd")
        tcPr.append(shd)
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)


def set_col_widths(table, widths_cm):
    table.autofit = False
    for row in table.rows:
        for idx, cell in enumerate(row.cells):
            if idx < len(widths_cm):
                cell.width = Cm(widths_cm[idx])


def add_table(doc, caption: str, headers, rows, widths=None, font_size=9.5, align_center=False):
    global tab_no
    tab_no += 1
    p = doc.add_paragraph(style="Caption")
    r = p.add_run(f"表 {tab_no}  {caption}")
    set_run_font(r, size=10.5)
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    # 去掉首行可能的默认空段落？正常有文本
    hdr = table.rows[0].cells
    for i, h in enumerate(headers):
        set_cell_text(hdr[i], h, bold=True, size=font_size, align=WD_ALIGN_PARAGRAPH.CENTER)
        shade_cell(hdr[i], "DCE6F1")
    # 表头重复
    trPr = table.rows[0]._tr.get_or_add_trPr()
    tblHeader = OxmlElement("w:tblHeader")
    tblHeader.set(qn("w:val"), "true")
    trPr.append(tblHeader)
    for row in rows:
        cells = table.add_row().cells
        for i, val in enumerate(row):
            al = WD_ALIGN_PARAGRAPH.CENTER if align_center else WD_ALIGN_PARAGRAPH.LEFT
            set_cell_text(cells[i], str(val), bold=False, size=font_size, align=al)
    if widths:
        set_col_widths(table, widths)
    # 表格后空一点
    p2 = doc.add_paragraph()
    p2.paragraph_format.space_before = Pt(0)
    p2.paragraph_format.space_after = Pt(0)
    p2.paragraph_format.line_spacing = Pt(6)
    p2.paragraph_format.first_line_indent = Pt(0)
    return table


def add_figure(doc, filename: str, caption: str, width_cm: float = 15.0):
    global fig_no
    fig_no += 1
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Pt(0)
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(2)
    run = p.add_run()
    run.add_picture(str(FIG / filename), width=Cm(width_cm))
    p2 = doc.add_paragraph(style="Caption")
    r = p2.add_run(f"图 {fig_no}  {caption}")
    set_run_font(r, size=10.5)


def add_code(doc, lines: str):
    for line in lines.strip("\n").splitlines():
        p = doc.add_paragraph()
        p.paragraph_format.first_line_indent = Pt(0)
        p.paragraph_format.left_indent = Pt(8)
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.0
        pPr = p._p.get_or_add_pPr()
        shd = OxmlElement("w:shd")
        shd.set(qn("w:val"), "clear")
        shd.set(qn("w:color"), "auto")
        shd.set(qn("w:fill"), "F2F2F2")
        pPr.append(shd)
        run = p.add_run(line if line else " ")
        set_run_font(run, east="宋体", size=9, latin="Consolas")
    # 空行
    p = doc.add_paragraph()
    p.paragraph_format.first_line_indent = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = Pt(6)


def add_field_paragraph(paragraph, instruction: str):
    run = paragraph.add_run()
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = instruction
    fld_sep = OxmlElement("w:fldChar")
    fld_sep.set(qn("w:fldCharType"), "separate")
    placeholder = OxmlElement("w:t")
    placeholder.text = "（目录将在打开 Word 后自动更新）"
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    run._r.append(fld_begin)
    run._r.append(instr)
    run._r.append(fld_sep)
    run._r.append(placeholder)
    run._r.append(fld_end)


def build():
    doc = Document()
    setup_styles(doc)
    # 更新字段（打开 Word 时刷新目录）
    settings = doc.settings.element
    update = OxmlElement("w:updateFields")
    update.set(qn("w:val"), "true")
    settings.append(update)

    # ============================ 封面 ============================
    sec0 = doc.sections[0]
    configure_section(sec0, blank_footer=True)
    for _ in range(2):
        doc.add_paragraph()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("河南工程学院")
    set_run_font(r, east="宋体", size=30, bold=True)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("《电商数据分析综合实践》")
    set_run_font(r, east="宋体", size=22, bold=True)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("课程设计")
    set_run_font(r, east="宋体", size=30, bold=True)
    for _ in range(2):
        doc.add_paragraph()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("题目：电商订单与用户行为离线数仓及经营看板")
    set_run_font(r, east="宋体", size=18, bold=True)
    for _ in range(3):
        doc.add_paragraph()

    info = doc.add_table(rows=6, cols=2)
    info.alignment = WD_TABLE_ALIGNMENT.CENTER
    info.autofit = False
    # 无边框
    tblPr = info._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "nil")
        borders.append(el)
    tblPr.append(borders)
    labels = ["学生学号：", "学生姓名：", "学    院：", "专业班级：", "专业课程：", "指导教师："]
    values = ["202410917438", "管铭佳", "软件学院", "数据科学与大数据技术2444", "电商数据分析综合实践", "武  泽"]
    for i, (label, value) in enumerate(zip(labels, values)):
        c0, c1 = info.rows[i].cells
        c0.width = Cm(3.2)
        c1.width = Cm(9.5)
        set_cell_text(c0, label, bold=False, size=14)
        set_cell_text(c1, value, bold=False, size=14)
        # 下划线值
        for r0 in c1.paragraphs[0].runs:
            r0.underline = True
        for c in (c0, c1):
            c.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.LEFT
            c.paragraphs[0].paragraph_format.line_spacing = 1.5
    for _ in range(4):
        doc.add_paragraph()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("2026 年 12 月")
    set_run_font(r, east="宋体", size=15)

    # ============================ 目录 ============================
    sec_toc = doc.add_section(WD_SECTION.NEW_PAGE)
    configure_section(sec_toc, footer_mode="lowerRoman", start=1)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Pt(0)
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(16)
    r = p.add_run("目    录")
    set_run_font(r, east="宋体", size=16, bold=True)
    p = doc.add_paragraph()
    p.paragraph_format.first_line_indent = Pt(0)
    add_field_paragraph(p, 'TOC \\o "1-3" \\h \\z \\u')

    # ============================ 正文 ============================
    sec_body = doc.add_section(WD_SECTION.NEW_PAGE)
    configure_section(sec_body, footer_mode="decimal", start=1)

    # 第 1 章 绪论
    add_heading(doc, "1  绪论", 1)
    add_heading(doc, "1.1  选题背景与意义", 2)
    add_para(doc, "电商平台的原始数据并不等于可直接使用的经营数据。订单文件里存在重复、取消、待支付、下单时间早于上架时间和金额与单价数量不一致等问题；用户表的累计购买统计与订单明细大面积不一致；评论的品类信息藏在半结构化的文本中。若让报表直接查询原始文件，既难以保证口径一致，也无法追溯被剔除的数据，经营分析结果的可信度会受到直接影响。")
    add_para(doc, "本项目以任务书给出的电商订单、用户、评论数据为对象，采用 Hive SQL 完成 ODS→DWD→DWS→ADS 四层离线数仓建设，并补充 META 层承担数据质量治理；再把加工结果落到 MySQL，用 HTML + ECharts 渲染经营看板。项目的意义在于：把“原始数据→数仓加工→指标结果→可视化结论”串成可重复执行的完整链路，用一套质量规则和隔离机制，保证同一指标在任何一层取数都得到一致的结果。")
    add_heading(doc, "1.2  数据源及数据特征", 2)
    add_para(doc, "项目使用三份 CSV 文件，规模与主要内容如表 1 所示。")
    add_table(doc, "数据源", ["数据源", "规模", "主要内容"], [
        ["order.csv", "382,287 行 × 24 列", "订单编号、用户、商品、下单时间、数量、金额、支付方式、促销类型、状态、地区、品类、单价、上架时间等"],
        ["user.csv", "98,673 行 × 16 列", "用户编号、姓名、性别、年龄、注册时间、注册渠道、地区、点击/加购、累计购买次数与金额"],
        ["reviews.csv", "20,000 行 × 12 列", "评分、评论内容、标签、设备信息等"],
    ], widths=[3.0, 4.0, 8.5], font_size=9.5)
    add_para(doc, "数据探查阶段发现的典型特征如下：")
    add_bullet(doc, "订单的 order_id 在源文件中全部唯一；状态分布为 Delivered 229,104 条、Shipped 76,252 条、Paid 38,444 条、Cancelled 19,265 条、Pending 19,222 条。")
    add_bullet(doc, "下单时间早于上架时间的订单共有 21,417 条；其中部分同时为取消或待支付，按隔离原因优先级处理后 Q07 最终为 19,274 条。")
    add_bullet(doc, "直接按 amount 与 price×quantity 比对，有 115,025 条不一致；逐条核对后发现全部为促销订单：Coupon 57,679 条（×0.90）、FlashSale 38,426 条（×0.80）、FullDiscount 18,920 条（×0.85），按促销折扣校验后金额异常为 0 条。")
    add_bullet(doc, "用户表的累计购买统计与有效订单明细大面积不一致：98,673 名用户中，购买次数不一致 85,074 人，购买金额不一致 98,673 人，最近购买时间不一致 98,673 人。")
    add_bullet(doc, "20,000 条评论均能关联到订单；评分都在 1~5 之间，评论时间不早于下单时间；评论前缀中的品类与订单品类一致率为 100%。")
    add_bullet(doc, "所有用户的 click_count、cart_count 都大于 0，说明这两个字段只有累计值、没有发生时间和零值区分，无法直接用来做用户级点击/加购漏斗。")
    add_heading(doc, "1.3  建设目标与主要任务", 2)
    add_para(doc, "本项目的建设目标包括：")
    add_numbered(doc, "形成一套口径唯一、可重复执行的离线数仓，使同一指标在 ODS、DWD、DWS、ADS 的取数结果一致。")
    add_numbered(doc, "脏数据不丢、可追溯：被剔除的订单进入隔离区并标注原因；明细与隔离之和等于入湖行数。")
    add_numbered(doc, "数据质量可控：质量规则区分阻断级与非阻断级，阻断级规则失败即中止 ADS 产出。")
    add_numbered(doc, "结果可解读：每个指标能下钻到明细，每个结论能对应到图表与数值。")
    add_numbered(doc, "交付可复现：换一台机器按文档能够跑出同样结果；连续运行两次各层行数与核心指标一致。")
    add_para(doc, "围绕上述目标，主要任务包括：Hive SQL 分层建模与数据治理、MySQL 结果库与装载脚本、离线 ECharts 看板、五份技术与治理文档，以及答辩 PPT、实践日志、实践报告和录屏材料。")
    add_heading(doc, "1.4  小组分工", 2)
    add_para(doc, "本项目由本人（管铭佳，202410917438）承担约 90% 的核心工作，包括总体方案、分层建模与 SQL、数据治理、MySQL 与看板、文档统稿；其他五名成员合计承担约 10% 的辅助工作。具体分工如表 2 所示，成员姓名、学号以实际分组表为准。")
    add_table(doc, "小组分工", ["角色", "承担内容"], [
        ["管铭佳（组长）", "总体方案、ODS/DWD/DWS/ADS/META 建模与 SQL、质量规则、MySQL 与看板、全部文档统稿（约 90%）"],
        ["陶韵羽（组员，约 2%）", "原始数据核对、环境连通与运行记录"],
        ["刘晨彤（组员，约 2%）", "看板样式走查、截图与移动端适配"],
        ["鲁向茹（组员，约 2%）", "答辩 PPT 排版与图表美化"],
        ["罗冰倩（组员，约 2%）", "实践日志、提交物命名检查"],
        ["曹佳雯（组员，约 2%）", "报告格式、目录与参考文献核对"],
    ], widths=[3.2, 12.3], font_size=9.5)
    add_para(doc, "以上分工遵循“核心链路集中、辅助工作可替换”的原则，既保证数据链路与口径的一致性，也让每位成员都有明确的交付责任。")

    # 第 2 章
    add_page_break(doc)
    add_heading(doc, "2  相关技术与开发环境", 1)
    add_heading(doc, "2.1  Hive 与 Hadoop", 2)
    add_para(doc, "Hadoop 提供 HDFS 分布式存储和 YARN 资源调度；Hive 将 HiveQL 转换为 MapReduce/Tez 等执行任务，适合 T+1 的离线批处理。本项目在 ODS 层使用 TEXTFILE 文本表和 ORC 列式分区表，在 DWD/DWS/ADS/META 层使用 ORC 表，以分区裁剪、列裁剪和聚合下推支撑批量计算。Hive 的静态分区、窗口函数、CTE、`INSERT OVERWRITE` 等能力是本项目实现去重、排序和幂等重跑的基础。")
    add_para(doc, "任务书给出的目标环境为 CentOS 7/8 虚拟机、Hadoop 3.4.1、Hive 3.1.3、JDK 1.8、MySQL 8.0，HiveServer2 已启动。项目 SQL 使用 `${hivevar:dt}` 接收批次日期，通过 Beeline 的 `--hivevar` 参数执行。")
    add_heading(doc, "2.2  MySQL", 2)
    add_para(doc, "MySQL 8.0 在项目中承担两个职责：一是作为 Hive 元数据库（数据库 hive），保存库表元数据；二是作为结果库（数据库 ecom_dw），承载 10 张看板结果表，供离线看板数据导出脚本读取。Hive 侧的元数据库连接使用 MySQL Connector/J 8.0 驱动；结果库侧由 Python 的 PyMySQL 连接，通过 `load_results.py` 建表、清空并装载 CSV。")
    add_heading(doc, "2.3  HTML + ECharts 离线看板", 2)
    add_para(doc, "看板使用原生 HTML/CSS/JavaScript 与 ECharts 5.6.0，不依赖后端服务。ECharts 的 `echarts.min.js` 放在本地 `static/js/` 目录；前端读取的 `dashboard_data.js` 是从 MySQL 结果库导出的一次快照，通过 `window.DASHBOARD_DATA` 注入页面。因此，看板不直连 Hive，也不需要启动本地服务器，双击 `index.html` 即可打开。图表使用深色主题、统一色板和组件化配置，支持窗口自适应、导航高亮、日趋势时间范围切换和商品 GMV/销量排行切换。")
    add_heading(doc, "2.4  Python、DuckDB 与本地验证", 2)
    add_para(doc, "项目另实现了一条 `tools/local_pipeline.py` 本地验证流水线：使用 DuckDB 复刻 ODS、DWD、DWS、META、ADS 的表名、字段、计算逻辑与 18 条质量规则，生成与 Hive 路径一致的 10 类 CSV 和验证报告，用于快速核对口径、守恒关系和看板数据。Hive 侧 SQL（00→11）与脚本位于 `hive_dw/`，按 ETL 手册执行。")
    add_heading(doc, "2.5  开发与运行环境", 2)
    add_table(doc, "开发与验证环境", ["项目", "版本/说明"], [
        ["操作系统", "Windows 10/11（本地验证）；CentOS 7/8（目标 Hive 环境）"],
        ["Python", "3.14.6；依赖 DuckDB 2.0.1、PyMySQL、python-docx、openpyxl、python-pptx"],
        ["MySQL", "8.0.46（本地结果库验证）；Hive 元数据库 MySQL 8.0"],
        ["Hive / Hadoop", "目标环境 Hive 3.1.3 + Hadoop 3.4.1 + JDK 1.8（按环境手册搭建或复用课程虚拟机）"],
        ["看板", "HTML5 + CSS3 + ECharts 5.6.0（本地打包，离线可用）"],
    ], widths=[3.5, 12.0], font_size=9.5)
    add_heading(doc, "2.6  开发与验证说明", 2)
    add_para(doc, "本项目在 SQL 语法检查、报错定位、看板样式与文档初稿整理过程中使用了 AI 编程助手辅助；所有指标口径、质量规则结果与数值结论均以本地流水线、MySQL 查询和文档复核为准，提交前由作者逐项检查。")

    # 第 3 章
    add_page_break(doc)
    add_heading(doc, "3  需求分析与总体设计", 1)
    add_heading(doc, "3.1  需求分析", 2)
    add_para(doc, "业务侧要回答“卖了多少、谁在买、什么卖得好、谁可能流失、口碑如何”。对应到数据需求，需要建立 GMV、有效订单、购买用户、客单价、ARPU、复购用户占比、隔离订单/隔离率、好评率等核心指标，以及用户活跃度、日活、月度复购、商品排行、RFM 消费分层、品类情感、渠道转化等主题分析。")
    add_para(doc, "非功能需求主要有：口径唯一、可重复执行、隔离数据可追溯、质量规则可阻断、看板离线可用、文档能指导复现。项目严格区分“源数据问题”“已隔离问题”“需重算问题”三类情况：能隔离的进入隔离区，能重算的按明细重算并打标，无法解释的才进入质量告警或阻断。")
    add_heading(doc, "3.2  总体架构", 2)
    add_para(doc, "总体架构如图 1 所示。可以把整条链路理解成一条流水线：三份原始 CSV 先原样收进来，再把订单洗干净、把有问题的挑出来单独存放，然后按业务主题汇总，最后算出看板要用的指标；质量检查单独放在 META 层，在出结果之前卡一道关。")
    add_para(doc, "逐层来说：ODS 层原样接收三份源表，保留全部源字段，只把字段类型统一（金额转小数、时间转时间戳）并补上导入时间和来源文件，存成按批次 dt 分区的 ORC 表。DWD 层负责清洗：订单按 8 类规则逐条判定——主键为空、重复、时间为空、状态非法、已取消、待支付、下单早于上架、金额异常——有问题的订单不删除，而是连同原因码和上下文放进隔离区；剩下的有效订单进入明细表，同时补出下单小时、折扣金额、是否促销等字段；用户、商品、评论也在这一层整理成干净的维表。DWS 层只读 DWD，按 7 个主题汇总：用户活跃度、日活趋势、月度复购、商品排行、RFM 分层、品类情感、渠道转化。ADS 层把汇总结果变成看板直接可用的 5 张结果表：核心 KPI、活跃层级分布、商品 TOP20、RFM 客群结构、品类经营绩效。META 层保存 18 条质量规则的检查结果和 22 张核心表的行数核对，并作为 ADS 之前的质量门禁：阻断级规则失败时，ADS 和后续导出不产出。最后 10 类结果 CSV 装入 MySQL 的 ecom_dw 库，再由离线 ECharts 看板读取从 MySQL 导出的数据文件。")
    add_figure(doc, "architecture.png", "电商订单与用户行为离线数仓分层架构", width_cm=15.5)
    add_heading(doc, "3.3  分层与表清单", 2)
    add_para(doc, "数仓共 26 张表，与任务书的分层基线对应，如表 4 所示。")
    add_table(doc, "分层与表数", ["层级", "表数", "主要内容"], [
        ["ODS", "6", "3 张贴源文本表 + 3 张类型规范化 ORC 分区表（附 etl_load_time、src_file）"],
        ["DWD", "6", "订单判定中间表、有效订单明细、订单隔离区、用户维度、商品维度、评论明细"],
        ["DWS", "7", "用户活跃度、日活趋势、月度复购、商品排行、RFM 分层、品类情感、渠道转化"],
        ["ADS", "5", "核心 KPI、活跃层级分布、商品 TOP20、RFM 客群结构、品类经营绩效"],
        ["META", "2", "18 条质量规则结果、22 张表行数核对"],
        ["合计", "26", "表名与任务书基线一一对应"],
    ], widths=[2.2, 1.6, 11.7], font_size=9.5, align_center=True)
    add_heading(doc, "3.4  命名、分区与存储", 2)
    add_para(doc, "表名统一采用层级前缀：ods_、dwd_、dws_、ads_、meta_。字段统一小写下划线；金额字段以 _amount 结尾，比率字段以 _rate 结尾，时间字段以 _time/_date/_month 区分粒度。ODS 类型规范化表按 dt 静态分区；其余表把 dt 作为普通列，配合 `INSERT OVERWRITE` 整表覆盖。ODS 文本表用 TEXTFILE，其他表用 ORC。本批基线日期为 dt=2025-01-05。")
    add_heading(doc, "3.5  粒度与主键设计", 2)
    add_para(doc, "关键表粒度如下：dwd_order_detail 以 order_id 为唯一键；dwd_order_quarantine 以 (order_id, rn) 保留每条被隔离记录；dwd_user_dim 以 user_id 为粒度；dwd_product_dim 以 product_id 为粒度；dwd_review_detail 以 review_id 为粒度。DWS 层按主题选择粒度：用户活跃度为 user_id，日活为 stat_date，月度复购为 stat_month，商品排行为 product_id，RFM 为 user_id，品类情感为 category，渠道转化为 register_channel。ADS 层粒度分别是单行 KPI、activity_tier、商品 TOP20、RFM 客群和 category。")

    # 第 4 章
    add_page_break(doc)
    add_heading(doc, "4  数仓实现与数据治理", 1)
    add_heading(doc, "4.1  ODS 层实现", 2)
    add_para(doc, "ODS 层由 3 张贴源文本表和 3 张类型规范化 ORC 分区表组成。源 CSV 使用 OpenCSVSerde 读取并跳过表头；上传前通过 `prepare_data.sh` 去掉 BOM、将 CRLF 转成 LF。类型规范化时，ID 转 BIGINT，数量/年龄/评分转 INT，金额/单价转 DECIMAL(14,2)，时间转 TIMESTAMP；并补充 `etl_load_time` 与 `src_file`。本批 ODS 行数为订单 382,287、用户 98,673、评论 20,000，与源文件一致。")
    add_heading(doc, "4.2  DWD 层实现", 2)
    add_para(doc, "订单判定中间表先按 order_id 去重，再依次打 8 个异常标记，并按优先级生成隔离原因码；有效订单明细和隔离区都从判定表派生，因此可以保证两者互斥且并集覆盖全部源订单。8 类原因码及本批结果如表 5 所示。")
    add_table(doc, "隔离原因码及本批分布", ["优先级", "原因码", "原因", "本批行数"], [
        ["1", "Q01", "主键空", "0"],
        ["2", "Q02", "重复", "0"],
        ["3", "Q03", "时间空", "0"],
        ["4", "Q04", "状态非法", "0"],
        ["5", "Q05", "取消", "19,265"],
        ["6", "Q06", "待支付", "19,222"],
        ["7", "Q07", "早于上架", "19,274"],
        ["8", "Q08", "金额异常", "0"],
        ["", "", "合计", "57,761"],
    ], widths=[1.8, 2.0, 5.0, 3.5], font_size=9.5, align_center=True)
    add_para(doc, "金额异常判定是本项目最重要的治理判断。直接比较 amount 与 price×quantity 会产生 115,025 条“异常”，但这些差异全部能被促销类型解释。若直接全部隔离，会误删 30.09% 的促销订单，使 GMV 和订单量系统性低估。正确的判定如下：")
    add_code(doc, """CASE promotion_type
    WHEN 'Coupon'        THEN 0.90
    WHEN 'FlashSale'     THEN 0.80
    WHEN 'FullDiscount'  THEN 0.85
    ELSE 1.00
END AS discount_rate

expected_amount = ROUND(price * quantity * discount_rate, 2)
flag_amount_abnormal = ABS(amount - expected_amount) > 0.01""")
    add_para(doc, "按上述口径，本批金额异常为 0；质量规则 DQ15 的备注中保留“直接比对会误报 115,025 条”的提示。金额异常判定使用 ±0.01 的容差，以吸收两位小数舍入带来的 1 分钱差异。")
    add_para(doc, "用户维度保留源表累计购买次数、金额、最近购买时间（以 src_ 前缀），同时按有效订单明细重算 ord_cnt、ord_amount、last_order_time，并分别输出次数一致性、金额一致性、最近购买时间一致性标记；三项中有任一不一致即 stat_mismatch_flag='Y'。商品维度取商品属性；评论明细解析“品类｜正文”、生成情感标签，并校验订单存在性与有效性。")
    add_heading(doc, "4.3  DWS 层与 ADS 层实现", 2)
    add_para(doc, "DWS 层共 7 张主题汇总表：用户活跃度按最近一次有效购买天数分为高活跃（≤30 天）、中活跃（31~90 天）、低活跃（91~180 天）、沉睡（>180 天或从未有效购买）；日活趋势按日期聚合有效购买用户数、订单数、GMV 与客单价；月度复购按月份统计当月购买用户数与当月内复购用户数；商品排行输出 GMV 排序与销量排序；RFM 按 R/F/M 三分位/分档阈值打分并映射为八类客群；品类情感按评论前缀聚合；渠道转化按注册渠道输出注册、购买、复购与累计行为转化率。")
    add_para(doc, "ADS 层共 5 张结果表：核心 KPI、活跃层级分布、商品 TOP20、RFM 客群结构和品类经营绩效。核心 KPI 需要纳入数据质量得分，因此 META 质量规则在 ADS KPI 之前生成；22 张核心表行数核对在 ADS 之后执行。")
    add_heading(doc, "4.4  META 层与质量规则", 2)
    add_para(doc, "质量层共 18 条规则，覆盖完整性、唯一性、有效性、一致性、业务时序、枚举、守恒和下游校验。阻断级规则失败时，`quality_gate.sh` 退出码非 0，`run_all.sh` 中止 ADS 及后续导出；非阻断级规则违规记为 WARN 并继续。本批结果为 17 PASS、1 WARN、0 FAIL。")
    add_table(doc, "18 条质量规则结果", ["编号", "规则名称", "级别", "违规数", "状态"], [
        ["DQ01", "ODS 订单行数核对", "阻断", "0", "PASS"],
        ["DQ02", "ODS 用户行数核对", "阻断", "0", "PASS"],
        ["DQ03", "ODS 评论行数核对", "阻断", "0", "PASS"],
        ["DQ04", "订单主键/外键非空", "阻断", "0", "PASS"],
        ["DQ05", "有效订单主键唯一", "阻断", "0", "PASS"],
        ["DQ06", "明细与隔离守恒", "阻断", "0", "PASS"],
        ["DQ07", "商品 GMV 下游核对", "阻断", "0", "PASS"],
        ["DQ08", "品类评论数下游核对", "阻断", "0", "PASS"],
        ["DQ09", "订单状态枚举有效", "非阻断", "0", "PASS"],
        ["DQ10", "促销类型枚举有效", "非阻断", "0", "PASS"],
        ["DQ11", "下单/上架时间非空", "非阻断", "0", "PASS"],
        ["DQ12", "购买数量范围有效", "非阻断", "0", "PASS"],
        ["DQ13", "金额与单价为正", "非阻断", "0", "PASS"],
        ["DQ14", "有效订单时序合法", "阻断", "0", "PASS"],
        ["DQ15", "有效订单金额符合促销折扣", "阻断", "0", "PASS"],
        ["DQ16", "用户源统计与明细一致性", "非阻断", "98,673", "WARN"],
        ["DQ17", "评论评分范围有效", "非阻断", "0", "PASS"],
        ["DQ18", "评论关联与时序合法", "非阻断", "0", "PASS"],
    ], widths=[1.3, 7.2, 1.8, 2.5, 1.8], font_size=9, align_center=True)
    add_para(doc, "唯一的 WARN 是 DQ16：用户表累计购买统计与有效订单明细大面积不一致。由于 DWD 已经按明细重算并打标，下游统一使用重算列，因此该问题不阻断主链路，但必须保留 WARN。另一项关键校验是 DQ06 守恒：324,526 条有效订单 + 57,761 条隔离订单 = 382,287 条源订单，规则通过。")
    add_heading(doc, "4.5  行数与下游核对", 2)
    add_para(doc, "META 层的行数核对覆盖 22 张核心表：ODS 6 张、DWD 4 张（订单判定、有效订单明细、隔离区、评论明细）、DWS 7 张、ADS 5 张；两张维表（user_dim 98,673 行、product_dim 1,000 行）单独校验。本批 22 张表全部与基线一致。下游 DQ07 比较 dws_product_rank 的 GMV 合计与 DWD 明细 GMV 合计，DQ08 比较 dws_category_sentiment 的评论数与 DWD 评论明细行数，两者均通过。")

    # 第 5 章
    add_page_break(doc)
    add_heading(doc, "5  指标计算与结果分析", 1)
    add_heading(doc, "5.1  核心 KPI", 2)
    add_para(doc, "在 dt=2025-01-05 批次下，有效订单 = Paid/Shipped/Delivered 且不在隔离区的订单。核心 KPI 如表 7 所示。")
    add_table(doc, "核心 KPI（dt=2025-01-05）", ["指标", "本批值", "说明"], [
        ["GMV", "565,810,300.39 元", "有效订单 amount 合计"],
        ["有效订单数", "324,526", "隔离 57,761 条，隔离率 15.11%"],
        ["购买用户数", "90,038", "至少有一笔有效订单的去重用户"],
        ["客单价 AOV", "1,743.50 元", "GMV / 有效订单数"],
        ["ARPU", "6,284.13 元", "GMV / 购买用户数"],
        ["复购用户占比", "82.73%", "有效订单数 ≥2 的购买用户占比（74,488 人）"],
        ["评论数 / 平均评分", "20,000 条 / 4.20 分", "评分 1~5 分制"],
        ["好评率", "79.84%", "评分 ≥4 的评论占比（15,969 条）"],
        ["质量规则", "17 PASS / 1 WARN / 0 FAIL", "18 条规则，接受率 100%"],
    ], widths=[3.6, 4.6, 7.4], font_size=9.5)
    add_heading(doc, "5.2  用户活跃与复购", 2)
    add_para(doc, "用户活跃层级按距批次日期的最近一次有效购买天数划分，本批结果如表 8 所示。中活跃用户人数最多（40,264 人，占 40.81%），贡献 48.11% 的 GMV；沉睡用户 15,231 人（15.44%），其中 8,635 人从未有效购买，GMV 贡献仅 3.61%。高活跃用户只有 22,232 人（22.53%），却贡献 30.14% 的 GMV，人均 GMV 最高。")
    add_table(doc, "活跃层级分布", ["活跃层级", "用户数", "用户占比", "GMV 占比"], [
        ["高活跃", "22,232", "22.53%", "30.14%"],
        ["中活跃", "40,264", "40.81%", "48.11%"],
        ["低活跃", "20,946", "21.23%", "18.14%"],
        ["沉睡", "15,231", "15.44%", "3.61%"],
    ], widths=[3.0, 3.2, 3.5, 3.5], font_size=9.5, align_center=True)
    add_para(doc, "月度复购率从 2024-01 的 9.26% 上升到 2024-12 的 57.77%，与购买用户的持续扩张同步；2025-01 只有 1~2 日数据，标记为 partial month 并在趋势图中剔除。需要注意的是，KPI 中的复购用户占比（82.73%）是整批数据、按用户维度的“是否再次购买”，月度复购率则将范围限定为“当月内是否再次购买”，两者口径不同，看板在对应区块分别做了说明。")
    add_heading(doc, "5.3  商品与品类", 2)
    add_para(doc, "按有效订单 GMV 排序，第 1 名商品为小米 Xiaomi Book Air（product_id 200236），GMV 7,578,120.03 元，占全站 GMV 的 1.34%；TOP20 合计占全站 GMV 的 21.48%，且 TOP20 全部为 3C 电子。")
    add_para(doc, "品类层面，3C 电子以 87.39% 的 GMV 份额占据绝对主导，其余四类合计仅 12.61%：服装鞋帽 5.28%、美妆护肤 3.70%、家居日用 2.03%、食品生鲜 1.60%。3C 电子的客单价为 6,924.91 元，远高于食品生鲜的 126.22 元；这一结构说明平台 GMV 高度依赖高客单价品类，在分析品类情感和渠道 ARPU 时必须同时结合品类结构。")
    add_heading(doc, "5.4  RFM 消费分层", 2)
    add_para(doc, "RFM 将有效购买用户分为八类客群。重要价值客户 13,063 人（14.51%）贡献 35.01% 的 GMV；重要保持客户 10,587 人（11.76%）贡献 27.01%；重要挽留客户 8,443 人（9.38%）贡献 16.35%；三者合计贡献 78.37% 的 GMV。一般挽留客户人数最多（26,694 人，29.65%），GMV 贡献却只有 5.05%，是最适合低成本召回的人群。")
    add_table(doc, "RFM 客群结构", ["客群", "用户数", "用户占比", "GMV 占比"], [
        ["重要价值客户", "13,063", "14.51%", "35.01%"],
        ["重要发展客户", "3,922", "4.36%", "7.69%"],
        ["重要保持客户", "10,587", "11.76%", "27.01%"],
        ["重要挽留客户", "8,443", "9.38%", "16.35%"],
        ["一般价值客户", "8,275", "9.19%", "3.41%"],
        ["一般发展客户", "10,998", "12.21%", "2.26%"],
        ["一般保持客户", "8,056", "8.95%", "3.23%"],
        ["一般挽留客户", "26,694", "29.65%", "5.05%"],
    ], widths=[4.2, 3.0, 3.0, 3.0], font_size=9.5, align_center=True)
    add_heading(doc, "5.5  品类情感与渠道转化", 2)
    add_para(doc, "按评论内容前缀解析品类，正面评价（4~5 星）占比在 79.42%~80.27% 之间：食品生鲜最高（80.27%），家居日用最低（79.42%）；五个品类的平均评分都在 4.18~4.22 分之间，整体口碑较稳定。情感指标为“评分映射”口径，评论原文和解析后的正文均保留在 dwd_review_detail，便于后续做关键词或模型分析。")
    add_para(doc, "渠道层面，Android Market 贡献 30.01% 的 GMV，App Store 贡献 29.85%，WeChat 20.18%，Web 14.97%，Referral 5.00%。各渠道购买率在 90.70%~91.39% 之间，复购率在 82.62%~83.29% 之间，差异较小；ARPU 最高的是 WeChat（5,799.84 元）。该批数据的渠道差异主要体现在规模与 GMV 贡献，而不是单用户转化效率；另外 click_count/cart_count 是累计值且全量用户均大于 0，因此点击/加购的行为转化采用次数口径。")

    # 第 6 章
    add_page_break(doc)
    add_heading(doc, "6  可视化看板实现", 1)
    add_heading(doc, "6.1  MySQL 结果库", 2)
    add_para(doc, "Hive 侧导出的 10 类结果包括 5 张 ADS 表和 5 张 DWS 表：ads_core_kpi、ads_activity_level_dist、ads_product_top20、ads_rfm_structure、ads_category_performance，以及 dws_daily_active、dws_monthly_repurchase、dws_product_rank、dws_category_sentiment、dws_channel_conversion。`viz_mysql/sql/01_ecom_dw_schema.sql` 负责创建结果表和主键；`load_results.py` 负责 Drop/重建、清空、装载和行数校验；`export_dashboard_data.py` 从 MySQL 读取这 10 张表并生成离线数据文件。")
    add_heading(doc, "6.2  看板页面与图表", 2)
    add_para(doc, "看板页面共 7 个区块、14 张 ECharts 图表，结构与任务书的“7 个区块、至少 11 张图表”要求对应。区块分别为：① 经营总览；② 用户活跃与复购；③ 活跃层级；④ 商品与品类；⑤ RFM 消费分层；⑥ 品类口碑与经营绩效；⑦ 渠道转化。主要指标卡包括 GMV、有效订单、购买用户、客单价、ARPU、复购用户占比、隔离率和好评率。")
    add_table(doc, "看板区块与图表", ["区块", "图表/内容", "数据来源"], [
        ["01 经营总览", "KPI 卡片 + GMV/有效订单日趋势（近30天/近90天/全年）", "ads_core_kpi、dws_daily_active"],
        ["02 活跃与复购", "日活与7日均线；月度复购率与购买用户", "dws_daily_active、dws_monthly_repurchase"],
        ["03 活跃层级", "用户人数占比；用户占比 vs GMV 占比", "ads_activity_level_dist"],
        ["04 商品与品类", "商品 TOP20（GMV/销量切换）；品类 GMV 扇区", "dws_product_rank、ads_category_performance"],
        ["05 RFM", "客群人数；各客群 GMV 占比", "ads_rfm_structure"],
        ["06 口碑", "品类好评/中评/差评；客单价 vs 好评率气泡", "dws_category_sentiment、ads_category_performance"],
        ["07 渠道", "注册→购买→复购漏斗；渠道 GMV 份额；渠道转化率", "dws_channel_conversion"],
    ], widths=[2.4, 8.2, 5.0], font_size=9)
    add_figure(doc, "dashboard_top.png", "经营看板总览（离线页面）", width_cm=15.5)
    add_heading(doc, "6.3  交互与口径提示", 2)
    add_para(doc, "看板提供两类交互：日趋势可在近 30 天、近 90 天、全年之间切换；商品排行可在 GMV 排名和销量排名之间切换，切换时结论文字同步更新。页面顶部显示批次与质量摘要，整页所有比率和口径均在对应区块标注；KPI 卡片及图表配置中保留了数据来源与计算说明。")
    add_figure(doc, "dashboard_rfm.png", "RFM 消费分层区块", width_cm=15.0)
    add_para(doc, "离线可用性通过两点保证：一是 ECharts 与全部样式、数据均为本地文件，不依赖 CDN；二是数据通过 `dashboard_data.js` 中的 `window.DASHBOARD_DATA` 注入页面，双击 `index.html` 即可打开，不需要启动服务器。数据刷新流程为：Hive 导出 CSV → MySQL 装载 → `export_dashboard_data.py` 重新生成 JS。")
    add_figure(doc, "dashboard_channel.png", "渠道转化区块", width_cm=15.0)

    # 第 7 章
    add_page_break(doc)
    add_heading(doc, "7  系统测试与验证", 1)
    add_heading(doc, "7.1  测试方法", 2)
    add_para(doc, "项目从四个层面验证：数据一致性（ODS 行数、明细/隔离守恒、下游 GMV 与评论数核对）、质量规则（18 条规则的违规数与状态）、结果可装载性（10 类 CSV 装载 MySQL 后的行数与 KPI）、看板可用性（14 个 ECharts 容器渲染、无浏览器控制台报错、交互切换有效）。")
    add_para(doc, "本机 Windows 环境使用 DuckDB 2.0.1 与 MySQL 8.0.46 完成本地验证；目标 CentOS + Hadoop 3.4.1 + Hive 3.1.3 环境按《ETL 手册》执行同一套 SQL，并以 `validation_report.md`、`meta_dq_rule_result` 和导出 CSV 进行对照。")
    add_heading(doc, "7.2  数据与质量测试结果", 2)
    add_table(doc, "测试结果", ["测试项", "结果"], [
        ["ODS 行数", "订单 382,287 / 用户 98,673 / 评论 20,000，全部匹配"],
        ["DWD 明细 + 隔离", "324,526 + 57,761 = 382,287，守恒通过"],
        ["18 条质量规则", "17 PASS，1 WARN（DQ16），0 FAIL（阻断级）"],
        ["22 张核心表行数", "22/22 PASS"],
        ["MySQL 装载", "10 张结果表行数：1/4/20/8/5/367/13/1000/5/5"],
        ["看板渲染", "14 个 ECharts 容器全部有数据，无 console error"],
        ["交互", "日趋势时间切换、商品 GMV/销量切换均生效，结论同步更新"],
        ["本地流水线连续运行", "两次运行输出 CSV 一致（不含运行时间字段）"],
    ], widths=[4.5, 11.0], font_size=9.5)
    add_heading(doc, "7.3  看板测试", 2)
    add_para(doc, "使用无头浏览器（Microsoft Edge）以 1600×1180 视口打开离线页面，页面加载后检测到 14 个 canvas 图表，无 console error 与 page error；点击“销量”切换后商品结论从 GMV 第 1 名切换为销量第 1 名；点击“近30天”后日趋势重绘。页面所有数据来自本地 JS 文件，未发出网络请求。")
    add_heading(doc, "7.4  已知边界与改进方向", 2)
    add_para(doc, "第一，任务书中的核心指标基线值为空白，本报告以实际运行结果登记为本批基线；第二，Hive 侧结果需在目标 CentOS + Hadoop + Hive 环境按 ETL 手册执行同一套 SQL 并保存运行截图；第三，2025-01 为部分月，月度趋势图剔除；第四，点击/加购只有累计值，行为转化采用次数口径并在看板标注。后续可以引入调度与规则配置化、跨批次对账、迟到数据告警以及更多看板联动（如按品类筛选）。")

    # 第 8 章
    add_page_break(doc)
    add_heading(doc, "8  总结与展望", 1)
    add_para(doc, "本项目完成了从原始 CSV 到离线看板的完整链路：Hive 四层数仓加 META 质量层共 26 张表；8 类隔离原因、18 条质量规则、22 张核心表行数核对全部落地；MySQL 结果库与 10 类导出结果可直接回放；离线看板包含 7 个区块、14 张图表，能够双击打开且交互正常。")
    add_para(doc, "获得的主要经验有三点：一是数据治理要先理解业务，金额与单价×数量的差异不能简单判定为异常，促销折扣是必须结合的业务上下文；二是口径必须唯一，特别是“当月复购”和“整批复购”的差异、源表统计与明细重算的差异，需要在文档和看板上同时说明；三是“可追溯、可复现”比“多做一个图表”更重要，隔离区、守恒校验、质量门禁和一键脚本让结果可被复核。")
    add_para(doc, "不足之处在于：本机没有真实 Hive 集群，Hive SQL 的实际执行需在课程虚拟机中完成；质量规则仍以 SQL 和脚本为主，尚未做成可配置规则表；看板的维度联动还可以继续扩展。后续可将规则运行结果接入调度告警，增加跨批次对比和客户分群下钻，并探索 Spark SQL 或湖仓方案。")

    # 参考文献
    add_page_break(doc)
    add_heading(doc, "参考文献", 1)
    refs = [
        "河南工程学院. 《电商数据分析综合实践》课程设计任务书[Z]. 2026.",
        "Apache Software Foundation. Apache Hive Language Manual[EB/OL]. https://cwiki.apache.org/confluence/display/Hive/LanguageManual.",
        "Apache Software Foundation. Apache Hadoop 3.4.1 Documentation[EB/OL]. https://hadoop.apache.org/docs/r3.4.1/.",
        "Oracle Corporation. MySQL 8.0 Reference Manual[EB/OL]. https://dev.mysql.com/doc/refman/8.0/en/.",
        "Apache ECharts. Apache ECharts Documentation[EB/OL]. https://echarts.apache.org/.",
        "DuckDB Labs. DuckDB Documentation[EB/OL]. https://duckdb.org/docs/.",
    ]
    for i, ref in enumerate(refs, 1):
        p = doc.add_paragraph(style="Normal")
        p.paragraph_format.first_line_indent = Pt(0)
        p.paragraph_format.left_indent = Pt(0)
        add_rich_text(p, f"[{i}] {ref}", size=10.5)

    # 附录
    add_page_break(doc)
    add_heading(doc, "附录 A  交付目录与执行顺序", 1)
    add_para(doc, "项目根目录下各层文件与执行顺序如下：")
    add_code(doc, """ecom-dw/
├─ hive_dw/sql/       00_init → 01_ods_ddl → 02_ods_load → 03_dwd_ddl → 04_dwd_etl
│                     → 05_dws_ddl → 06_dws_etl → 07_meta_ddl → 08_meta_dq
│                     → 09_ads_ddl → 10_ads_etl → 11_meta_rowcount（质量门禁在 08 后）
├─ hive_dw/scripts/   prepare_data.sh / run_all.sh / quality_gate.sh / export_outputs.sh
├─ viz_mysql/         sql/01_ecom_dw_schema.sql、scripts/load_results.py、web/index.html
├─ output/            10 类 CSV + validation_report.md
├─ tools/             local_pipeline.py（DuckDB 本地验证）
└─ docs/              需求分析、数仓设计、指标口径、ETL手册、质量规则、环境手册""")
    add_heading(doc, "附录 B  核心运行命令", 1)
    add_code(doc, """# Hive 目标环境
bash hive_dw/scripts/prepare_data.sh /path/to/data
cd hive_dw && DT=2025-01-05 bash scripts/run_all.sh

# Windows 结果库与看板
python viz_mysql/scripts/load_results.py --host 127.0.0.1 --port 3306 \\
  --user root --password 你的密码 --data-dir output
python viz_mysql/scripts/export_dashboard_data.py --dt 2025-01-05

# 本地验证
python tools/local_pipeline.py --data-dir data --out-dir output""")
    add_para(doc, "说明：本报告的指标数值与质量规则结果均由项目脚本生成，完整字段口径、规则逻辑与环境搭建步骤见配套五份文档及《环境搭建与运行手册》。")

    doc.save(OUT)
    print("saved", OUT, "figures", fig_no, "tables", tab_no)


if __name__ == "__main__":
    build()
