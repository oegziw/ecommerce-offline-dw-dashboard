#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成课程设计答辩 PPT（16:9，深色数据大屏风格）。"""
from __future__ import annotations

import re
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "docs" / "figures"
LOCAL = ROOT / "_local"
OUT = ROOT / "deliverables" / "答辩PPT_电商订单与用户行为离线数仓及经营看板.pptx"
OUT.parent.mkdir(parents=True, exist_ok=True)

# 颜色
BG = "07111F"
PANEL = "0E2036"
PANEL2 = "0B1A2D"
LINE = "24425F"
TEXT = "EAF4FF"
MUTED = "9AB3CF"
FAINT = "66809E"
CYAN = "37D6FF"
TEAL = "32E0B3"
GOLD = "FFC857"
CORAL = "FF7D7D"
PURPLE = "A691FF"
BLUE = "5B8CFF"
PINK = "FF8FC8"
WHITE = "FFFFFF"

CN = "Microsoft YaHei"
NUM = "Bahnschrift"

W, H = 13.333, 7.5
prs = Presentation()
prs.slide_width = Inches(W)
prs.slide_height = Inches(H)
BLANK = prs.slide_layouts[6]

SLIDES = []  # (slide, notes)


def rgb(hexstr):
    return RGBColor.from_string(hexstr)


def set_run_font(run, size, bold=False, color=TEXT, latin=CN, ea=CN, italic=False):
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    run.font.color.rgb = rgb(color)
    run.font.name = latin
    rPr = run._r.get_or_add_rPr()
    for tag in ("a:ea", "a:cs"):
        el = rPr.find(qn(tag))
        if el is None:
            el = rPr.makeelement(qn(tag), {})
            rPr.append(el)
        el.set("typeface", ea if tag == "a:ea" else latin)


def add_text(slide, x, y, w, h, text, *, size=14, color=TEXT, bold=False,
             align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, line_spacing=1.12,
             latin=CN, ea=CN, space_after=0, margin=0.02, italic=False):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(margin)
    tf.margin_top = tf.margin_bottom = Inches(margin)
    tf.vertical_anchor = anchor
    lines = [str(line) for line in text.split("\n")]
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = line_spacing
        p.space_after = Pt(space_after)
        for part in re.split(r"(\*\*.*?\*\*)", line):
            if not part:
                continue
            b = part.startswith("**") and part.endswith("**")
            content = part[2:-2] if b else part
            run = p.add_run()
            run.text = content
            set_run_font(run, size, bold or b, color, latin, ea, italic)
    return box


def add_bullets(slide, x, y, w, h, items, *, size=14, color=TEXT, bullet_color=CYAN,
                line_spacing=1.25, space_after=7, marker="▍"):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(0.02)
    tf.margin_top = tf.margin_bottom = Inches(0.02)
    for i, item in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.line_spacing = line_spacing
        p.space_after = Pt(space_after)
        run = p.add_run()
        run.text = marker + "  "
        set_run_font(run, size * 0.85, True, bullet_color)
        for part in re.split(r"(\*\*.*?\*\*)", item):
            if not part:
                continue
            b = part.startswith("**") and part.endswith("**")
            content = part[2:-2] if b else part
            run = p.add_run()
            run.text = content
            set_run_font(run, size, b, color)
    return box


def add_rect(slide, x, y, w, h, fill=PANEL, line=LINE, radius=0.06, line_width=1.0, transparency=0):
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    try:
        shape.adjustments[0] = radius
    except Exception:
        pass
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb(fill)
    if line:
        shape.line.color.rgb = rgb(line)
        shape.line.width = Pt(line_width)
    else:
        shape.line.fill.background()
    shape.shadow.inherit = False
    if transparency:
        # 设置填充透明度
        srgbClr = shape.fill._xPr.solidFill.find(qn("a:srgbClr"))
        alpha = srgbClr.makeelement(qn("a:alpha"), {"val": str(int(transparency * 1000))})
        srgbClr.append(alpha)
    return shape


def add_line(slide, x1, y1, x2, y2, color=LINE, width=1.0):
    from pptx.enum.shapes import MSO_CONNECTOR
    line = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    line.line.color.rgb = rgb(color)
    line.line.width = Pt(width)
    return line


def add_chip(slide, x, y, w, h, text, *, color=TEXT, fill=PANEL2, border=LINE, size=10.5, bold=False):
    shape = add_rect(slide, x, y, w, h, fill=fill, line=border, radius=0.5)
    tf = shape.text_frame
    tf.word_wrap = False
    tf.margin_left = tf.margin_right = Inches(0.02)
    tf.margin_top = tf.margin_bottom = Inches(0.0)
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    run = p.add_run()
    run.text = text
    set_run_font(run, size, bold, color)
    return shape


def add_bg(slide):
    slide.shapes.add_picture(str(LOCAL / "ppt_bg.png"), 0, 0, width=Inches(W), height=Inches(H))


def add_header(slide, kicker, title, subtitle=None):
    add_text(slide, 0.62, 0.28, 9.8, 0.25, kicker, size=10.5, color=CYAN, bold=True)
    add_text(slide, 0.62, 0.5, 12.05, 0.62, title, size=26, color=WHITE, bold=True, line_spacing=1.0)
    add_line(slide, 0.62, 1.27, 12.72, 1.27, color="1B3A58", width=0.8)
    if subtitle:
        add_text(slide, 0.63, 1.31, 11.8, 0.28, subtitle, size=12, color=MUTED)


def add_footer(slide, page):
    add_line(slide, 0.62, 7.05, 12.72, 7.05, color="15304A", width=0.7)
    add_text(slide, 0.62, 7.12, 8.6, 0.22,
             "电商订单与用户行为离线数仓及经营看板  ·  管铭佳 202410917438",
             size=8.5, color=FAINT)
    add_text(slide, 11.25, 7.12, 1.45, 0.22, f"{page:02d} / {len(SLIDES) if SLIDES else 15:02d}",
             size=8.5, color=FAINT, align=PP_ALIGN.RIGHT, latin=NUM)


def new_slide(notes=""):
    slide = prs.slides.add_slide(BLANK)
    add_bg(slide)
    SLIDES.append((slide, notes))
    return slide


def add_image_panel(slide, img_path, x, y, w, h, caption=None, pad=0.1):
    add_rect(slide, x - pad, y - pad, w + pad * 2, h + pad * 2 + (0.26 if caption else 0),
             fill="091727", line="1E3A58", radius=0.04, transparency=0)
    slide.shapes.add_picture(str(img_path), Inches(x), Inches(y), width=Inches(w), height=Inches(h))
    if caption:
        add_text(slide, x - pad + 0.05, y + h + 0.02, w + pad * 2 - 0.1, 0.22, caption,
                 size=8.5, color=FAINT)


