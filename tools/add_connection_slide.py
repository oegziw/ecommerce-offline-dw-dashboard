#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""在用户最新版答辩 PPT 中插入一页：Hive 与 MySQL 如何连接。"""
from __future__ import annotations

import re
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
PPT = ROOT / "deliverables" / "答辩PPT_电商订单与用户行为离线数仓及经营看板.pptx"
BACKUP = ROOT / "_local" / "答辩PPT_用户最新版_连接页前_20261216_1055.pptx"
BG = ROOT / "_local" / "ppt_bg.png"

PANEL = "0B1C30"
PANEL2 = "0C2136"
CODEBG = "071726"
LINE = "234866"
CODE_LINE = "1B3A58"
TEXT = "EAF4FF"
MUTED = "9AB3CF"
FAINT = "66809E"
CYAN = "37D6FF"
TEAL = "32E0B3"
GOLD = "FFC857"
PURPLE = "A691FF"
WHITE = "FFFFFF"

CN = "Microsoft YaHei"
CODE_FONT = "Consolas"
NUM = "Bahnschrift"


def rgb(h):
    return RGBColor.from_string(h)


def set_font(run, size, bold=False, color=TEXT, latin=CN, ea=CN):
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = rgb(color)
    run.font.name = latin
    rPr = run._r.get_or_add_rPr()
    for tag in ("a:ea", "a:cs"):
        el = rPr.find(qn(tag))
        if el is None:
            el = rPr.makeelement(qn(tag), {})
            rPr.append(el)
        el.set("typeface", ea if tag == "a:ea" else latin)


def add_text(slide, x, y, w, h, text, *, size=12, color=TEXT, bold=False,
             align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, line_spacing=1.1,
             latin=CN, ea=CN, margin=0.02):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(margin)
    tf.margin_top = tf.margin_bottom = Inches(margin)
    tf.vertical_anchor = anchor
    for i, line in enumerate(str(text).split("\n")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = line_spacing
        p.space_after = Pt(0)
        run = p.add_run()
        run.text = line
        set_font(run, size, bold, color, latin, ea)
    return box


def add_rich_text(slide, x, y, w, h, paragraphs, *, size=12, line_spacing=1.1,
                  align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, margin=0.02,
                  latin=CN, ea=CN):
    """paragraphs: [[(text, bold, color), ...], ...]"""
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(margin)
    tf.margin_top = tf.margin_bottom = Inches(margin)
    tf.vertical_anchor = anchor
    for i, parts in enumerate(paragraphs):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = line_spacing
        p.space_after = Pt(0)
        for text, bold, color in parts:
            run = p.add_run()
            run.text = text
            set_font(run, size, bold, color, latin, ea)
    return box


def add_panel(slide, x, y, w, h, *, fill=PANEL, line=LINE, radius=0.05, line_width=0.9):
    shape = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h)
    )
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb(fill)
    if line:
        shape.line.color.rgb = rgb(line)
        shape.line.width = Pt(line_width)
    else:
        shape.line.fill.background()
    shape.shadow.inherit = False
    try:
        shape.adjustments[0] = radius
    except Exception:
        pass
    return shape


def add_line(slide, x1, y1, x2, y2, color=LINE, width=0.8):
    line = slide.shapes.add_connector(
        MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2)
    )
    line.line.color.rgb = rgb(color)
    line.line.width = Pt(width)
    return line


def add_chip(slide, x, y, w, h, text, *, fill=PANEL2, line=LINE, color=TEXT,
             size=10.5, bold=True):
    shape = add_panel(slide, x, y, w, h, fill=fill, line=line, radius=0.35)
    tf = shape.text_frame
    tf.clear()
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(0.02)
    tf.margin_top = tf.margin_bottom = Inches(0.0)
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = text
    set_font(r, size, bold, color)
    return shape


def add_header(slide, kicker, title, subtitle):
    add_text(slide, 0.62, 0.28, 9.8, 0.25, kicker, size=10.5, color=CYAN, bold=True)
    add_text(slide, 0.62, 0.5, 12.05, 0.62, title, size=26, color=WHITE, bold=True, line_spacing=1.0)
    add_line(slide, 0.62, 1.27, 12.72, 1.27, color="1B3A58", width=0.8)
    add_text(slide, 0.63, 1.31, 11.9, 0.28, subtitle, size=12, color=MUTED)


