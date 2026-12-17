#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""在用户最新版 PPT 第 13 页补充 Hive / MySQL 结果来源说明，不重建整份 PPT。"""
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
PPT = ROOT / "deliverables" / "答辩PPT_电商订单与用户行为离线数仓及经营看板.pptx"
BACKUP = ROOT / "_local" / "答辩PPT_用户最新版_改前备份_20261216_1020.pptx"

PANEL = "0B1C30"
LINE = "234866"
CYAN = "37D6FF"
GOLD = "FFC857"
MUTED = "AFC4DB"
WHITE = "EAF4FF"
CN = "Microsoft YaHei"


def set_font(run, size, bold, color, latin=CN, ea=CN):
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = RGBColor.from_string(color)
    run.font.name = latin
    rPr = run._r.get_or_add_rPr()
    for tag in ("a:ea", "a:cs"):
        el = rPr.find(qn(tag))
        if el is None:
            el = rPr.makeelement(qn(tag), {})
            rPr.append(el)
        el.set("typeface", ea if tag == "a:ea" else latin)


def add_runs(paragraph, parts, size=8.6):
    for text, bold, color in parts:
        run = paragraph.add_run()
        run.text = text
        set_font(run, size, bold, color)


def main():
    prs = Presentation(str(PPT))
    slide = prs.slides[12]  # 第 13 页，页码 13/16

    # 删除旧的“结果文件”脚注；同时删除之前写入的来源说明，保证可重复执行
    for shape in list(slide.shapes):
        txt = shape.text.strip() if hasattr(shape, "text") else ""
        if txt.startswith("结果文件：") or shape.name == "结果来源说明":
            shape._element.getparent().remove(shape._element)

    # 保存改前备份（只在首次运行且备份不存在时）
    if not BACKUP.exists():
        import shutil
        shutil.copy2(PPT, BACKUP)

    # 新增“结果来源说明”条带
    top, left, width, height = 6.34, 0.62, 12.10, 0.60
    shape = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE,
        Inches(left), Inches(top), Inches(width), Inches(height)
    )
    shape.name = "结果来源说明"
    shape.fill.solid()
    shape.fill.fore_color.rgb = RGBColor.from_string(PANEL)
    shape.line.color.rgb = RGBColor.from_string(LINE)
    shape.line.width = Pt(0.8)
    try:
        shape.adjustments[0] = 0.07
    except Exception:
        pass

    tf = shape.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.12)
    tf.margin_right = Inches(0.1)
    tf.margin_top = Inches(0.045)
    tf.margin_bottom = Inches(0.035)
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE

    lines = [
        [
            ("Hive 离线数仓", True, CYAN),
            ("（00→11 SQL）：ODS→DWD→DWS→ADS + META；订单守恒 / 质量门禁 / 22 表核对 / 核心指标。", False, MUTED),
        ],
        [
            ("MySQL 结果库", True, GOLD),
            ("（ecom_dw，已实测装载）：10 张结果表（5 ADS + 5 DWS）→ dashboard_data.js → 看板 7 区块 / 14 图；结果文件在 output/。", False, MUTED),
        ],
    ]
    for i, parts in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = PP_ALIGN.LEFT
        p.line_spacing = 1.0
        p.space_after = Pt(0)
        add_runs(p, parts, size=9.0)

    # 清理之前添加的备注提醒
    notes = slide.notes_slide.notes_text_frame
    if "讲稿提醒" in notes.text:
        notes.text = notes.text.split("\n讲稿提醒")[0]

    prs.save(str(PPT))
    print("updated", PPT)


if __name__ == "__main__":
    main()