def add_card_title(slide, x, y, w, title, *, color=WHITE, size=16):
    add_text(slide, x, y, w, 0.32, title, size=size, color=color, bold=True)


def footer_page(slide, index):
    add_footer(slide, index)


# =====================================================================
# 1 封面
# =====================================================================
s = new_slide("各位老师好，我是管铭佳，202410917438。我做的是《电商数据分析综合实践》课程设计：电商订单与用户行为离线数仓及经营看板。下面用 10 分钟左右汇报：为什么做、怎么做、做出了什么结果，以及怎么验证。")
# 顶部小标签
add_chip(s, 0.7, 0.45, 4.35, 0.38, "《电商数据分析综合实践》课程设计答辩", color="CFF6FF", fill="0D253C", border="1F4B69", size=10.5)
add_chip(s, 10.05, 0.45, 2.62, 0.38, "2026.12  ·  dt=2025-01-05", color=GOLD, fill="14263B", border="4B4030", size=10.5)
# 标题
add_text(s, 0.72, 1.55, 8.9, 2.35, "电商订单与用户行为\n离线数仓及经营看板", size=39, color=WHITE, bold=True, line_spacing=1.06)
add_text(s, 0.76, 3.95, 8.8, 0.85, "从原始 CSV 到经营看板：口径唯一、数据可追溯的离线数仓实践", size=16, color="A9C5E2")
add_text(s, 0.76, 5.02, 7.7, 0.35, "管铭佳  ·  202410917438  ·  数据科学与大数据技术 2444", size=14.5, color="D7E9FB")
add_text(s, 0.76, 5.45, 7.7, 0.35, "指导教师：武泽  ·  河南工程学院软件学院", size=11.5, color=MUTED)
# 右侧指标卡
add_rect(s, 9.35, 1.5, 3.35, 4.55, fill="0B1C30", line="234866", radius=0.04, transparency=4)
add_text(s, 9.62, 1.78, 2.8, 0.28, "本批交付", size=11, color=CYAN, bold=True)
for i, (num, label, color) in enumerate([
    ("26", "张数仓表", CYAN),
    ("18", "条质量规则", TEAL),
    ("7", "个看板区块", GOLD),
    ("14", "张 ECharts 图表", PURPLE),
]):
    yy = 2.2 + i * 0.88
    add_text(s, 9.62, yy, 1.0, 0.55, num, size=30, color=color, bold=True, latin=NUM)
    add_text(s, 10.48, yy + 0.12, 1.9, 0.3, label, size=11.5, color=MUTED)
add_text(s, 9.62, 5.72, 2.8, 0.25, "离线可用 · 前端不直连 Hive", size=10, color=FAINT)
# 底部
add_text(s, 0.76, 6.66, 6.2, 0.3, "河南工程学院 · 软件学院  |  2026 年 12 月", size=10, color=FAINT)

# =====================================================================
# 2 背景与目标
# =====================================================================
s = new_slide("先说为什么。原始订单有重复、取消、待支付、时间倒挂和金额不一致；用户表的累计购买统计与明细大面积不一致；评论的品类信息藏在文本里。直接用原始文件做报表，口径会乱、结果也无法追溯。所以目标不是只做几张图，而是搭一条可重复执行的链路：口径唯一、脏数据不丢、质量可控、结果可解读、交付可复现。")
add_header(s, "01 / 项目背景与目标", "为什么需要一套离线数仓？", "业务问题不复杂，难的是数据不能被直接信任")
problems = [
    ("382,287 条订单", "重复、取消、待支付、早于上架、金额不一致", "不能直接拿来算 GMV 和复购", CYAN),
    ("98,673 名用户", "累计购买次数 / 金额 / 最近购买时间与明细大面积不一致", "需要按明细重算并打标", TEAL),
    ("20,000 条评论", "品类与情感藏在「品类｜正文」半结构化文本里", "需要解析后才能按品类汇总", GOLD),
]
for i, (num, desc, verdict, color) in enumerate(problems):
    y = 1.62 + i * 1.33
    add_rect(s, 0.62, y, 6.5, 1.13, fill="0C1E33", line="1F3A55", radius=0.05)
    add_rect(s, 0.62, y + 0.15, 0.05, 0.83, fill=color, line=None, radius=0.0)
    add_text(s, 0.86, y + 0.14, 2.0, 0.35, num, size=18, color=color, bold=True, latin=NUM)
    add_text(s, 2.82, y + 0.14, 3.95, 0.35, desc, size=11.5, color="D2E4F7")
    add_text(s, 0.86, y + 0.63, 5.95, 0.3, verdict, size=11.5, color=MUTED)
# 右侧目标
add_rect(s, 7.38, 1.62, 5.3, 4.97, fill="0B1C30", line="234866", radius=0.05, transparency=3)
add_text(s, 7.68, 1.84, 4.6, 0.35, "建设目标", size=17, color=WHITE, bold=True)
goals = [
    ("口径唯一", "同一指标在任意一层取数一致"),
    ("脏数据不丢", "隔离区保留原因与上下文"),
    ("质量可控", "阻断级失败即中止 ADS"),
    ("结果可解读", "每个结论能对应到图表和数值"),
    ("交付可复现", "换机器、按文档跑出同样结果"),
]
for i, (head, body) in enumerate(goals):
    yy = 2.38 + i * 0.78
    add_text(s, 7.68, yy, 0.55, 0.42, str(i + 1).zfill(2), size=15, color=GOLD, bold=True, latin=NUM)
    add_text(s, 8.22, yy - 0.02, 1.7, 0.3, head, size=12.5, color="E9F5FF", bold=True)
    add_text(s, 9.95, yy - 0.01, 2.4, 0.3, body, size=10.5, color=MUTED)
# 底部数据
add_text(s, 0.64, 5.85, 6.4, 0.26, "本批：dt=2025-01-05 · 覆盖 2024-01 至 2025-01-02 的有效订单", size=10.5, color=FAINT)
add_chip(s, 0.62, 6.28, 1.75, 0.38, "26 张表", color=CYAN, fill="0C2134", border="1F4B69")
add_chip(s, 2.48, 6.28, 2.15, 0.38, "18 条质量规则", color=TEAL, fill="0C2134", border="1F4B69")
add_chip(s, 4.74, 6.28, 2.35, 0.38, "7 区块 / 14 图表", color=GOLD, fill="0C2134", border="1F4B69")