def add_footer(slide, page):
    add_line(slide, 0.62, 7.05, 12.72, 7.05, color="15304A", width=0.7)
    add_text(slide, 0.62, 7.12, 8.6, 0.22,
             "电商订单与用户行为离线数仓及经营看板  ·  管铭佳 202410917438",
             size=8.5, color=FAINT)
    add_text(slide, 11.25, 7.12, 1.45, 0.22, f"{page:02d} / 17",
             size=8.5, color=FAINT, align=PP_ALIGN.RIGHT, latin=NUM)


def delete_existing_connection_slide(prs):
    """重复运行时删掉上一版连接页。"""
    for slide in list(prs.slides):
        texts = [sh.text.strip() for sh in slide.shapes if hasattr(sh, "text")]
        if texts and texts[0] == "14 / Hive 与 MySQL 连接":
            sldIdLst = prs.slides._sldIdLst
            for sldId in list(sldIdLst):
                if int(sldId.id) == slide.slide_id:
                    rId = sldId.rId
                    sldIdLst.remove(sldId)
                    prs.part.drop_rel(rId)
                    break
            break


def main():
    if not BG.exists():
        raise SystemExit(f"background not found: {BG}")
    if not BACKUP.exists():
        import shutil
        shutil.copy2(PPT, BACKUP)

    prs = Presentation(str(PPT))
    delete_existing_connection_slide(prs)

    slide = prs.slides.add_slide(prs.slide_layouts[6])
    slide.shapes.add_picture(str(BG), 0, 0, width=prs.slide_width, height=prs.slide_height)

    add_header(
        slide,
        "14 / Hive 与 MySQL 连接",
        "Hive 与 MySQL：两条连接线",
        "Hive SQL 在 Hive 执行；MySQL 8.0 存 Hive 元数据与看板结果；Hive 数据文件在 HDFS",
    )

    # 左侧：Hive Metastore → MySQL hive
    add_panel(slide, 0.62, 1.65, 5.75, 4.18, fill=PANEL, line=LINE)
    add_rich_text(slide, 0.87, 1.80, 5.25, 0.36,
                  [[("① ", True, CYAN), ("元数据连接：Hive Metastore → MySQL hive", True, TEXT)]],
                  size=13.2)
    add_chip(slide, 0.87, 2.28, 2.10, 0.40, "Hive Metastore", color="DDF2FF", fill=PANEL2, line="2D5875", size=10.2)
    add_text(slide, 3.02, 2.05, 0.55, 0.20, "JDBC", size=8.5, color=CYAN, bold=True, align=PP_ALIGN.CENTER)
    add_text(slide, 3.05, 2.28, 0.40, 0.40, "→", size=18, color=CYAN, bold=True, align=PP_ALIGN.CENTER)
    add_chip(slide, 3.48, 2.28, 2.45, 0.40, "MySQL 8.0 · hive", color=GOLD, fill=PANEL2, line="5B4824", size=10.2)

    add_panel(slide, 0.87, 2.83, 5.25, 1.92, fill=CODEBG, line=CODE_LINE, radius=0.04)
    code_lines = (
        "hive-site.xml\n"
        "javax.jdo.option.ConnectionURL =\n"
        "  jdbc:mysql://ecom01:3306/hive\n"
        "javax.jdo.option.ConnectionDriverName =\n"
        "  com.mysql.cj.jdbc.Driver\n"
        "mysql-connector-j-8.0.x.jar → $HIVE_HOME/lib/\n"
        "schematool -dbType mysql -initSchema"
    )
    add_text(slide, 1.02, 2.90, 4.95, 1.80, code_lines, size=9.4, color="CFE8FF",
             latin=CODE_FONT, line_spacing=1.12)
    add_text(slide, 0.88, 4.95, 5.20, 0.42,
             "Hive 数据文件仍在 HDFS；MySQL hive 库存表结构 / 分区 / 权限等元数据。",
             size=9.4, color=MUTED, line_spacing=1.15)
    add_text(slide, 0.88, 5.38, 5.20, 0.24,
             "HiveServer2：jdbc:hive2://ecom01:10000/default",
             size=9.5, color=CYAN, latin=CODE_FONT)

    # 右侧：Hive 结果 → MySQL ecom_dw → 看板
    add_panel(slide, 6.62, 1.65, 6.10, 4.18, fill=PANEL, line=LINE)
    add_rich_text(slide, 6.87, 1.80, 5.6, 0.36,
                  [[("② ", True, GOLD), ("结果连接：Hive 结果 → MySQL ecom_dw → 看板", True, TEXT)]],
                  size=13.2)
    add_line(slide, 6.99, 2.42, 6.99, 4.75, color="2A4865", width=1.1)
    rows = [
        ("HiveServer2 :10000 / Hive SQL 00→11", CYAN),
        ("output/*.csv（10 类导出）", "B9D2E8"),
        ("load_results.py（PyMySQL）", TEAL),
        ("MySQL ecom_dw（5 ADS + 5 DWS）", GOLD),
        ("export_dashboard_data.py", TEAL),
        ("dashboard_data.js → ECharts 看板", PURPLE),
    ]
    for i, (txt, color) in enumerate(rows):
        yy = 2.28 + i * 0.42
        dot = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(6.92), Inches(yy + 0.07),
                                     Inches(0.15), Inches(0.15))
        dot.fill.solid()
        dot.fill.fore_color.rgb = rgb(color)
        dot.line.fill.background()
        dot.shadow.inherit = False
        add_text(slide, 7.17, yy, 5.35, 0.30, txt, size=10.2, color=color, line_spacing=1.0)
    add_text(slide, 6.87, 5.00, 5.60, 0.60,
             "看板数据由 export_dashboard_data.py 从 ecom_dw 导出为 dashboard_data.js；\n前端只读这个离线文件，不直连 Hive。",
             size=9.2, color=MUTED, line_spacing=1.15)

    # 底部总结
    add_panel(slide, 0.62, 5.96, 12.10, 0.90, fill="0B2234", line="1B4963", radius=0.05)
    add_rich_text(slide, 0.86, 6.05, 11.65, 0.70, [
        [("执行分工：", True, CYAN),
         ("Hive 执行 00→11 SQL（ODS→DWD→DWS→ADS + META），数据文件在 HDFS；MySQL 只存元数据与看板结果。", False, "CFE3F5")],
        [("连接路径：", True, GOLD),
         ("元数据走 JDBC（hive-site.xml）；结果走 CSV + PyMySQL（load_results.py）；看板读取 dashboard_data.js。", False, "CFE3F5")],
    ], size=9.0, line_spacing=1.08)

    # 插到工程交付之后、分工总结之前
    slide_ids = list(prs.slides._sldIdLst)
    new_id = slide_ids[-1]
    team_id = slide_ids[14]  # 旧第 15 页“分工与总结”
    prs.slides._sldIdLst.remove(new_id)
    team_pos = list(prs.slides._sldIdLst).index(team_id)
    prs.slides._sldIdLst.insert(team_pos, new_id)

    # 更新各部门的 kicker 编号
    for shape in list(prs.slides[15].shapes):
        if hasattr(shape, "text") and shape.text.strip() == "14 / 分工与总结":
            shape.text_frame.paragraphs[0].runs[0].text = "15 / 分工与总结"

    # 更新页码为 /17
    for idx, s in enumerate(prs.slides, start=1):
        for shape in list(s.shapes):
            if not hasattr(shape, "text"):
                continue
            txt = shape.text.strip()
            if re.fullmatch(r"\d{1,2}\s*/\s*16", txt):
                for p in shape.text_frame.paragraphs:
                    for r in p.runs:
                        r.text = f"{idx:02d} / 17"

    add_footer(slide, 15)

    # 演讲备注：只写技术说明，不添加答辩建议
    slide.notes_slide.notes_text_frame.text = (
        "这一页说明 Hive 与 MySQL 的连接方式。Hive 的元数据通过 JDBC 存在 MySQL 的 hive 库："
        "hive-site.xml 中配置 ConnectionURL 和 com.mysql.cj.jdbc.Driver，MySQL Connector/J 放到 $HIVE_HOME/lib，"
        "并用 schematool 初始化。Hive 的计算结果导出为 output 下的 CSV，再由 load_results.py 通过 PyMySQL "
        "装载到 MySQL 的 ecom_dw 库，共 10 张结果表（5 张 ADS + 5 张 DWS）。看板数据由 "
        "export_dashboard_data.py 从 MySQL 导出成 dashboard_data.js，前端不直连 Hive。"
    )

    prs.save(str(PPT))
    print("saved", PPT, "slides", len(prs.slides))


if __name__ == "__main__":
    main()