# =====================================================================
# 3 数据探查
# =====================================================================
s = new_slide("这三个发现决定了治理方案。第一，115,025 条金额与单价乘数量不一致，全部是促销折扣造成的，不能当异常隔离，否则会误删 30% 的促销订单。第二，98,673 名用户的累计购买统计全都对不上明细，所以必须按明细重算并打标。第三，评论全部能关联订单，品类信息就藏在文本前缀里，解析后即可用于情感分析。")
add_header(s, "02 / 数据探查", "先看清数据，再谈口径", "三项关键发现，直接决定 DWD 与质量规则的设计")
findings = [
    ("115,025", "条金额与单价×数量不一致", "全部为促销折扣：Coupon 0.90 / FlashSale 0.80 / FullDiscount 0.85。按促销折扣校验后，金额异常 0 条——避免误隔离 30.09% 的促销订单。", GOLD),
    ("98,673", "名用户源统计与明细不一致", "保留源表的累计购买次数 / 金额 / 最近购买时间，按有效订单明细重算 ord_cnt / ord_amount / last_order_time，并打标 stat_mismatch_flag='Y'。", TEAL),
    ("20,000", "条评论全部关联订单", "解析 content 的「品类｜正文」前缀，品类与订单一致率 100%；以评分映射正面 / 中性 / 负面，支撑五个品类的口碑对比。", CYAN),
]
for i, (num, head, body, color) in enumerate(findings):
    y = 1.57 + i * 1.5
    add_rect(s, 0.62, y, 12.1, 1.27, fill="0C1E33", line="1F3A55", radius=0.04)
    add_text(s, 0.85, y + 0.13, 1.65, 0.5, num, size=25, color=color, bold=True, latin=NUM)
    add_text(s, 2.6, y + 0.15, 3.75, 0.32, head, size=13.5, color="E6F4FF", bold=True)
    add_text(s, 6.25, y + 0.16, 6.15, 0.88, body, size=10.5, color=MUTED, line_spacing=1.18)
add_rect(s, 0.62, 6.16, 12.1, 0.55, fill="0B2234", line="1B4963", radius=0.6)
add_text(s, 0.95, 6.28, 11.4, 0.28, "数据治理不是删数据，而是让每条数据都有去向：隔离区  /  按明细重算并打标  /  规则告警与门禁", size=12.5, color="CDEBFB")

# =====================================================================
# 4 总体架构
# =====================================================================
s = new_slide("这一页讲整体怎么走，就四步，加一道质量关。第一步叫 ODS：三份原始 CSV 原样收进来，只统一字段类型。第二步叫 DWD：把订单洗干净——重复的、取消的、待支付的、时间倒挂的、金额不对的，统统挑出来放进隔离区，不删除；剩下的有效订单才能拿来算数。第三步叫 DWS：把有效订单按主题汇总，比如用户活跃、复购、商品排行、RFM。第四步叫 ADS：把看板要用的指标算成 5 张结果表。旁边的 META 层专门管质量：18 条规则加 22 张表的行数核对，阻断级规则不过关，ADS 就不出结果。最后结果导出成 CSV 装进 MySQL，再由离线看板读取。")
add_header(s, "03 / 总体架构", "四层数仓 + META 质量层")
img = LOCAL / "ppt_architecture.png"
# 图片比例约 1.85，放在中间
slide_img_w = 9.4
slide_img_h = slide_img_w / 2210 * 1193
add_image_panel(s, img, (W - slide_img_w) / 2, 1.4, slide_img_w, slide_img_h, None, pad=0.08)
add_text(s, 0.65, 6.78, 12.0, 0.25, "一句话：三份 CSV 原样进来 → 洗掉问题订单（单独隔离，不删）→ 按主题汇总 → 算出看板指标；质量检查不过关就不出结果。", size=10.5, color=MUTED)

# =====================================================================
# 5 分层与表清单
# =====================================================================
s = new_slide("数仓一共 26 张表：ODS 6 张、DWD 6 张、DWS 7 张、ADS 5 张、META 2 张。DWD 明细 324,526 加隔离 57,761 等于源订单 382,287；22 张核心表行数核对全部通过。")
add_header(s, "04 / 数仓设计", "26 张表，各司其职", "按任务书基线：ODS 6 / DWD 6 / DWS 7 / ADS 5 / META 2")
layers = [
    ("ODS", "6 张", ["3 张贴源文本表", "3 张 ORC 分区表", "etl_load_time / src_file"], CYAN),
    ("DWD", "6 张", ["订单判定中间表", "明细 + 隔离区", "用户 / 商品 / 评论维表"], TEAL),
    ("DWS", "7 张", ["活跃、日活、复购", "商品、RFM", "情感、渠道"], PURPLE),
    ("ADS", "5 张", ["核心 KPI", "TOP20 / RFM 结构", "活跃分布 / 品类绩效"], GOLD),
    ("META", "2 张", ["18 条质量规则", "22 张核心表行数", "门禁输入"], CORAL),
]
card_footers = ["382,287 / 98,673 / 20,000", "324,526 + 57,761", "90,038 RFM 用户", "TOP20 / 8 类客群", "1 WARN · 22/22 PASS"]
for i, (name, cnt, items, color) in enumerate(layers):
    x = 0.62 + i * 2.47
    add_rect(s, x, 1.55, 2.28, 3.65, fill="0C1E33", line="1F3A55", radius=0.05)
    add_rect(s, x + 0.18, 1.75, 1.92, 0.06, fill=color, line=None, radius=0.0)
    add_text(s, x + 0.18, 1.95, 1.0, 0.32, name, size=14, color=color, bold=True, latin=NUM)
    add_text(s, x + 1.22, 1.93, 0.85, 0.35, cnt, size=18, color="F0F9FF", bold=True, latin=NUM)
    yy = 2.52
    for item in items:
        add_bullets(s, x + 0.14, yy, 2.0, 0.5, [item], size=10.2, color=MUTED, bullet_color=color, line_spacing=1.1, space_after=0, marker="·")
        yy += 0.55
    add_text(s, x + 0.18, 4.36, 1.95, 0.3, card_footers[i], size=8.5, color=FAINT)
    if i < 4:
        add_text(s, x + 2.31, 2.95, 0.18, 0.2, "›", size=18, color=FAINT, align=PP_ALIGN.CENTER)
# 底部守恒
add_rect(s, 0.62, 5.55, 12.1, 0.7, fill="0B2234", line="1B4963", radius=0.06)
add_text(s, 0.92, 5.68, 11.5, 0.3, "守恒：324,526 条有效明细  +  57,761 条隔离  =  382,287 条源订单     |     22 张核心表行数核对：22 / 22 PASS", size=12.5, color="CDEBFB")
add_text(s, 0.64, 6.42, 12.0, 0.25, "ODS 类型规范化表按 dt=2025-01-05 分区；其余层整表 INSERT OVERWRITE，dt 作为批次列保留。", size=10, color=FAINT)

# =====================================================================
# 6 隔离原因与守恒
# =====================================================================
s = new_slide("DWD 的隔离不是删数据。8 类原因码按优先级取第一条：主键空、重复、时间空、状态非法、取消、待支付、早于上架、金额异常。本批实际触发的是取消、待支付、早于上架三类，共 57,761 条；隔离区保留完整字段和原因详情，源数据修正后可以重跑。")
add_header(s, "05 / 数据治理", "8 类隔离原因，明细与隔离守恒", "隔离区保留完整记录与原因详情，不物理删除")
reasons = [
    ("Q01", "主键空", "0", False), ("Q02", "重复", "0", False),
    ("Q03", "时间空", "0", False), ("Q04", "状态非法", "0", False),
    ("Q05", "取消", "19,265", True), ("Q06", "待支付", "19,222", True),
    ("Q07", "早于上架", "19,274", True), ("Q08", "金额异常", "0", False),
]
for i, (code, name, cnt, active) in enumerate(reasons):
    row, col = divmod(i, 2)
    x = 0.62 + col * 3.02
    y = 1.58 + row * 0.82
    add_rect(s, x, y, 2.84, 0.67, fill="0C2136" if active else "0A1A2C",
             line="2D5875" if active else "1B3248", radius=0.06)
    add_text(s, x + 0.14, y + 0.11, 0.55, 0.25, code, size=10, color=GOLD if active else FAINT, bold=True, latin=NUM)
    add_text(s, x + 0.75, y + 0.1, 1.05, 0.28, name, size=11.5, color="DFF2FF" if active else MUTED)
    add_text(s, x + 1.75, y + 0.07, 0.95, 0.32, cnt, size=14, color=WHITE if active else FAINT, bold=True, align=PP_ALIGN.RIGHT, latin=NUM)
# 守恒卡片
add_rect(s, 6.92, 1.58, 5.78, 2.22, fill="0B1D31", line="2B506C", radius=0.05)
add_text(s, 7.2, 1.75, 4.8, 0.3, "守恒关系", size=13, color=TEAL, bold=True)
add_text(s, 7.2, 2.18, 1.55, 0.35, "324,526", size=21, color=CYAN, bold=True, latin=NUM, align=PP_ALIGN.RIGHT)
add_text(s, 8.86, 2.22, 0.35, 0.28, "+", size=18, color=WHITE, bold=True, align=PP_ALIGN.CENTER)
add_text(s, 9.16, 2.18, 1.15, 0.35, "57,761", size=21, color=GOLD, bold=True, latin=NUM, align=PP_ALIGN.RIGHT)
add_text(s, 10.36, 2.22, 0.3, 0.28, "=", size=18, color=WHITE, bold=True, align=PP_ALIGN.CENTER)
add_text(s, 10.68, 2.18, 1.7, 0.35, "382,287", size=21, color=TEAL, bold=True, latin=NUM, align=PP_ALIGN.RIGHT)
add_text(s, 7.2, 2.72, 5.2, 0.25, "有效明细  +  隔离区  =  源订单（ODS order）", size=11, color=MUTED)
add_text(s, 7.2, 3.18, 5.2, 0.3, "DQ06 守恒规则通过 · 批次 dt=2025-01-05", size=10.5, color=FAINT)
# 右下说明
add_rect(s, 6.92, 4.0, 5.78, 2.33, fill="0C1E33", line="1F3A55", radius=0.05)
add_text(s, 7.2, 4.16, 5.1, 0.3, "规则怎么落地", size=13, color=CYAN, bold=True)
add_bullets(s, 7.2, 4.56, 5.15, 1.55, [
    "优先级：主键空 > 重复 > 时间空 > 状态非法 > 取消 > 待支付 > 早于上架 > 金额异常",
    "隔离区保留源字段、原因码、原因名、时间 / 金额差异上下文",
    "Q01-Q04、Q08 本批为 0，但 SQL 与规则常态保留",
], size=10.5, color=MUTED, bullet_color=CYAN, line_spacing=1.12, space_after=5, marker="·")
add_text(s, 0.64, 5.25, 5.8, 0.5, "8 类原因码全部落地；本批触发 Q05 / Q06 / Q07。\n源数据修正后，隔离记录可回查、可重跑。", size=10.5, color=FAINT)
add_text(s, 0.64, 6.02, 5.8, 0.45, "本批隔离率：57,761 / 382,287 = 15.11%", size=18, color=GOLD, bold=True)

# =====================================================================
# 7 质量规则
# =====================================================================
s = new_slide("质量层有 18 条规则，覆盖完整性、唯一性、有效性、一致性、业务时序、枚举、守恒和下游校验。本批 17 条 PASS、1 条 WARN、0 条 FAIL。WARN 是 DQ16，用户源统计不一致，已经在 DWD 重算并打标；如果阻断规则失败，质量门禁会中止 ADS。")
add_header(s, "06 / 质量治理", "18 条规则：17 PASS · 1 WARN · 0 FAIL", "阻断级规则失败即中止 ADS；非阻断规则记为 WARN 并继续")
# 18 个小块
start_x, start_y = 0.64, 1.6
bw, bh = 0.88, 0.44
for i in range(18):
    row, col = divmod(i, 6)
    x = start_x + col * (bw + 0.08)
    y = start_y + row * (bh + 0.1)
    is_warn = (i == 15)
    pass_color = GOLD if is_warn else TEAL
    fill = "3B2F17" if is_warn else "0C2730"
    line = "6D5621" if is_warn else "1A4D47"
    shape = add_rect(s, x, y, bw, bh, fill=fill, line=line, radius=0.12)
    tf = shape.text_frame
    tf.margin_left = tf.margin_right = Inches(0.0)
    tf.margin_top = tf.margin_bottom = Inches(0.0)
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    run = p.add_run()
    run.text = f"DQ{i+1:02d}"
    set_run_font(run, 9.5, True, pass_color, latin=NUM)
# 图例
add_text(s, 0.66, 3.28, 5.5, 0.25, "规则覆盖：完整性 5 · 唯一性 1 · 守恒 1 · 下游 2 · 枚举 2 · 有效性 3 · 时序 2 · 一致性 2", size=9.5, color=MUTED)
add_text(s, 0.64, 3.72, 5.4, 0.55, "94.44%", size=41, color=WHITE, bold=True, latin=NUM)
add_text(s, 3.25, 3.77, 2.8, 0.5, "严格通过率\n17 / 18", size=11, color=MUTED)
add_text(s, 0.66, 4.55, 1.2, 0.32, "100%", size=27, color=TEAL, bold=True, latin=NUM)
add_text(s, 2.12, 4.6, 3.5, 0.5, "接受率（PASS + WARN）\n无阻断级 FAIL", size=10.5, color=MUTED)
# 右侧三张卡
cards = [
    ("DQ16 · 唯一 WARN", "用户源统计与明细不一致：98,673 / 98,673 用户\n保持源列，按明细重算并打标 stat_mismatch_flag='Y'", GOLD),
    ("DQ15 · 金额口径", "直接按 amount ≠ price×quantity 会误报 115,025 条\n按促销折扣校验后金额异常 0，未误隔离促销订单", CYAN),
    ("质量门禁", "blocking FAIL → 中止 ADS 与导出\n22 张核心表行数核对 22 / 22 PASS", TEAL),
]
for i, (head, body, color) in enumerate(cards):
    y = 1.58 + i * 1.48
    add_rect(s, 6.45, y, 6.25, 1.28, fill="0C1E33", line="1F3A55", radius=0.05)
    add_rect(s, 6.45, y + 0.13, 0.05, 1.0, fill=color, line=None, radius=0.0)
    add_text(s, 6.72, y + 0.13, 5.65, 0.3, head, size=13, color=color, bold=True)
    add_text(s, 6.72, y + 0.5, 5.65, 0.68, body, size=10.5, color=MUTED, line_spacing=1.18)
add_text(s, 6.47, 6.1, 6.1, 0.25, "全部规则的违规数、通过率、状态与备注可在 meta_dq_rule_result 中回查。", size=9.5, color=FAINT)

# =====================================================================
# 8 看板总览
# =====================================================================
s = new_slide("这是经营看板的首页。左边是 8 个核心 KPI；右边是 GMV 与有效订单的日趋势，可以在近 30 天、近 90 天和全年之间切换。看板是离线页面，前端读取的是从 MySQL 导出的 dashboard_data.js，不直连 Hive。")
add_header(s, "07 / 经营看板", "26 张表，收敛成一块经营看板")
# 左侧 KPI 2x2
kpis = [
    ("GMV", "5.66", "亿元", "565,810,300.39 元", CYAN),
    ("有效订单", "32.45", "万笔", "隔离 57,761 · 15.11%", BLUE),
    ("购买用户", "9.00", "万人", "复购用户 74,488 人", TEAL),
    ("复购用户占比", "82.73", "%", "整批、用户级口径", GOLD),
]
for i, (label, val, unit, sub, color) in enumerate(kpis):
    row, col = divmod(i, 2)
    x = 0.62 + col * 2.35
    y = 1.55 + row * 1.56
    add_rect(s, x, y, 2.18, 1.36, fill="0C1E33", line="1F3A55", radius=0.06)
    add_text(s, x + 0.16, y + 0.12, 1.85, 0.25, label, size=10, color=MUTED)
    add_text(s, x + 0.16, y + 0.4, 1.85, 0.4, val, size=23, color=color, bold=True, latin=NUM)
    add_text(s, x + 1.15, y + 0.49, 0.7, 0.25, unit, size=10, color=MUTED)
    add_text(s, x + 0.16, y + 0.96, 1.9, 0.25, sub, size=8.5, color=FAINT)
# 小标签
add_text(s, 0.64, 4.78, 4.6, 0.3, "批次 dt=2025-01-05 · 10 类 CSV 已装载 MySQL", size=10.5, color=FAINT)
add_bullets(s, 0.64, 5.2, 4.35, 1.3, [
    "7 个区块 · 14 张图表",
    "ECharts 本地化，离线双击打开",
    "日趋势与商品排行支持切换",
], size=11, color=MUTED, bullet_color=CYAN, line_spacing=1.2, space_after=4, marker="·")
# 右侧截图
shot = LOCAL / "ppt_dashboard_top.png"
img_w = 7.45
img_h = img_w / 1600 * 1080
add_image_panel(s, shot, 5.45, 1.5, img_w, img_h, "看板首页：KPI 卡片 + GMV / 有效订单日趋势", pad=0.08)

# =====================================================================
# 9 活跃与复购
# =====================================================================
s = new_slide("用户部分有两个容易混淆的口径。第一，整体复购率 82.73% 是整批数据、按用户维度看的；月度复购率是当月内是否再买，2025-01 只有 1 到 2 日数据，趋势图剔除。第二，活跃层级是购买活跃，不是登录活跃；中活跃用户占比和 GMV 贡献最高，沉睡用户人数不少但贡献很低。")
add_header(s, "08 / 主题分析：用户", "活跃与复购：先对齐口径，再下结论")
shot = FIG / "dashboard_growth.png"
img_w = 7.35
img_h = img_w / 1392 * 642
add_image_panel(s, shot, 0.62, 1.55, img_w, img_h, "日活趋势与月度复购", pad=0.08)
# 右侧要点
add_rect(s, 8.3, 1.55, 4.4, 4.72, fill="0B1D31", line="234866", radius=0.05)
add_text(s, 8.56, 1.75, 3.8, 0.3, "本批结论", size=13, color=CYAN, bold=True)
add_text(s, 8.56, 2.16, 1.8, 0.55, "57.77", size=26, color=GOLD, bold=True, latin=NUM)
add_text(s, 10.02, 2.23, 2.4, 0.4, "2024-12 月度复购率\n（1 月为 9.26%）", size=10, color=MUTED)
add_text(s, 8.56, 2.92, 1.8, 0.55, "82.73", size=26, color=TEAL, bold=True, latin=NUM)
add_text(s, 10.02, 2.99, 2.4, 0.4, "整批用户级复购占比\n（74,488 / 90,038）", size=10, color=MUTED)
add_text(s, 8.56, 3.68, 3.85, 0.6, "中活跃用户 40.81% → GMV 48.11%\n沉睡用户 15.44% → GMV 3.61%", size=11, color="D7E8F8", line_spacing=1.35)
add_text(s, 8.56, 4.55, 3.85, 0.95, "活跃层级按距基线的最近有效购买天数划分：<=30 / 31~90 / 91~180 / >180 或未购买。2025-01 仅 1~2 日数据，月度趋势剔除。", size=9.5, color=FAINT, line_spacing=1.2)
add_text(s, 8.56, 5.62, 3.85, 0.45, "高活跃 22,232 人（22.53%）贡献 30.14% GMV", size=10.5, color=CYAN)
add_text(s, 0.64, 5.1, 7.0, 0.3, "说明：日活 = 当日有有效订单的去重用户数；点线为 7 日均线。", size=9.5, color=FAINT)
add_text(s, 0.64, 5.48, 7.3, 0.7, "2024-12 日均有效购买用户 1,891 人，约为 2024-01 的 46.5 倍；单日峰值 2,077 人（2024-12-02）。", size=10.5, color="C8DCEE")

# =====================================================================
# 10 商品与品类
# =====================================================================
s = new_slide("商品和品类高度集中。GMV 第 1 名是小米 Xiaomi Book Air，GMV 7,578,120.03 元，占全站 1.34%；TOP20 合计 21.48%，全部是 3C 电子。3C 电子品类以 87.39% 的 GMV 份额占据绝对主导，食品生鲜只有 1.60%。这意味着平台 GMV 对高客单价品类高度依赖。")
add_header(s, "09 / 主题分析：商品", "3C 电子贡献 87.39% 的 GMV")
shot = FIG / "dashboard_products.png"
img_w = 7.35
img_h = img_w / 1392 * 667
add_image_panel(s, shot, 0.62, 1.55, img_w, img_h, "商品 TOP20 与品类 GMV 结构", pad=0.08)
add_rect(s, 8.3, 1.55, 4.4, 4.72, fill="0B1D31", line="234866", radius=0.05)
add_text(s, 8.56, 1.75, 3.8, 0.3, "关键数字", size=13, color=CYAN, bold=True)
add_text(s, 8.56, 2.16, 1.9, 0.55, "87.39", size=27, color=GOLD, bold=True, latin=NUM)
add_text(s, 10.0, 2.24, 2.4, 0.4, "% 3C 电子 GMV 份额", size=10, color=MUTED)
add_text(s, 8.56, 2.92, 1.9, 0.55, "21.48", size=27, color=TEAL, bold=True, latin=NUM)
add_text(s, 10.0, 3.0, 2.4, 0.4, "% TOP20 合计 GMV 份额", size=10, color=MUTED)
add_text(s, 8.56, 3.7, 3.85, 0.55, "第 1 名：小米 Xiaomi Book Air\nGMV 7,578,120.03 元 · 占 1.34%", size=10.5, color="D7E8F8", line_spacing=1.25)
add_text(s, 8.56, 4.42, 3.85, 1.0, "品类份额：3C 电子 87.39% / 服装鞋帽 5.28% / 美妆护肤 3.70% / 家居日用 2.03% / 食品生鲜 1.60%", size=10, color=MUTED, line_spacing=1.25)
add_text(s, 8.56, 5.62, 3.85, 0.5, "TOP20 全部为 3C 电子；GMV 结构与品类客单价高度相关。", size=9.5, color=FAINT, line_spacing=1.2)
add_rect(s, 0.62, 5.56, 7.35, 0.78, fill="0B2234", line="1B4963", radius=0.06)
add_text(s, 0.86, 5.68, 6.95, 0.55, "经营含义：3C 电子是 GMV 发动机；食品生鲜订单量不低于 3C，但 GMV 份额只有 1.60%，适合做高频复购与交叉销售。", size=10.5, color="CDEBFB", line_spacing=1.25)

# =====================================================================
# 11 RFM
# =====================================================================
s = new_slide("RFM 把有效购买用户分成八类。重要价值客户只占 14.51% 的用户，却贡献 35.01% 的 GMV；重要保持 11.76% 的用户贡献 27.01%；重要挽留 9.38% 贡献 16.35%。一般挽留客户人数最多，但 GMV 只占 5.05%。所以运营优先级应该是先保高价值存量，再低成本召回一般挽留。")
add_header(s, "10 / 主题分析：RFM", "14.51% 的重要价值客户，贡献 35.01% 的 GMV")
shot = FIG / "dashboard_rfm.png"
img_w = 7.35
img_h = img_w / 1392 * 642
add_image_panel(s, shot, 0.62, 1.55, img_w, img_h, "RFM 客群结构与 GMV 贡献", pad=0.08)
add_rect(s, 8.3, 1.55, 4.4, 4.72, fill="0B1D31", line="234866", radius=0.05)
add_text(s, 8.56, 1.75, 3.8, 0.3, "八类客群", size=13, color=CYAN, bold=True)
segments = [
    ("重要价值", "13,063 人 / 14.51%", "GMV 35.01%", GOLD),
    ("重要保持", "10,587 人 / 11.76%", "GMV 27.01%", TEAL),
    ("重要挽留", "8,443 人 / 9.38%", "GMV 16.35%", PURPLE),
    ("一般挽留", "26,694 人 / 29.65%", "GMV 5.05%", "8EA9C9"),
]
for i, (name, users, gmv, color) in enumerate(segments):
    yy = 2.2 + i * 0.82
    add_rect(s, 8.56, yy + 0.06, 0.06, 0.5, fill=color, line=None, radius=0.0)
    add_text(s, 8.72, yy, 1.35, 0.3, name, size=11.5, color="EAF6FF", bold=True)
    add_text(s, 10.0, yy, 2.4, 0.26, users, size=9.5, color=MUTED)
    add_text(s, 10.0, yy + 0.26, 2.4, 0.26, gmv, size=10.5, color=color, bold=True)
add_text(s, 8.56, 5.7, 3.85, 0.45, "先保重要保持 / 挽留的存量高价值用户，再对一般挽留做低成本召回。", size=9.5, color=FAINT, line_spacing=1.2)
add_rect(s, 0.62, 5.56, 7.35, 0.78, fill="0B2234", line="1B4963", radius=0.06)
add_text(s, 0.86, 5.68, 6.95, 0.55, "经营含义：14.51% 的重要价值客户贡献 35.01% GMV；一般挽留客户占 29.65% 用户却只贡献 5.05%，是低成本召回池。", size=10.5, color="CDEBFB", line_spacing=1.25)

# =====================================================================
# 12 口碑与渠道
# =====================================================================
s = new_slide("口碑基本稳定：五个品类的正面评价占比在 79.42% 到 80.27% 之间，平均评分 4.18 到 4.22 分。渠道方面，购买率和复购率差异都很小，差异主要体现在规模和 GMV 贡献；Android Market 与 App Store 合计贡献约 60% 的 GMV，ARPU 最高的是 WeChat。")
add_header(s, "11 / 主题分析：口碑与渠道", "口碑稳定，渠道差异在规模不在效率")
sent = FIG / "dashboard_sentiment.png"
chan = FIG / "dashboard_channel.png"
img_w = 5.9
add_image_panel(s, sent, 0.62, 1.58, img_w, img_w / 1392 * 622, "品类情感结构", pad=0.06)
add_image_panel(s, chan, 6.72, 1.58, img_w, img_w / 1392 * 664, "渠道转化与 GMV 份额", pad=0.06)
add_rect(s, 0.62, 4.94, 12.1, 1.35, fill="0B1D31", line="234866", radius=0.05)
add_text(s, 0.9, 5.08, 11.5, 0.95,
         "**口碑：** 食品生鲜好评率最高 80.27%，家居日用最低 79.42%；最高与最低仅相差 0.85 个百分点。\n"
         "**渠道：** Android Market 30.01% + App Store 29.85% ≈ 60% GMV；购买率 90.70%~91.39%，复购率 82.62%~83.29%；WeChat ARPU 最高（5,799.84 元）。",
         size=11.2, color="CFE3F5", line_spacing=1.35)

# =====================================================================
# 12 本批运行结果
# =====================================================================
s = new_slide("这一页是运行结果汇总。源订单 382,287 条，324,526 条有效加 57,761 条隔离正好守恒；质量规则 18 条，17 PASS、1 WARN、0 FAIL；22 张核心表行数核对 22/22 通过；核心指标 GMV 5.66 亿元、复购率 82.73%、好评率 79.84%。这些数字与 output 下的 CSV 和 validation_report.md 一致。")
add_header(s, "12 / 本批运行结果", "本批结果：四类校验全部一致", "dt=2025-01-05 · 源订单守恒 / 质量门禁 / 行数核对 / 核心指标")
# 左侧执行入口
add_rect(s, 0.62, 1.55, 5.55, 4.75, fill="0B1C30", line="234866", radius=0.05)
add_text(s, 0.88, 1.74, 4.9, 0.3, "执行入口", size=13.5, color=CYAN, bold=True)
entry_steps = [
    ("01", "prepare_data.sh", "三份 CSV 去 BOM / CRLF，上传 HDFS"),
    ("02", "run_all.sh", "00→11 SQL + 质量门禁 + 导出"),
    ("03", "output/", "10 类 CSV + validation_report.md"),
]
for i, (no, cmd, desc) in enumerate(entry_steps):
    yy = 2.25 + i * 1.02
    add_text(s, 0.9, yy, 0.55, 0.3, no, size=12, color=GOLD, bold=True, latin=NUM)
    add_text(s, 1.46, yy - 0.02, 4.15, 0.3, cmd, size=12, color="E8F5FF", bold=True, latin=NUM)
    add_text(s, 1.46, yy + 0.3, 4.3, 0.28, desc, size=9.8, color=MUTED)
add_rect(s, 0.88, 5.35, 5.0, 0.48, fill="071726", line="1B3A58", radius=0.05)
add_text(s, 1.06, 5.45, 4.65, 0.28, "DT=2025-01-05 bash scripts/run_all.sh", size=10.2, color="BFE7FF", latin=NUM)
add_text(s, 0.9, 5.93, 4.95, 0.24, "质量门禁在 ADS 之前运行；阻断级 FAIL 会中止后续步骤。", size=9.2, color=FAINT)
# 右侧结果卡
add_rect(s, 6.42, 1.55, 6.3, 1.04, fill="0C2136", line="2D5875", radius=0.05)
add_text(s, 6.66, 1.66, 5.8, 0.24, "源订单守恒", size=10.5, color=CYAN, bold=True)
add_text(s, 6.66, 1.89, 2.6, 0.45, "382,287", size=24, color=WHITE, bold=True, latin=NUM)
add_text(s, 9.24, 1.98, 3.25, 0.3, "= 324,526 有效 + 57,761 隔离", size=10.8, color="CDEBFB")
add_text(s, 6.66, 2.32, 5.8, 0.2, "明细 + 隔离 = 源订单，订单判定中间表取第一条原因。", size=8.5, color=FAINT)
add_rect(s, 6.42, 2.72, 6.3, 1.04, fill="0C2136", line="2D5875", radius=0.05)
add_text(s, 6.66, 2.83, 5.8, 0.24, "质量门禁", size=10.5, color=GOLD, bold=True)
add_text(s, 6.66, 3.06, 5.6, 0.4, "17 PASS / 1 WARN / 0 FAIL", size=20, color=WHITE, bold=True, latin=NUM)
add_text(s, 6.66, 3.48, 5.8, 0.2, "18 条规则；唯一 WARN 是 DQ16 用户源统计不一致，已在 DWD 重算并打标。", size=8.5, color=FAINT)
add_rect(s, 6.42, 3.89, 6.3, 1.04, fill="0C2136", line="2D5875", radius=0.05)
add_text(s, 6.66, 4.0, 5.8, 0.24, "核心表行数核对", size=10.5, color=TEAL, bold=True)
add_text(s, 6.66, 4.23, 4.0, 0.42, "22 / 22 PASS", size=22, color=WHITE, bold=True, latin=NUM)
add_text(s, 6.66, 4.65, 5.8, 0.2, "覆盖 ODS / DWD / DWS / ADS / META 核心表；10 类结果装载 MySQL 后行数一致。", size=8.5, color=FAINT)
add_rect(s, 6.42, 5.06, 6.3, 1.04, fill="0C2136", line="2D5875", radius=0.05)
add_text(s, 6.66, 5.17, 5.8, 0.24, "核心指标", size=10.5, color=PURPLE, bold=True)
add_text(s, 6.66, 5.39, 3.2, 0.42, "5.66 亿元", size=23, color=GOLD, bold=True, latin=NUM)
add_text(s, 9.16, 5.48, 3.3, 0.28, "GMV 565,810,300.39 元", size=10.3, color="CDEBFB")
add_text(s, 6.66, 5.82, 5.8, 0.2, "324,526 有效订单 / 90,038 购买用户 / 复购率 82.73% / 好评率 79.84%", size=8.5, color=FAINT)
add_text(s, 0.64, 6.47, 12.0, 0.24, "结果文件：output/ 下 10 类 CSV 与 validation_report.md；口径与质量说明见 docs/03_指标口径、docs/05_质量规则。", size=9.5, color=MUTED)

# =====================================================================
# 13 工程交付
# =====================================================================
s = new_slide("最后看工程交付。不是只有 SQL 和截图：数据库脚本、导出、MySQL 装载、看板数据生成和文档都在项目里。Hive 目标环境按 run_all.sh 一键执行；本机没有 Hive，所以同步提供 DuckDB 本地验证流水线，规则、表名、字段与 Hive 侧对齐。本地流水线连续运行两次，10 个 CSV 的 SHA-256 一致。")
add_header(s, "13 / 工程与交付", "可复现，才叫交付", "Hive SQL、MySQL 脚本、离线看板、文档与一键流水线")
# 左侧流程
add_rect(s, 0.62, 1.55, 6.05, 4.75, fill="0B1C30", line="234866", radius=0.05)
add_text(s, 0.88, 1.75, 5.4, 0.3, "运行链路", size=13, color=CYAN, bold=True)
steps = [
    ("01", "prepare_data.sh", "去 BOM / CRLF，上传 HDFS"),
    ("02", "run_all.sh", "00–11 SQL + 质量门禁 + 导出"),
    ("03", "load_results.py", "建表 / 清空 / 装载 MySQL"),
    ("04", "export_dashboard_data.py", "MySQL 10 表 → dashboard_data.js"),
    ("05", "viz_mysql/web/index.html", "离线双击打开"),
]
for i, (no, cmd, desc) in enumerate(steps):
    yy = 2.22 + i * 0.78
    add_text(s, 0.9, yy, 0.5, 0.3, no, size=12, color=GOLD, bold=True, latin=NUM)
    add_text(s, 1.4, yy - 0.02, 3.25, 0.3, cmd, size=11, color="E4F3FF", bold=True, latin=NUM)
    add_text(s, 1.4, yy + 0.27, 4.8, 0.26, desc, size=9.5, color=MUTED)
# 右侧交付
add_rect(s, 6.9, 1.55, 5.82, 4.75, fill="0B1C30", line="234866", radius=0.05)
add_text(s, 7.16, 1.75, 5.2, 0.3, "验证与交付", size=13, color=TEAL, bold=True)
checks = [
    ("26 张表", "ODS 6 / DWD 6 / DWS 7 / ADS 5 / META 2"),
    ("18 条规则", "17 PASS / 1 WARN / 0 FAIL"),
    ("22 张核对", "22 / 22 PASS；明细 + 隔离 = 382,287"),
    ("10 类 CSV", "装载 MySQL 后 10 张结果表行数一致"),
    ("14 张图", "无 console error；图表可交互"),
    ("两次运行", "10 个 CSV 的 SHA-256 一致"),
]
for i, (head, body) in enumerate(checks):
    yy = 2.2 + i * 0.6
    add_text(s, 7.18, yy, 1.2, 0.28, head, size=11, color=GOLD if i in (1, 5) else CYAN, bold=True)
    add_text(s, 8.38, yy, 4.1, 0.28, body, size=10.2, color=MUTED)
add_text(s, 0.64, 6.46, 12.0, 0.25, "目标环境：CentOS + Hadoop 3.4.1 + Hive 3.1.3 + MySQL 8.0；结果文件与校验报告见 output/。", size=9.5, color=FAINT)

# =====================================================================
# 14 分工与总结
# =====================================================================
s = new_slide("分工上，我承担约 90% 的核心工作，包括方案、分层建模与 SQL、质量治理、MySQL 与看板，以及文档统稿；其他五位同学合计 10%，分别负责数据核对、看板走查、PPT 美化、日志整理和报告校对。经验上，最大的体会是：数据治理要先理解业务，金额差异不一定是异常；源统计失真就按明细重算并打标；口径必须唯一；可追溯和可复现比多做一张图更重要。")
add_header(s, "14 / 分工与总结", "分工、经验与下一步", "核心链路集中，辅助工作可替换；先做可信，再做漂亮")
# 左分工
add_rect(s, 0.62, 1.55, 5.65, 4.85, fill="0B1C30", line="234866", radius=0.05)
add_text(s, 0.88, 1.73, 4.9, 0.3, "小组分工", size=13, color=CYAN, bold=True)
add_text(s, 0.88, 2.15, 4.9, 0.35, "管铭佳（组长） · 约 90%", size=13, color=GOLD, bold=True)
add_text(s, 0.88, 2.5, 4.9, 0.55, "总体方案 / 分层建模与 SQL / 质量治理 / MySQL 与看板 / 文档统稿", size=10, color=MUTED, line_spacing=1.2)
members = [
    ("组员 A", "原始数据核对、环境连通与运行记录"),
    ("组员 B", "看板样式走查、截图与移动端适配"),
    ("组员 C", "答辩 PPT 排版与图表美化"),
    ("组员 D", "实践日志、提交物命名检查"),
    ("组员 E", "报告格式、目录与参考文献核对"),
]
for i, (who, what) in enumerate(members):
    yy = 3.15 + i * 0.56
    add_text(s, 0.88, yy, 0.75, 0.28, who, size=10, color=FAINT, latin=CN)
    add_text(s, 1.65, yy, 4.3, 0.28, what, size=10, color=MUTED)
add_text(s, 0.88, 5.98, 4.9, 0.25, "其他 5 名成员合计 10%；姓名、学号、组号以实际分组表为准，待填。", size=8.5, color=FAINT)
# 右经验
add_rect(s, 6.52, 1.55, 6.2, 4.85, fill="0B1C30", line="234866", radius=0.05)
add_text(s, 6.78, 1.73, 5.2, 0.3, "三点经验", size=13, color=TEAL, bold=True)
add_bullets(s, 6.78, 2.2, 5.6, 2.8, [
    "**治理先理解业务**：促销折扣不是金额异常；直接比对会误报 115,025 条。",
    "**源表失真按明细重算并打标**：不丢源信息，但下游只用重算列。",
    "**口径必须唯一**：整批复购 vs 当月复购、用户级 vs 事件级，都要在文档和看板说清楚。",
    "**守恒 + 门禁 + 可复现**：让结果可被复核，而不是只展示结果。",
], size=11, color="D5E7F8", bullet_color=CYAN, line_spacing=1.3, space_after=8)
add_text(s, 6.8, 5.48, 5.45, 0.65, "下一步：规则配置化 / 跨批次对账 / 看板维度联动；\n补充更多批次的运行记录。", size=9.5, color=FAINT, line_spacing=1.25)

# =====================================================================
# 16 结束页
# =====================================================================
s = new_slide("我的汇报就到这里，谢谢各位老师。数据是课程提供的仿真数据，结论只在dt=2025-01-05 这一批范围内成立；完整 SQL、MySQL 与看板在项目目录中，欢迎老师现场提问。")
add_text(s, 0.8, 1.25, 11.8, 0.4, "电商数据分析综合实践 · 课程设计", size=13, color=CYAN, bold=True)
add_text(s, 0.75, 1.95, 11.8, 1.25, "谢谢各位老师", size=52, color=WHITE, bold=True, line_spacing=1.0)
add_text(s, 0.8, 3.35, 11.8, 0.6, "电商订单与用户行为离线数仓及经营看板", size=21, color="C9DFF3")
add_text(s, 0.8, 4.15, 8.7, 0.4, "管铭佳  ·  202410917438  ·  数据科学与大数据技术 2444", size=13.5, color=MUTED)
add_text(s, 0.8, 4.7, 8.7, 0.4, "河南工程学院 · 软件学院 · 指导教师：武泽", size=11.5, color=FAINT)
add_rect(s, 9.0, 3.4, 3.55, 1.75, fill="0B1C30", line="234866", radius=0.08)
add_text(s, 9.25, 3.58, 3.1, 0.28, "请批评指正", size=10, color=CYAN, bold=True)
add_text(s, 9.25, 3.95, 3.1, 0.75, "Q & A", size=34, color=GOLD, bold=True, latin=NUM)
add_text(s, 0.8, 6.3, 11.8, 0.3, "数据为课程仿真数据；结论仅适用于 dt=2025-01-05 批次与本文口径。", size=9.5, color=FAINT)

# 设置每页 notes 和页码 footer（封面/结束页除外）
for idx, (slide, notes) in enumerate(SLIDES, start=1):
    if notes:
        slide.notes_slide.notes_text_frame.text = notes
    if 1 < idx < len(SLIDES):
        add_footer(slide, idx)

# 核心属性
prs.core_properties.title = "电商订单与用户行为离线数仓及经营看板"
prs.core_properties.author = "管铭佳 202410917438"
prs.core_properties.subject = "《电商数据分析综合实践》课程设计答辩"
prs.core_properties.keywords = "Hive, 数据仓库, RFM, ECharts, 电商数据分析"

prs.save(OUT)
print("saved", OUT, "slides", len(prs.slides))
