# -*- coding: utf-8 -*-
"""生成《X 编程语言 · 原始标准库与原始函数定义》v0.1 Word 草案。

这是文档生成器，不是 X 标准库实现。依赖 Office 技能的 bundled python-docx。
"""
from __future__ import annotations

import sys
from pathlib import Path

from docx import Document
from docx.enum.section import WD_ORIENT
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.table import WD_ALIGN_VERTICAL, WD_ROW_HEIGHT_RULE, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

sys.path.insert(0, str(Path(__file__).resolve().parent))
from x1_spec_content import (  # noqa: E402
    B_VERSION,
    DOC_DATE,
    DOC_ID,
    ERROR_TYPES,
    MODULES,
)
from x1_docx_guard import has_aster_addendum  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "specs" / "X1-原始标准库与原始函数定义-v0.1.docx"

# 色彩：深海蓝为主，青绿为辅，暖金只做档位与强调
NAVY = "12324A"
NAVY_DARK = "0C2639"
ACCENT = "0F766E"
ACCENT_LIGHT = "E4F4F0"
GOLD = "9A6A1B"
GOLD_LIGHT = "FCF1DC"
TEXT = "1F2937"
MUTED = "64748B"
BORDER = "D7E0E7"
PALE = "F4F7F9"
PALE_BLUE = "EDF5FA"
WHITE = "FFFFFF"
RED_SOFT = "FEF2F2"

LATIN = "Calibri"
EAST = "Microsoft YaHei"
CODE = "Consolas"

CONTENT_CM = 17.0
TABLE_COUNTER = 0

MODULE_SHORT = {
    "mem": "内存基础",
    "num": "整数与浮点边界",
    "text": "UTF-8 文本",
    "vec": "动态数组 Vec<T>",
    "map": "键值映射 Map<K,V>",
    "fmt": "整数格式",
    "io": "标准输入输出",
    "env": "用户参数与进程退出",
    "fs": "整文件读写",
}


def rgb(hex_color: str) -> RGBColor:
    return RGBColor.from_string(hex_color)


def _set_rfonts(rpr, latin: str, east: str) -> None:
    rf = rpr.rFonts
    if rf is None:
        rf = OxmlElement("w:rFonts")
        rpr.insert(0, rf)
    for attr in ("asciiTheme", "hAnsiTheme", "eastAsiaTheme", "cstheme"):
        if qn(f"w:{attr}") in rf.attrib:
            del rf.attrib[qn(f"w:{attr}")]
    rf.set(qn("w:ascii"), latin)
    rf.set(qn("w:hAnsi"), latin)
    rf.set(qn("w:eastAsia"), east)
    rf.set(qn("w:cs"), latin)


def style_font(style, size: float, color: str = TEXT, bold: bool | None = None,
               italic: bool | None = None, latin: str = LATIN, east: str = EAST) -> None:
    style.font.name = latin
    style.font.size = Pt(size)
    style.font.color.rgb = rgb(color)
    if bold is not None:
        style.font.bold = bold
    if italic is not None:
        style.font.italic = italic
    rpr = style.element.get_or_add_rPr()
    _set_rfonts(rpr, latin, east)
    color_el = rpr.find(qn("w:color"))
    if color_el is not None:
        for attr in ("themeColor", "themeShade", "themeTint"):
            color_el.attrib.pop(qn(f"w:{attr}"), None)


def run_font(run, size: float, color: str = TEXT, bold: bool | None = None,
             italic: bool | None = None, latin: str = LATIN, east: str = EAST) -> None:
    run.font.name = latin
    run.font.size = Pt(size)
    run.font.color.rgb = rgb(color)
    if bold is not None:
        run.font.bold = bold
    if italic is not None:
        run.font.italic = italic
    rpr = run._element.get_or_add_rPr()
    _set_rfonts(rpr, latin, east)


def add_para(doc, text: str = "", *, size: float | None = None, color: str | None = None,
             bold: bool | None = None, italic: bool | None = None, align=None,
             before: float | None = None, after: float | None = None,
             line: float | None = None, keep_with_next: bool | None = None,
             style: str | None = None, latin: str = LATIN, east: str = EAST):
    p = doc.add_paragraph(style=style) if style else doc.add_paragraph()
    if text:
        run = p.add_run(text)
        run_font(run, size or 10.5, color or TEXT, bold, italic, latin, east)
    pf = p.paragraph_format
    if align is not None:
        p.alignment = align
    if before is not None:
        pf.space_before = Pt(before)
    if after is not None:
        pf.space_after = Pt(after)
    if line is not None:
        pf.line_spacing = line
    if keep_with_next is not None:
        pf.keep_with_next = keep_with_next
    return p


def add_rich_para(doc, parts, *, size: float = 10.5, after: float | None = None,
                  before: float | None = None, color: str = TEXT, line: float = 1.25,
                  keep_with_next: bool | None = None):
    """parts: [(text, bold, color-or-None), ...]"""
    p = doc.add_paragraph()
    for item in parts:
        text, bold, col = (item + (None,))[:3] if len(item) < 3 else item
        r = p.add_run(text)
        run_font(r, size, col or color, bold=bold)
    pf = p.paragraph_format
    pf.line_spacing = line
    if before is not None:
        pf.space_before = Pt(before)
    if after is not None:
        pf.space_after = Pt(after)
    if keep_with_next is not None:
        pf.keep_with_next = keep_with_next
    return p


def add_spacer(doc, pts: float = 4.0):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.space_before = Pt(0)
    pf.space_after = Pt(0)
    pf.line_spacing = Pt(max(1.0, pts))
    r = p.add_run("")
    run_font(r, 1)
    return p


def add_bullets(doc, items, *, numbered: bool = False, size: float = 10.5,
                color: str = TEXT, after: float = 3.5, left_cm: float = 0.55):
    for i, item in enumerate(items, 1):
        prefix = f"{i}.  " if numbered else "•  "
        p = doc.add_paragraph()
        pf = p.paragraph_format
        pf.left_indent = Cm(left_cm)
        pf.first_line_indent = Cm(-0.38)
        pf.space_before = Pt(0)
        pf.space_after = Pt(after)
        pf.line_spacing = 1.23
        r = p.add_run(prefix)
        run_font(r, size, ACCENT if not numbered else NAVY, bold=True)
        r = p.add_run(item)
        run_font(r, size, color)
    return None


def add_h1(doc, text: str):
    h = doc.add_heading(text, level=1)
    return h


def add_h2(doc, text: str):
    return doc.add_heading(text, level=2)


def add_h3(doc, text: str):
    return doc.add_heading(text, level=3)


def set_cell_bg(cell, fill: str) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    old = tcPr.find(qn("w:shd"))
    if old is not None:
        tcPr.remove(old)
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    tcPr.append(shd)


def set_cell_margins(cell, top: float = 0.07, left: float = 0.11,
                     bottom: float = 0.07, right: float = 0.11) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    old = tcPr.find(qn("w:tcMar"))
    if old is not None:
        tcPr.remove(old)
    tcMar = OxmlElement("w:tcMar")
    for edge, val in (("top", top), ("left", left), ("bottom", bottom), ("right", right)):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:w"), str(int(Cm(val).twips)))
        el.set(qn("w:type"), "dxa")
        tcMar.append(el)
    tcPr.append(tcMar)


def set_cell_borders(cell, **edges) -> None:
    """edges: top=('single', 'D7E0E7', 8) or 'nil'. Missing edges are nil."""
    tcPr = cell._tc.get_or_add_tcPr()
    old = tcPr.find(qn("w:tcBorders"))
    if old is not None:
        tcPr.remove(old)
    borders = OxmlElement("w:tcBorders")
    for edge in ("top", "left", "bottom", "right"):
        spec = edges.get(edge, "nil")
        el = OxmlElement(f"w:{edge}")
        if spec == "nil":
            el.set(qn("w:val"), "nil")
        else:
            val, color, sz = spec
            el.set(qn("w:val"), val)
            el.set(qn("w:sz"), str(sz))
            el.set(qn("w:space"), "0")
            el.set(qn("w:color"), color)
        borders.append(el)
    tcPr.append(borders)


def set_table_borders(table, color: str = BORDER, sz: int = 4, horizontal: bool = True,
                      vertical: bool = True) -> None:
    tblPr = table._tbl.tblPr
    old = tblPr.find(qn("w:tblBorders"))
    if old is not None:
        tblPr.remove(old)
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{edge}")
        enabled = edge in ("top", "bottom") or (edge == "insideH" and horizontal) or (
            edge in ("left", "right") or (edge in ("insideV",) and vertical)
        )
        if enabled:
            el.set(qn("w:val"), "single")
            el.set(qn("w:sz"), str(sz))
            el.set(qn("w:space"), "0")
            el.set(qn("w:color"), color)
        else:
            el.set(qn("w:val"), "nil")
        borders.append(el)
    tblPr.append(borders)


def set_table_width(table, widths_cm) -> None:
    table.autofit = False
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl = table._tbl
    tblPr = tbl.tblPr
    for tag in ("w:tblW", "w:tblLayout"):
        old = tblPr.find(qn(tag))
        if old is not None:
            tblPr.remove(old)
    total_twips = sum(int(Cm(w).twips) for w in widths_cm)
    tblW = OxmlElement("w:tblW")
    tblW.set(qn("w:w"), str(total_twips))
    tblW.set(qn("w:type"), "dxa")
    tblPr.append(tblW)
    layout = OxmlElement("w:tblLayout")
    layout.set(qn("w:type"), "fixed")
    tblPr.append(layout)
    grid = tbl.tblGrid
    for gridCol, w in zip(grid.gridCol_lst, widths_cm):
        # CT_TblGridCol.w is a Length attribute, not an integer twips value.
        # Assigning an int makes python-docx emit an unusable 1/20-pt number;
        # WPS honors tblGrid for fixed layouts and then collapses every column.
        gridCol.w = Cm(w)
    for row in table.rows:
        for cell, w in zip(row.cells, widths_cm):
            cell.width = Cm(w)


def set_row_cant_split(row, header: bool = False) -> None:
    trPr = row._tr.get_or_add_trPr()
    trPr.append(OxmlElement("w:cantSplit"))
    if header:
        h = OxmlElement("w:tblHeader")
        h.set(qn("w:val"), "true")
        trPr.append(h)


def fill_cell(cell, text: str, *, size: float = 8.8, color: str = TEXT,
              bold: bool = False, italic: bool = False, align=None,
              latin: str = LATIN, east: str = EAST, line: float = 1.12) -> None:
    p = cell.paragraphs[0]
    p.text = ""
    if text is not None and str(text) != "":
        r = p.add_run(str(text))
        run_font(r, size, color, bold, italic, latin, east)
    pf = p.paragraph_format
    pf.space_before = Pt(0)
    pf.space_after = Pt(0)
    pf.line_spacing = line
    if align is not None:
        p.alignment = align


def add_caption(doc, label: str) -> None:
    global TABLE_COUNTER
    TABLE_COUNTER += 1
    p = doc.add_paragraph(style="X Caption")
    r = p.add_run(f"表 {TABLE_COUNTER:02d}　{label}")
    run_font(r, 8.7, ACCENT, bold=True)


def add_table(doc, headers, rows, widths, *, caption: str | None = None,
              header_bg: str = NAVY, font_size: float = 8.9, header_size: float = 8.8,
              zebra: bool = True, aligns=None, row_fills=None, header_align=None,
              first_col_color: bool = False, first_col_bold: bool = False,
              row_font_colors=None, row_bolds=None, cell_margin=(0.07, 0.10, 0.07, 0.10)):
    """通用表格。headers=None 生成无表头表。aligns 为每列 WD_ALIGN_PARAGRAPH。"""
    if caption:
        add_caption(doc, caption)
    n_cols = len(widths)
    table = doc.add_table(rows=0, cols=n_cols)
    table.style = "Table Grid"
    if headers is not None:
        hrow = table.add_row()
        for i, (cell, head) in enumerate(zip(hrow.cells, headers)):
            set_cell_bg(cell, header_bg)
            set_cell_margins(cell, *cell_margin)
            fill_cell(cell, head, size=header_size, color=WHITE, bold=True,
                      align=(header_align or aligns)[i] if (header_align or aligns) else None)
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        set_row_cant_split(hrow, header=True)
    for ridx, row_data in enumerate(rows):
        row = table.add_row()
        fill = WHITE
        if row_fills is not None and ridx < len(row_fills) and row_fills[ridx]:
            fill = row_fills[ridx]
        elif zebra and ridx % 2 == 1:
            fill = PALE
        for cidx, (cell, val) in enumerate(zip(row.cells, row_data)):
            set_cell_bg(cell, fill)
            set_cell_margins(cell, *cell_margin)
            color = TEXT
            if row_font_colors is not None and row_font_colors[ridx][cidx]:
                color = row_font_colors[ridx][cidx]
            if first_col_color and cidx == 0:
                color = ACCENT
            bold = first_col_bold and cidx == 0
            if row_bolds is not None and ridx < len(row_bolds) and row_bolds[ridx] and cidx in (0,):
                bold = True
            fill_cell(cell, val, size=font_size, color=color, bold=bold,
                      align=aligns[cidx] if aligns else None)
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER if aligns else WD_ALIGN_VERTICAL.TOP
        set_row_cant_split(row)
    set_table_width(table, widths)
    set_table_borders(table, color=BORDER, sz=4, horizontal=True, vertical=False)
    add_spacer(doc, 4)
    return table


def add_callout(doc, title: str | None, body_lines, *, fill: str = PALE_BLUE,
                accent: str = ACCENT, title_color: str | None = None,
                size: float = 9.7, title_size: float = 9.9):
    table = doc.add_table(rows=1, cols=1)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = table.cell(0, 0)
    set_cell_bg(cell, fill)
    set_cell_margins(cell, top=0.13, left=0.23, bottom=0.13, right=0.20)
    set_cell_borders(cell, left=("single", accent, 22), top="nil", bottom="nil", right="nil")
    p = cell.paragraphs[0]
    p.text = ""
    first = True
    if title:
        r = p.add_run(title)
        run_font(r, title_size, title_color or accent, bold=True)
        p.paragraph_format.space_after = Pt(3)
        first = False
    for i, line in enumerate(body_lines):
        if first:
            target = p
        else:
            target = cell.add_paragraph()
        r = target.add_run(line)
        run_font(r, size, TEXT)
        target.paragraph_format.space_before = Pt(0)
        target.paragraph_format.space_after = Pt(1.5 if i < len(body_lines) - 1 else 0)
        target.paragraph_format.line_spacing = 1.23
        first = False
    set_table_width(table, [CONTENT_CM])
    set_table_borders(table, color=fill, sz=2, horizontal=False, vertical=False)
    add_spacer(doc, 4)
    return table


def add_code_block(doc, lines, *, size: float = 8.8, fill: str = "F3F6F8",
                   accent: str = ACCENT):
    table = doc.add_table(rows=1, cols=1)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = table.cell(0, 0)
    set_cell_bg(cell, fill)
    set_cell_margins(cell, top=0.12, left=0.20, bottom=0.12, right=0.16)
    set_cell_borders(cell, left=("single", accent, 18), top="nil", bottom="nil", right="nil")
    p = cell.paragraphs[0]
    p.text = ""
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.14
    for i, line in enumerate(lines):
        r = p.add_run(line)
        run_font(r, size, TEXT, latin=CODE, east=EAST)
        if i < len(lines) - 1:
            r.add_break()
    set_table_width(table, [CONTENT_CM])
    set_table_borders(table, color=fill, sz=2, horizontal=False, vertical=False)
    add_spacer(doc, 4)
    return table


def add_para_border(p, edge: str = "bottom", color: str = BORDER, sz: int = 6, space: int = 3):
    pPr = p._p.get_or_add_pPr()
    pBdr = pPr.find(qn("w:pBdr"))
    if pBdr is None:
        pBdr = OxmlElement("w:pBdr")
        pPr.append(pBdr)
    el = OxmlElement(f"w:{edge}")
    el.set(qn("w:val"), "single")
    el.set(qn("w:sz"), str(sz))
    el.set(qn("w:space"), str(space))
    el.set(qn("w:color"), color)
    pBdr.append(el)


def add_field(paragraph, instr: str, *, size: float = 8.2, color: str = MUTED) -> None:
    run = paragraph.add_run()
    run_font(run, size, color)
    r = run._r
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr_el = OxmlElement("w:instrText")
    instr_el.set(qn("xml:space"), "preserve")
    instr_el.text = f" {instr} "
    fld_sep = OxmlElement("w:fldChar")
    fld_sep.set(qn("w:fldCharType"), "separate")
    txt = OxmlElement("w:t")
    txt.text = "1"
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    for el in (fld_begin, instr_el, fld_sep, txt, fld_end):
        r.append(el)


def setup_styles(doc: Document) -> None:
    styles = doc.styles
    normal = styles["Normal"]
    style_font(normal, 10.5, TEXT)
    pf = normal.paragraph_format
    pf.space_before = Pt(0)
    pf.space_after = Pt(5)
    pf.line_spacing = 1.25

    specs = {
        "Heading 1": (19, NAVY, True, 0, 10),
        "Heading 2": (13.5, ACCENT, True, 13, 5),
        "Heading 3": (11.3, NAVY, True, 9, 3),
    }
    for name, (size, color, bold, before, after) in specs.items():
        st = styles[name]
        style_font(st, size, color, bold=bold)
        st.paragraph_format.space_before = Pt(before)
        st.paragraph_format.space_after = Pt(after)
        st.paragraph_format.keep_with_next = True
        st.paragraph_format.line_spacing = 1.08 if name == "Heading 1" else 1.15
    styles["Heading 1"].paragraph_format.page_break_before = True
    styles["Heading 1"].paragraph_format.space_before = Pt(0)
    styles["Heading 1"].paragraph_format.space_after = Pt(14)
    styles["Heading 2"].paragraph_format.keep_with_next = True
    styles["Heading 3"].paragraph_format.keep_with_next = True

    caption = styles.add_style("X Caption", WD_STYLE_TYPE.PARAGRAPH)
    caption.base_style = styles["Normal"]
    style_font(caption, 8.7, ACCENT, bold=True)
    caption.paragraph_format.space_before = Pt(8)
    caption.paragraph_format.space_after = Pt(3)
    caption.paragraph_format.keep_with_next = True
    caption.paragraph_format.line_spacing = 1.1

    lead = styles.add_style("X Lead", WD_STYLE_TYPE.PARAGRAPH)
    lead.base_style = styles["Normal"]
    style_font(lead, 13.2, NAVY, bold=True)
    lead.paragraph_format.space_before = Pt(0)
    lead.paragraph_format.space_after = Pt(8)
    lead.paragraph_format.line_spacing = 1.3

    small = styles.add_style("X Small", WD_STYLE_TYPE.PARAGRAPH)
    small.base_style = styles["Normal"]
    style_font(small, 8.6, MUTED)
    small.paragraph_format.space_before = Pt(0)
    small.paragraph_format.space_after = Pt(3)
    small.paragraph_format.line_spacing = 1.15


def setup_page(doc: Document) -> None:
    section = doc.sections[0]
    section.orientation = WD_ORIENT.PORTRAIT
    section.page_width = Cm(21.0)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(2.05)
    section.bottom_margin = Cm(1.95)
    section.left_margin = Cm(2.0)
    section.right_margin = Cm(2.0)
    section.header_distance = Cm(0.95)
    section.footer_distance = Cm(0.9)
    section.different_first_page_header_footer = True

    header = section.header
    hp = header.paragraphs[0]
    hp.text = ""
    hp.paragraph_format.tab_stops.add_tab_stop(Cm(CONTENT_CM), WD_TAB_ALIGNMENT.RIGHT)
    hp.paragraph_format.space_after = Pt(0)
    hp.paragraph_format.line_spacing = 1.0
    add_para_border(hp, "bottom", BORDER, 6, 3)
    r = hp.add_run("X 编程语言　·　原始标准库与原始函数定义")
    run_font(r, 8.0, MUTED)
    r = hp.add_run("\t\tX1 规格草案　·　v0.1-draft")
    run_font(r, 8.0, MUTED)

    footer = section.footer
    fp = footer.paragraphs[0]
    fp.text = ""
    fp.paragraph_format.tab_stops.add_tab_stop(Cm(CONTENT_CM), WD_TAB_ALIGNMENT.RIGHT)
    fp.paragraph_format.space_before = Pt(0)
    fp.paragraph_format.space_after = Pt(0)
    add_para_border(fp, "top", BORDER, 6, 4)
    r = fp.add_run("Aster 开源计划　·　X 项目　|　本稿是规格草案，不是实现完成声明")
    run_font(r, 7.8, MUTED)
    r = fp.add_run("\t\t第 ")
    run_font(r, 8.0, MUTED)
    add_field(fp, "PAGE")
    r = fp.add_run(" 页 / 共 ")
    run_font(r, 8.0, MUTED)
    add_field(fp, "NUMPAGES")
    r = fp.add_run(" 页")
    run_font(r, 8.0, MUTED)


def build_cover(doc: Document) -> None:
    add_spacer(doc, 8)
    block = doc.add_table(rows=1, cols=1)
    block.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = block.cell(0, 0)
    set_cell_bg(cell, NAVY_DARK)
    set_cell_margins(cell, top=0.78, left=0.76, bottom=0.80, right=0.72)
    set_cell_borders(cell, top="nil", left="nil", bottom="nil", right="nil")
    p = cell.paragraphs[0]
    p.text = ""
    r = p.add_run("ASTER 开源计划　/　PROJECT X")
    run_font(r, 9.2, "7BD3C7", bold=True)
    p.paragraph_format.space_after = Pt(21)
    p.paragraph_format.line_spacing = 1.0

    p = cell.add_paragraph()
    r = p.add_run("X 编程语言")
    run_font(r, 38, WHITE, bold=True)
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.line_spacing = 1.05

    p = cell.add_paragraph()
    r = p.add_run("原始标准库与原始函数定义")
    run_font(r, 21, "E6F0F5", bold=True)
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(25)
    p.paragraph_format.line_spacing = 1.15

    p = cell.add_paragraph()
    r = p.add_run("X1 规格草案　　·　　v0.1-draft")
    run_font(r, 10.8, "B9CEDB", bold=True)
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.0
    set_table_width(block, [CONTENT_CM])
    set_table_borders(block, color=NAVY_DARK, sz=2, horizontal=False, vertical=False)

    p = add_para(doc, "“简单易懂；下可到底层开发，上可到 AI 编程。”", size=14.2,
                 color=ACCENT, bold=True, before=24, after=5, line=1.35)
    add_para(doc, "Aster 开源计划  ·  X 项目　|　2026-12-15　|　第一份标准库规格草案",
             size=9.2, color=MUTED, after=20)

    meta = [
        ("文档编号", DOC_ID),
        ("文档状态", "草案 · 供 Aster 审阅；A-01～A-05 已获 Aster 批准"),
        ("第一署名", "Aster-ded（Aster）· 理论开发者 / 项目发起人"),
        ("开发支持", "DSH Agent · 代码开发支持"),
    ]
    t = doc.add_table(rows=0, cols=2)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, (k, v) in enumerate(meta):
        row = t.add_row()
        fill = PALE if i % 2 == 0 else WHITE
        for cell in row.cells:
            set_cell_bg(cell, fill)
            set_cell_margins(cell, 0.11, 0.16, 0.11, 0.12)
        fill_cell(row.cells[0], k, size=8.8, color=MUTED, bold=True)
        fill_cell(row.cells[1], v, size=9.5, color=NAVY, bold=(i < 2))
        set_row_cant_split(row)
    set_table_width(t, [3.15, 13.85])
    set_table_borders(t, color=WHITE, sz=2, horizontal=True, vertical=False)
    add_spacer(doc, 8)
    add_para(doc, "阅读提示：本稿定义“设计上应当是什么”；其中没有任何函数被宣称为已实现或已通过测试。",
             size=8.7, color=MUTED, italic=True, before=10, after=0, line=1.25)


def build_front_matter(doc: Document, counts: dict) -> None:
    add_h1(doc, "文档信息")
    rows = [
        ("文档标题", "X 编程语言 · 原始标准库与原始函数定义"),
        ("文档编号", DOC_ID),
        ("版本 / 日期", f"{B_VERSION}　/　{DOC_DATE}"),
        ("文档性质", "X1 规格第一切片草案；原始标准库与原始函数目录的首次定义"),
        ("直接依据", "Aster 13:31 目标指示；Aster 13:41 “准了”；策略 v0.3；ADR-0003"),
        ("批准状态", "A-01～A-05 已于 2026-12-15 13:41 获 Aster 批准；本稿内容尚待审阅冻结"),
        ("署名", "第一署名（理论开发者 / 项目发起人）：Aster-ded（Aster）\n第二署名（代码开发支持）：DSH Agent"),
        ("规范词", "“必须 / 必须不”＝强制；“应当”＝推荐默认；“可以”＝可选。未标“已实现”的一切内容均为设计定义。"),
    ]
    add_table(doc, None, rows, [3.0, 14.0], font_size=8.9, zebra=True,
              first_col_color=True, first_col_bold=True,
              cell_margin=(0.09, 0.13, 0.09, 0.13), row_fills=[PALE if i % 2 == 0 else WHITE for i in range(len(rows))])

    add_h2(doc, "批准记录")
    add_callout(doc, "2026-12-15 13:41　Aster：“准了”", [
        "策略 v0.3 的 A-01～A-05 按推荐默认获得批准：统一静态核心；Python 种子 xcc0 → X 自写 xcc1 自举；过渡期允许系统 as/ld；安全默认自动管理 + headed/unsafe 手工层；Windows x86-64 与最小自举子集优先。",
        "批准的是路线与工程取舍，不等于本稿每个名称已经冻结，也不等于编译器、运行时、标准库已经实现。下一步是按 Aster 指示先定义原始标准库与原始函数；本文件就是该定义的第一版草案。",
    ], fill=ACCENT_LIGHT, accent=ACCENT, title_color=NAVY, size=9.35, title_size=9.7)

    add_h2(doc, "修订记录")
    revision_rows = [
        ("v0.1-draft", DOC_DATE, "DSH Agent（受 Aster 委托起草支持）", "首版草案：定位、规则、类型/错误、模块地图、全部原始函数目录、验收与审阅默认。"),
    ]
    add_table(doc, ["版本", "日期", "起草支持", "内容"], revision_rows, [2.2, 2.0, 4.0, 8.8],
              caption="修订记录", font_size=8.8, header_size=8.8)

    add_h2(doc, "阅读方式")
    add_bullets(doc, [
        "先读“摘要”和“第 1 章”：了解原始标准库是什么、为什么只有这么大；再读“第 4 章”模块地图。",
        "需要实现或评审 API 时直接查“第 5 章”：9 张目录表就是本稿的规范主体，每个函数只定义一次。",
        "文中的函数签名是逻辑规范记号，不是最终 X 源码语法；方法调用、导入别名等表面写法见后续语法规格，但必须降糖为同一规范名与同一语义。",
        "所有“已通过 / 已实现 / 性能”字样的缺省状态都是“没有”。本稿仅生成规格文档与完成文档自检；X0 原有的借宿主测试不是新标准库的实现证明。",
    ], size=9.55, after=2.2)


def build_contents(doc: Document) -> None:
    add_h1(doc, "目录")
    add_para(doc, "本页是阅读地图；“导航窗格”会按 Word 标题级别显示完整层级。", size=9.3, color=MUTED, after=8)
    rows = [
        ("摘要", "原始标准库的一句话定义、关键数字与五条主张"),
        ("1　定位与边界", "术语、本稿包含与不包含、X0 的参考地位"),
        ("2　设计与命名规则", "七条原则、分层方向、命名法、规范签名读法、版本冻结"),
        ("3　类型、内存与错误", "标量/复合类型、运算符建议默认、所有权、错误模型"),
        ("4　原始标准库地图", "core 六模块 + std 三模块、A/B 两个落地档位"),
        ("5　原始函数目录", "9 个模块逐个函数的签名、契约与档位（规范主体）"),
        ("6　实现顺序、验收与闸门", "建议垂直切片、测试族、完成定义、G1 冻结"),
        ("7　未纳入范围与后续路线", "哪些能力不急、不塞入核心、以后如何接到 AI"),
        ("8　审阅重点与结语", "需要 Aster 重点批注的六项默认与收束"),
    ]
    t = add_table(doc, ["章节", "读什么"], rows, [5.2, 11.8], font_size=9.5, header_size=8.8,
                  first_col_color=False, first_col_bold=True)
    for row in t.rows[1:]:
        for p in row.cells[0].paragraphs:
            for r in p.runs:
                r.font.color.rgb = rgb(NAVY)
    add_spacer(doc, 8)
    add_callout(doc, "文档边界速记", [
        "规范主体：第 3、4、5 章，尤其是第 5 章的目录表。",
        "建议默认：运算符溢出、OOM、str.slice、Map 键限制等尚无 Aster 逐条确认，集中列在第 8 章 Q-01～Q-06；本稿先按推荐默认书写。",
        "非本稿范围：语法全集、编译器实现、内存模型细节、.xc/.xd 格式、AI 库、Android/GPU。",
    ], fill=PALE_BLUE, accent=NAVY)


def build_summary(doc: Document, counts: dict) -> None:
    add_h1(doc, "摘要")
    add_para(doc, "先有可自举的最小地基，再有通向底层与 AI 的宽度。", style="X Lead")
    add_para(doc,
             "本稿把“原始标准库”定义为 X 走向自举前哨的最小公共函数地基：一组数量受控、语义明确、"
             "两种表面共用、能支撑第一个原生程序并最终支撑用 X 自举编译器的标准函数。它不是完整标准库，"
             "更不是 AI 库；它是 X 自举与上层世界共用的第一块自有土壤。", size=10.7, after=10)

    cards = [
        ("2", "层世界", "core（纯基础）\nstd（OS 薄边界）"),
        (str(counts["modules"]), "个模块", "core 6 个\nstd 3 个"),
        (str(counts["total"]), "个候选函数", f"A 档 {counts['A']} 个\nB 档 {counts['B']} 个"),
        (f"{counts['A']} / {counts['B']}", "A / B 落地档", "先跑起来\n再补全自举"),
    ]
    ct = doc.add_table(rows=2, cols=4)
    ct.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, (num, label, sub) in enumerate(cards):
        c0 = ct.cell(0, i)
        c1 = ct.cell(1, i)
        for c in (c0, c1):
            set_cell_bg(c, PALE_BLUE if i % 2 == 0 else ACCENT_LIGHT)
            set_cell_margins(c, 0.10, 0.14, 0.07, 0.12)
        fill_cell(c0, num, size=21, color=NAVY, bold=True)
        fill_cell(c1, label + "\n" + sub, size=8.6, color=MUTED, line=1.25)
        c0.paragraphs[0].paragraph_format.space_before = Pt(3)
        c1.paragraphs[0].paragraph_format.space_after = Pt(2)
        c1.vertical_alignment = WD_ALIGN_VERTICAL.TOP
    set_table_width(ct, [4.25] * 4)
    set_table_borders(ct, color=WHITE, sz=14, horizontal=True, vertical=True)
    add_spacer(doc, 8)

    add_h2(doc, "本稿的五条主张")
    add_bullets(doc, [
        "一个主体、两种表面、一套函数。headed 与 headless 共享同一规范函数与同一语义；Python 式方法调用只是降糖，不另造一套“无头库”。",
        "小核心、薄系统层。原始库只收 core 与最小 std；网络、线程、路径库、正则、JSON、张量与 AI 全部留在外围后续阶段，不把最大视野误做成最大初始库。",
        "先 A 后 B，最后才是“完成”。A 档让首个原生垂直切片跑起来；B 档补全到足以用 X 写 xcc1。二者都通过契约测试并由自有实现承担后，才可称原始标准库基线。",
        "失败必须显式。可恢复失败用 Result，缺席用 Option；违反前置条件与安全分配失败按明确的致命 panic 策略处理。checked / wrapping / saturating 分开命名，不允许静默回绕。",
        "名字先稳定，实现要可审计。每个候选函数有唯一规范名、签名、契约、档位与验收要求；X0 的借宿主通过不算它们的实现。",
    ], numbered=True, size=10.0, after=5)

    add_callout(doc, "一页结论", [
        f"原始标准库 = {counts['core_modules']} 个 core 模块 + {counts['std_modules']} 个 std 模块 = {counts['modules']} 个模块；本稿候选原始函数共 {counts['total']} 个（A 档 {counts['A']}，B 档 {counts['B']}）。",
        "设计目标：小到能逐条冻结与实现，完整到足以喂出第一个自举编译器，统一到能同时托住 C 风格底层能力与高层 AI 应用。",
        "当前状态：只是 v0.1 草案。未实现、未做性能测试、未过 G1。",
    ], fill=GOLD_LIGHT, accent=GOLD, title_color=GOLD)


def chapter_1(doc: Document, counts: dict) -> None:
    add_h1(doc, "1　定位与边界")
    add_para(doc, "先冻结一小块能自举的标准函数，再向外生长。", style="X Lead")
    add_h2(doc, "1.1　为什么要先定义原始标准函数")
    add_para(doc, "编译器只解决“把程序翻译正确”；程序还要有可依赖的基础行为。若字符串怎样数长度、数组越界返回什么、整数溢出怎么办、谁释放内存都没有统一答案，编译器、运行时、库与用户程序就会各说各话，双模式也会长成两套语言。")
    add_para(doc, "因此第一份标准库文档不追求多，而是先选出数量受控、可逐条测试、足以支撑第一个原生程序并走向自举的函数。它们先成为共同契约，再谈扩展；后续的 AI、底层、网络、Android 都只能在这个稳定地基上长出来。")
    add_h2(doc, "1.2　三个术语")
    add_table(doc, ["术语", "本稿中的定义"], [
        ("原始标准库", "X1 规格首批最小标准库断面：core 的六个基础模块与 std 的三个最小系统模块，共 9 个模块。它是完整标准库的第一块，不是全部，也不是数据类型意义上的 primitive types。"),
        ("原始函数", f"上述模块向 X 程序公开、具有规范逻辑名、签名与契约的普通函数，本稿候选共 {counts['total']} 个。方法调用、别名等表面写法不是新函数；运算符与编译器私有内建不属于原始函数。"),
        ("内建原语", "语言/编译器直接识别的运算与构造：算术、比较、逻辑、位运算、索引/控制流等（最终语法以语言语义篇为准）。编译器可以把原始函数内联、特化或替换为等价实现，但必须保持本稿的可观察行为。"),
    ], [2.7, 14.3], font_size=9.2, first_col_color=True, first_col_bold=True)
    add_h2(doc, "1.3　本稿包含什么")
    add_bullets(doc, [
        "原始标准库的定位、边界、设计原则、命名与版本规则。",
        "定义签名所需的基础类型、内存所有权约定与错误模型。",
        f"{counts['modules']} 个模块的地图，以及 {counts['total']} 个候选原始函数的规范逻辑名、签名、契约与 A/B 档位。",
        "建议的垂直切片顺序、验收测试族、完成定义与需 Aster 审阅的工程默认。",
    ])
    add_h2(doc, "1.4　本稿不包含什么")
    add_table(doc, ["不属于本稿", "归属 / 说明"], [
        ("完整标准库", "网络、线程、时间/随机、环境变量、路径库、目录遍历、正则、JSON、日志、完整集合与迭代器等，均在后续 std 增量中另定。"),
        ("底层与 unsafe API", "裸指针、手工 alloc/free、布局与 ABI 细节、C 互操作、内联汇编等属于已批准的“底层方向”，但具体 API 由内存/unsafe 规格与 X5 定义；本稿只用安全工具与借用切片。"),
        ("编译器与格式规格", "完整词法/语法/类型检查、代码生成、.xc/.xd/.exe 容器与 ABI、自举验收方案不在本稿；本稿只给标准库这一小片契约。"),
        ("实现与性能", "没有任何函数已实现，没有基准或性能宣称；不设虚假日期。"),
    ], [3.2, 13.8], font_size=9.1, first_col_color=True, first_col_bold=True)
    add_h2(doc, "1.5　X0 原型的参考地位")
    add_para(doc, "X0 借 CPython/g++ 的可运行原型仍是行为 oracle 与测试资产，其 .x 模式头、退出码与内部缓存规则不变。但它不是本稿任何函数的实现：X0 没有 core.* 或 std.* 标准库、没有 .xc 库或可分发 .exe，原 69 条测试也不能为这里的任何契约背书。本稿的目录只有在 X2/X3 由自有编译器与运行时真实落地并通过验收后，才能改称“已实现”。")


def chapter_2(doc: Document, counts: dict) -> None:
    add_h1(doc, "2　设计与命名规则")
    add_h2(doc, "2.1　七条设计原则")
    add_table(doc, ["原则", "在本稿中的落点"], [
        ("01　小核心，大外围", "原始库只放自举与普通程序必需的基础函数；宽视野交给层层叠加的库，不提前塞进核心。"),
        ("02　一个名字，一种行为", "每个函数只有一条规范签名与一套可观察语义；同一输入、同一平台下结果与错误类别确定。"),
        ("03　两种表面，一套函数", "headed 与 headless 共享 AST/HIR、ABI 与规范函数；方法写法只是降糖，不产生第二套标准库语义。"),
        ("04　失败写在签名里", "可恢复错误用 Result，缺席用 Option，违反明确前置条件与 OOM 用致命 panic；不用魔法返回码或静默截断。"),
        ("05　字节与文本不混", "UTF-8 字节数是 byte_len；Unicode 标量、字素、显示宽度不是同一概念。本稿不偷做规范化或转码。"),
        ("06　确定性、无隐藏环境", "数值/格式/错误不依赖区域设置；std 副作用逐项写明。不暴露 Map 迭代顺序，避免把实现哈希顺序写成语言契约。"),
        ("07　自有实现可审计", "最终由 X 自有运行时/库实现；OS 调用只在 std 的薄层出现并留档。种子阶段借用的实现不得冒充“自有标准库完成”。"),
    ], [4.0, 13.0], font_size=9.0, first_col_color=False, first_col_bold=True,
       row_font_colors=[[NAVY, TEXT] for _ in range(7)])
    add_h2(doc, "2.2　分层与依赖方向")
    add_para(doc, "依赖只能向上：core 不调用 std；std 可以使用 core 与 OS；应用、工具链与后续 xai 使用 core/std。core 的分配型函数依赖运行时提供的分配器，但不调用文件、进程或控制台。")
    add_code_block(doc, [
        "应用 / 工具链 / xai（后续，不在本稿）",
        "        ▲",
        "std   ——   io · env · fs          ← 唯一的 OS 薄边界",
        "        ▲",
        "core  ——   mem · num · text · vec · map · fmt",
        "        ▲",
        "语言内建原语（运算符、类型构造、控制流；不是函数目录的一部分）",
    ])
    add_para(doc, "注：core 的 freestanding 最小子集如何排除依赖分配器的函数，由运行时规格在 X3 前细化；这不改变本稿的模块归属与契约。", size=8.8, color=MUTED)
    add_h2(doc, "2.3　命名约定")
    add_bullets(doc, [
        "规范名一律 ASCII，模块路径小写点分：core.mem.size_of、std.io.writeln；最终导入语法由语法规格定义，别名不得改变规范名。",
        "类型用 PascalCase：Vec<T>、Map<K, V>、Utf8Error；原始类型小写：str、usize、f64；泛型参数用 T、K、V、E。",
        "函数用 snake_case，以动词开头。仅保留稳定的短词：mem、num、fmt、fs、env、io、len、abs、dec 等；不造含糊首字母缩写。",
        "bool 返回 bool，不用 0/1 神器值；可能缺席的查找/删除返回 Option；可能越界但调用者要处理的修改返回 Result；I/O 与解析等系统/输入错误返回 Result。",
        "checked / wrapping / saturating 前缀不可省略：名字本身必须说明溢出策略，不能靠注释或编译选项猜。",
    ], size=10.0)
    add_h2(doc, "2.4　规范签名怎样读")
    add_para(doc, "本稿签名是语言无关的逻辑记号，用来冻结规范名、参数角色、返回类型和失败类别；它不是最终源码语法。例如最终 headless 可能允许 v.push(x)、headed 可能用模块或运算符调用，但都必须映射到同一条 core.vec.push<T>(&mut Vec<T>, T) -> () 契约。", after=6)
    add_table(doc, ["记号", "含义"], [
        ("T、K、V、E", "类型参数占位符；T: Int 表示 T 必须是本稿定义的全部定宽整数之一；T: Float 表示 f32 或 f64。"),
        ("&T　/　&mut T", "只读借用 / 可写借用（规范记号，不代表已经决定 Rust 式借用检查器）。生命周期与失效规则见 §3.4。"),
        ("&[T]　/　&mut [T]", "借用的连续切片视图；本稿实际只用 &[u8]、&mut [u8] 以及 &[T] 作为 Vec 只读视图。"),
        ("Option<T>", "Some(T) 或 None；表示缺席或不可表示，不携带错误细节。"),
        ("Result<T, E>", "Ok(T) 或 Err(E)；表示可恢复、调用者应判断的失败。"),
        ("()　/　Never", "() 是 unit 返回；Never 表示函数不返回到调用者（如 exit）。"),
        ("→、<T>", "逻辑签名分隔符。不是最终 X 语法的硬性规定；方法语法是表面糖而非新函数。"),
    ], [3.0, 14.0], font_size=9.0, first_col_color=True, first_col_bold=True,
       caption="规范签名记号")
    add_h2(doc, "2.5　版本与冻结规则")
    add_bullets(doc, [
        "v0.1-draft 是首份草案。Aster 审阅并给出修订意见后形成冻结候选；通过 G1 时记录唯一版本、日期与 Git 提交，作为之后实现的冻结回归基线。",
        "冻结后新增函数、增加便利别名（不改变旧名）可作为向后兼容的小版本；删除、重命名、改参数/返回、改错误类别或改可观察语义必须走 ADR 与版本升级，并给出迁移说明。",
        "实现可以先于某条目录冻结而试验，但不得把试验实现的偶然行为写成规范；未实现条目必须仍标“未实现”，不得以计划/占位冒充存在。",
        "若本稿与已批准策略或 ADR 冲突，以更高层决策为准并立即修订本稿；本稿不重新开启 A-01～A-05。",
    ], size=10.0)


def chapter_3(doc: Document, counts: dict) -> None:
    add_h1(doc, "3　类型、内存与错误")
    add_para(doc, "签名必须有共同的地基。本章只定义理解原始函数所需的最小类型、所有权与错误约定；完整类型系统、语法与运行时细节归 X1 其他规格。", style="X Lead")
    add_h2(doc, "3.1　标量与内建类型")
    add_table(doc, ["类型", "语义速记", "原始函数中的用途"], [
        ("bool", "true / false 两种值。", "判断、比较结果、条件、Map 键。"),
        ("i8、i16、i32、i64", "定宽有符号二进制补码整数，位宽分别为 8/16/32/64；范围 −2^(N−1) .. 2^(N−1)−1。", "core.num 的显式算术族、core.fmt、Map 键。"),
        ("u8、u16、u32、u64", "定宽无符号整数，位宽分别为 8/16/32/64；范围 0 .. 2^N−1。u8 是字节工具的基本单位。", "字节、core.num、core.fmt、Map 键。"),
        ("isize、usize", "指针宽度的有符号/无符号整数；第一目标 Windows x86-64 上均为 64 位。usize 表示长度、容量、索引与字节偏移，必须能表示对象大小。", "所有长度/索引/计数签名。"),
        ("f32、f64", "IEEE-754 binary32 / binary64 浮点，默认舍入到最近偶数；NaN ≠ NaN；首版不启 fast-math。", "core.num 的 NaN/无穷/有限谓词；更多浮点函数后置。"),
        ("()、Never", "() 是 unit；Never 是无返回值的底部类型。", "无返回函数写 -> ()；std.env.exit 写 -> Never。"),
    ], [3.0, 8.2, 5.8], font_size=8.8, first_col_color=True, first_col_bold=True,
       caption="标量与非容器内建类型")
    add_h2(doc, "3.2　复合类型与借用记号")
    add_table(doc, ["类型 / 记号", "本稿中的语义"], [
        ("Option<T>", "内建的和类型：Some(T) 或 None。首版只定义其含义，不额外定义 Option 的辅助函数；用模式匹配使用。"),
        ("Result<T, E>", "内建的和类型：Ok(T) 或 Err(E)。E 是下表的具名错误类型；成功与失败互斥，失败不返回部分结果，除非个别 std 函数明确写出外部副作用。"),
        ("str", "不可变、严格合法的 UTF-8 文本值（不含隐式终止 NUL）。按值传递表现为不可变安全句柄；byte_len 计字节，不承诺规范化、locale 或字素。"),
        ("&T / &mut T", "只读/可写借用。由 get、get_mut、get 类函数返回的引用在所属容器下一次修改或释放前有效；不得越过所有者生命周期。"),
        ("&[T] / &mut [T]", "借用的连续切片视图，由借用的数据 + 长度构成；不拥有内存。首版公开用于字节缓冲与 Vec.as_slice 的只读视图。"),
        ("Vec<T>", "安全、拥有元素的连续动态数组：可增长、可索引、len/capacity 分离；元素按构造顺序存放；修改可能重排或搬移并使旧引用失效。"),
        ("Map<K, V>", "安全、拥有键值的映射。原始 v0.1 的 K 仅支持 bool、全部定宽整数与 str；无迭代 API，故未定义哈希迭代顺序。"),
    ], [3.2, 13.8], font_size=9.0, first_col_color=True, first_col_bold=True,
       caption="原始函数使用的主要复合类型")
    add_para(doc, "这些复合类型本身不引入 Python/C++ 运行时对象模型；它们的表示、析构与内存布局由自有运行时规格冻结。程序只依赖本稿写明的可观察语义。", size=8.9, color=MUTED)
    add_h2(doc, "3.3　整数与浮点的边界")
    add_callout(doc, "本稿建议默认 Q-01：操作符算术默认检测溢出", [
        "语言内建的整数 +、−、× 在安全代码中默认做溢出检测，溢出即触发明确的致命 panic；除法/余数遇到零或（有符号最小值 ÷ −1）同样 panic。需要回绕或饱和时必须显式调用 core.num.wrapping_* / saturating_*；需要可恢复判断时显式调用 checked_*。",
        "不自动做隐式有符号/无符号或有损宽度转换；不同宽度的混合算术必须显式转换（转换规则由类型规范定义）。位运算与移位的精确规则在语义篇冻结，本稿不先发明语法。",
        "浮点遵循 IEEE-754 基本分类：NaN 不等于自身，无穷与 NaN 都不是有限值；不把 NaN 当错误静默替换成 0。",
    ], fill=PALE_BLUE, accent=NAVY)
    add_h2(doc, "3.4　内存与所有权约定")
    add_bullets(doc, [
        "按已批准的 A-04，安全默认由语言/运行时自动、确定性地管理资源（从引用计数起步；具体表示与循环策略由内存规格冻结）。本稿的所有原始函数都是安全 API：str、Vec、Map 自动拥有与释放其资源，用户不手工 free。",
        "生产型函数（concat、slice、from_utf8、int_to_dec、args、read_bytes、read_stdin_all 等）返回新的拥有值；借用型函数（get、get_mut、as_slice、as_bytes）只返回视图，不复制、不延长所有者寿命。修改可能重新分配或搬移元素，从而使先前视图失效；不得在失效后访问。",
        "Vec<T>/Map<K,V> 拥有其元素/值；插入、替换、删除、clear、truncate 必须按值语义正确转移或释放资源，避免双重释放或泄漏。若 T 是自动管理对象，容器对它持有强所有权。",
        "分配失败策略（Q-02）：A/B 档的安全分配型 API 将“内存耗尽或容量计算溢出”视为不可恢复的致命 panic，不返回部分构造的对象；因此这些签名不写 Result<_, AllocError>。更低层可恢复的 try_alloc/RawPtr/手工释放接口不在本稿，留给运行时/unsafe 规格与 X5。",
        "OOM 与违反前置条件的 panic 默认终止当前进程，不保证可捕获或继续运行；它是契约的一部分，不是隐藏异常。任何不分配的函数不得暗中分配。",
        "裸指针、内存布局与 ABI、手工分配器、C 互操作、线程与 freestanding 仍属于已批准的底层方向，由 X5 与专门规格承载；本稿不把它们说成已支持。",
    ], size=9.8, after=3.8)
    add_h2(doc, "3.5　错误模型")
    add_para(doc, "错误处理只有三种明确出口，按情形分工，不互相冒充：", after=4)
    add_bullets(doc, [
        "缺席 → Option：合法范围内“没有这个值”，如 get 越界、pop 空数组、find 找不到。None 不是错误。",
        "可恢复失败 → Result：输入不合法、范围无效、UTF-8 失败、解析失败、I/O 失败等由调用者决定怎么办；Err 不携带“成功了一半”的返回值（外部已发生副作用会在 std 契约中说明）。",
        "契约违反或 OOM → 致命 panic：如 mem.copy 目标过短、reserve 长度溢出、安全分配失败、以及 §3.3 的运算符溢出/除零。哪些情形 panic 必须写进每个函数或全局策略，不允许实现随意加隐藏 panic。",
    ], size=9.8)
    add_table(doc, ["错误类型", "产生者", "可观察约定"], ERROR_TYPES, [2.6, 4.2, 10.2],
              font_size=8.7, first_col_color=True, first_col_bold=True, caption="原始函数可能返回的错误类型")
    add_para(doc, "未冻结字段的错误类型在本稿只冻结“可以失败并返回 Err”这一事实与类别；实现可提供额外诊断字段，但不得依赖其布局形成不兼容契约。错误类型同样属于未来公开标准库表面，不是宿主异常的透传。", size=8.9, color=MUTED)


def module_counts(module: dict) -> tuple[int, int, int]:
    a = sum(1 for f in module["funcs"] if f[3] == "A")
    b = sum(1 for f in module["funcs"] if f[3] == "B")
    return len(module["funcs"]), a, b


def chapter_4(doc: Document, counts: dict) -> None:
    add_h1(doc, "4　原始标准库地图")
    add_para(doc, f"{counts['modules']} 个模块分成两个世界：core 六模块给语言以不依赖操作系统的公共基础，std 三模块只负责最初级的 OS 薄边界。", style="X Lead")
    add_h2(doc, "4.1　模块总图")
    rows = []
    for m in MODULES:
        total, a, b = module_counts(m)
        rows.append((m["layer"], m["name"], m["responsibility"], m["os"], str(a), str(b), str(total)))
    rows.append(("合计", f"{counts['modules']} 个模块", "core 6 + std 3", "—", str(counts["A"]), str(counts["B"]), str(counts["total"])))
    fills = []
    for i, m in enumerate(MODULES):
        fills.append("F0F8F6" if m["layer"] == "std" and i % 2 == 0 else ("F7FAF5" if m["layer"] == "std" else WHITE))
    fills.append("E6EEF3")
    add_table(doc, ["层", "模块", "职责", "OS 边界", "A 档", "B 档", "小计"], rows,
              [1.05, 2.15, 6.25, 3.1, 1.0, 1.0, 1.05], font_size=8.35, header_size=8.1,
              aligns=[WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.LEFT,
                      WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.CENTER,
                      WD_ALIGN_PARAGRAPH.CENTER], row_fills=fills,
              caption="原始标准库模块总图与函数计数", cell_margin=(0.055, 0.07, 0.055, 0.07))
    # 总计行加粗上沿
    last = doc.tables[-1].rows[-1]
    for cell in last.cells:
        for p in cell.paragraphs:
            for r in p.runs:
                r.font.bold = True
                r.font.color.rgb = rgb(NAVY)
    add_h2(doc, "4.2　三层世界，本稿只取前两层")
    add_para(doc, "core 六模块是语言层基础：内存工具、显式整数算术、UTF-8 文本、动态数组、映射与整数格式。它们不读文件、不启动进程、不写控制台，也不依赖系统区域设置；动态内存由统一运行时分配器提供，之后可再定义不依赖分配器的 freestanding 子集。")
    add_para(doc, "std 三模块是系统边界：标准流、用户参数与进程退出、整文件读写。它们必须调用操作系统，边界很薄且逐平台实现，第一目标为 Windows x86-64。core 不得反向依赖 std。")
    add_para(doc, "更高层（路径、网络、线程、JSON、测试框架、张量、AI 工具）不在这两层里，更不在原始库首版里。视野的最大化来自清楚的分层与可增长外围，而不是把所有未来 API 一次写进一个小核心。")
    add_h2(doc, "4.3　A / B 两个落地档位")
    add_table(doc, ["档位", "目的", "首版内容特征", "何时算完成"], [
        ("A　首跑档", "首个垂直切片与简单独立程序：让自产可执行文件真正做一点事。", "内存基础工具；UTF-8 长度/比较/拼接/字节视图；Vec 基本读写追加删除；文本写出与退出。", f"{counts['A']} 个 A 档函数全部有实现、契约测试与证据；可被首批 X2 垂直切片使用。"),
        ("B　自举补全档", "原始标准库完整断面：支撑用 X 写 xcc1 与小型工具。", "显式整数全族、严格文本切片/查找/UTF-8 验证；Vec 完整操作；Map、整数解析/格式化、args、整文件读写、stdin。", f"其余 {counts['B']} 个 B 档函数全部实现并通过 A+B 冻结回归后，才具备进入自举开发的库条件。"),
    ], [2.35, 4.4, 5.7, 4.55], font_size=8.8, first_col_color=True, first_col_bold=True,
       caption="A/B 档位的含义", row_fills=[WHITE, "FBFDF9"])
    add_callout(doc, "档位不是可选菜单", [
        "A 与 B 都是最终 v0.1 原始标准库的规范组成部分；区别只是实现与验收的先后。A 全部落地再补 B，完成 B 后再用 X 写自举编译器。未完成 B 前，原始标准库基线不得宣称完成。",
        "所有 A/B 行均无“可选/以后再说”的豁免。若 A 档在 X2 试验中证明某条签名不实用，回到本稿以修订记录改，而不是在实现里偷偷换语义。",
    ], fill=GOLD_LIGHT, accent=GOLD, title_color=GOLD)


def add_function_table(doc: Document, module: dict) -> None:
    total, a, b = module_counts(module)
    headers = ["编号", "规范函数名与逻辑签名", "契约与边界", "档位"]
    rows = []
    row_fills = []
    row_font_colors = []
    for idx, (suffix, sig, desc, tier) in enumerate(module["funcs"]):
        rows.append((f"{module['prefix']}-{suffix}", sig, desc, tier))
        row_fills.append(WHITE if idx % 2 == 0 else "F6F9FB")
        row_font_colors.append([MUTED, NAVY, TEXT, ACCENT if tier == "A" else GOLD])
    t = add_table(doc, headers, rows, [1.90, 6.10, 7.90, 1.10], font_size=8.35, header_size=8.3,
                  zebra=False, aligns=[WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.LEFT,
                                       WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.CENTER],
                  row_fills=row_fills, row_font_colors=row_font_colors,
                  caption=f"{module['name']} 原始函数目录（{total} 个：A {a} / B {b}）",
                  cell_margin=(0.055, 0.075, 0.055, 0.075))
    # 逐格精细字体：编号等宽、签名等宽且函数名加粗、档位带底色
    for ridx, row in enumerate(t.rows[1:]):
        tier = module["funcs"][ridx][3]
        idcell, sigcell, desccell, tiercell = row.cells
        # 编号
        p = idcell.paragraphs[0]
        p.text = ""
        r = p.add_run(f"{module['prefix']}-{module['funcs'][ridx][0]}")
        run_font(r, 7.8, MUTED, bold=False, latin=CODE)
        set_cell_bg(tiercell, ACCENT_LIGHT if tier == "A" else GOLD_LIGHT)
        p = tiercell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        for r in p.runs:
            r.font.bold = True
        p.paragraph_format.keep_with_next = False
        # 签名：把函数名加粗，其余保持等宽常规
        sig = module["funcs"][ridx][1]
        cut = len(sig)
        for sep in ("(", "<"):
            pos = sig.find(sep)
            if pos != -1:
                cut = min(cut, pos)
        p = sigcell.paragraphs[0]
        p.text = ""
        r = p.add_run(sig[:cut])
        run_font(r, 8.1, NAVY, bold=True, latin=CODE)
        r = p.add_run(sig[cut:])
        run_font(r, 8.0, TEXT, bold=False, latin=CODE)
        p.paragraph_format.line_spacing = 1.10
    return t


def chapter_5(doc: Document, counts: dict) -> None:
    add_h1(doc, "5　原始函数目录")
    add_para(doc, "本章是本稿的规范主体。以下九张表列出全部候选原始函数；每个函数只定义一次，签名与契约冲突时以“更具体的那一条”为准，全局 OOM 与借用失效约定见 §3.4。", style="X Lead")
    add_callout(doc, "读表说明", [
        "编号：模块前缀 + 两位序号，供评审、测试与证据引用；不是最终 API 的一部分。",
        "签名：逻辑规范记号；参数名是契约文档用语，调用方可使用位置参数或将来定义的具名语法。返回 -> () 可省略表面 return 值，但规范类型仍是 unit。",
        "档位：A = 首个垂直切片；B = 自举补全。档位只表示实现先后，不表示可选。所有函数目前均为“设计定义，未实现”。",
    ], fill=PALE_BLUE, accent=NAVY)
    for idx, module in enumerate(MODULES, 1):
        add_h2(doc, f"5.{idx}　{module['name']} · {MODULE_SHORT[module['key']]}")
        add_para(doc, module["intro"], size=10.0, after=4)
        add_function_table(doc, module)
    add_para(doc, "以上 9 个模块、69 个函数构成 v0.1 草案的全部规范目录。没有隐藏的第十个模块；未在本章出现的函数名不属于本稿原始函数。", size=8.9, color=MUTED, before=2)


def chapter_6(doc: Document, counts: dict) -> None:
    add_h1(doc, "6　实现顺序、验收与闸门")
    add_para(doc, "定义之后怎么落地，必须同样可检验。本章给出建议顺序与完成标准，不是进度承诺；X1 未过 G1 前不写大规模编译器/库代码。", style="X Lead")
    add_h2(doc, "6.1　建议的垂直切片顺序")
    add_table(doc, ["顺序", "切片重点", "应产出的可验证事实"], [
        ("01", "最小类型/运算 + core.mem 基础 + std.io.writeln/write + std.env.exit", "由自有代码生成的本机 .exe 能写出一行固定文本并以期望状态退出；错误路径可观察。"),
        ("02", "core.num、core.fmt、core.text、core.vec", "整数边界矩阵、十进制往返、UTF-8 边界切分、动态数组增删改不变量通过；可用字符串与数组组织诊断。"),
        ("03", "core.map、std.env.args、std.fs 整文件接口；补齐 Vec/Map/文本剩余 B 档", "能读入 X 源文件、按 str 键建符号表、输出/写回产物；对无效输入给出 Result/Err。"),
        ("04", "A+B 全部合同测试与证据 → 进入用 X 写 xcc1", "原始标准库基线有自有实现与完整证据；只在此后才把编译器移植与自举作为下一主变量。"),
    ], [1.35, 6.5, 9.15], font_size=8.9, aligns=[WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.LEFT],
       caption="建议的原始库垂直切片（供 X2/X3 计划引用）")
    add_para(doc, "顺序可因编译器的首个可执行试验调整，但必须保持垂直：每刀都产出真实可运行/可拒绝的行为与证据；不得在没有最小 I/O 前先做宏大语法，也不得用宿主库结果替代自有函数。", size=9.0, color=MUTED)
    add_h2(doc, "6.2　每个函数的验收模板")
    add_para(doc, "每一个进入实现的函数至少需要下列四类用例，缺一类不得写“完成”：", after=4)
    add_bullets(doc, [
        "正向：典型输入得到规范返回值/状态变化，并核对所有权、顺序、容量、字节内容或退出状态。",
        "边界：空输入、零、0/最大长度、索引 0、index=len、最小值/最大值、多字节 UTF-8 截断边界、恰好容量等与契约相关的边界。",
        "负向：每个写明可失败的 Err、None 或 panic 情形至少各一例；确认没有部分返回、非法状态或未写明的副作用；错误类别按类型/字段检查，不仅比字符串。",
        "关系/性质：例如 checked 与数学参考一致、wrapping 与模运算一致、parse(format(x)) 对范围内 x 往返、Map 插入/删除不变量、文本字节视图与底层内容一致；可用固定随机种子差分但必须记录。",
    ], size=9.7)
    add_table(doc, ["代表性测试族", "必查要点"], [
        ("NUM / FMT", "每种整数宽度的 MIN/MAX/0/±1；除零；有符号 MIN ÷ −1 与 MIN % −1；checked/wrapping/saturating 对照；十进制解析拒绝 '+', 空白, 下划线, 空串, 越界；无符号拒绝 '-'；round-trip。"),
        ("TEXT", "ASCII、中文、emoji（多字节）长度；slice 切在码点内部必须 Err；from_utf8 拒绝超长编码、代理码点、越界码点、截断；空串语义；不做 NFC/NFD 归一化。"),
        ("VEC / MAP", "空容器、index=len；Err 后容器不变且长度保持；insert/remove 顺序与返回值；clear/truncate 的资源释放；Map 重复键返回旧值、缺失返回 None；不测试未承诺的遍历顺序。"),
        ("IO / FS", "writeln 的字节序列与 LF；不产生 CRLF/NUL；读取原始字节不擅自解码；无效 UTF-8 文本读取返回 Err；写入截断与部分失败的外部副作用在文档中如实说明。测试须标明平台与环境。"),
    ], [3.0, 14.0], font_size=8.8, first_col_color=True, first_col_bold=True, caption="按模块的验收测试族示例")
    add_h2(doc, "6.3　原始标准库“完成”的定义")
    add_table(doc, ["必须满足", "证据 / 判定"], [
        ("☐ 规范条目已冻结", "函数名、签名、契约、错误类型、档位在 G1 冻结版本中可定位；变更留痕。"),
        ("☐ 自有实现与归属清楚", "由 X 自有运行时/库实现；若种子/过渡阶段暂借宿主，逐项标明且不称完成。每个组件在审计表标“自有 / 借宿主退出中 / 系统工具 / OS 边界”。"),
        ("☐ 合同测试全部通过", "正/边/负/关系测试覆盖；失败、跳过、未测都如实列在证据包，不能报成全绿。"),
        ("☐ 文档与实现一致", "README、错误行为、示例与规范签名一致；不得悄悄扩语义或给某个模式开后门。"),
        ("☐ G4 无宿主验收", "自举后正常构建/运行不调用 CPython/g++ 实现这些函数；as/ld 若仍借用必须列明。此前不宣称“自有标准库完成”。"),
        ("☐ 版本三件套与账本", "记录 Git 提交、源/产物哈希、工具链与命令、测试耗时/输出、存储快照；新增长期产物不破 100GiB 底线与 X 50GB 常态基线。"),
    ], [4.6, 12.4], font_size=8.9, first_col_color=False, first_col_bold=True,
       row_font_colors=[[NAVY, TEXT] for _ in range(6)])
    add_h2(doc, "6.4　G1 冻结与变更")
    add_para(doc, "本稿生成与自检通过只说明文档完整、编号一致，不等于通过 X1 闸门。Aster 审阅本稿、对第 8 章 Q-01～Q-06 等默认作出批注/批准后，整理为冻结候选，连同其他 X1 规格一起过 G1。冻结后任何名字、签名、错误类别或语义变更都按 §2.5 留痕，不修改测试期望来掩盖回归。")


def chapter_7(doc: Document, counts: dict) -> None:
    add_h1(doc, "7　未纳入范围与后续路线")
    add_para(doc, "本稿刻意把“以后要有”与“现在先定”分开。下面的能力没有进入原始标准库，不等于永远不做。", style="X Lead")
    add_table(doc, ["方向", "典型内容", "归属 / 时点"], [
        ("完整通用标准库", "时间日期、随机、路径与目录遍历、环境变量、网络、线程同步、正则、JSON、日志、完整集合/字符串格式化、测试框架等。", "X3 之后按需要增量另立 std 规格；每项仍需自有实现、契约与验收。"),
        ("高层语言设施", "闭包/迭代器协议、异常语法（若需要）、完整泛型/约束、模块生态与包管理。", "语言语义与后续标准库规格；原始函数只用最基本的类型/借用/容器。"),
        ("底层与 unsafe", "RawPtr、alloc/dealloc、allocator 接口、手工内存、布局/ABI、C FFI、内联汇编、线程原语、freestanding 内核子集。", "已批准的 A-04 底层方向；由内存/unsafe 规格与 X5 承载，不在本稿提前承诺 API。"),
        ("AI / 张量库", "CPU 张量、数值线性代数、自动微分、模型/推理接口、与工具链的 AI 编程便利。", "X6 的 xai/应用库，建立在稳定的 core/std 与自举之后；GPU/外部加速器后置且与 AsterAI 协调。"),
        ("打包与平台", ".xc 库格式、.xd 扩展兼容 ABI、.exe 发布打包、.apk 与 Android、跨平台后端。", "X1 其他格式/ABI 规格和后续阶段；本稿的 std 只承诺首个 Windows x86-64 目标的行为。"),
    ], [2.8, 8.2, 6.0], font_size=8.9, first_col_color=True, first_col_bold=True,
       caption="有意后置的能力")
    add_h2(doc, "7.1　从原始函数通向 AI 编程的路径")
    add_para(doc, "“上可到 AI 编程”不会靠把 tensor 写进关键字。合理的路线是：原始 core 提供可靠的整数/浮点边界、字符串、连续数组、映射与内存工具；std 提供输入输出与文件；之后 xai 在这些稳定地基上提供张量布局、数值算子、自动微分、模型与工具接口。张量的连续内存可复用 Vec/切片思想，但不会在原始 Vec<T> 上偷偷加隐藏 GPU/张量魔法。")
    add_para(doc, "同样，“下可到底层”不靠把裸指针硬塞进每个安全函数；它由已批准的 headed/unsafe 通道、明确的布局/所有权模型、手工分配器与 ABI/系统互操作逐步提供。安全默认让大多数程序简单，显式底层权限让系统程序可控；两者共享同一类型核心与标准函数。")
    add_callout(doc, "范围纪律", [
        "先把原始函数做真、做稳、做自举；任何新模块只有在能说清它依赖哪层、由谁实现、如何测试与何时验收时才进入标准库。不要用新功能数量掩盖基础未完成。",
    ], fill=ACCENT_LIGHT, accent=ACCENT)


def chapter_8(doc: Document, counts: dict) -> None:
    add_h1(doc, "8　审阅重点与结语")
    add_para(doc, "A-01～A-05 已获批准，路线无需重开。本稿需要 Aster 在 G1 冻结前重点看的是以下六项工程默认；它们先按推荐默认写成规范，Aster 可直接逐项批注“可 / 改为……”。若未改，G1 时随本稿一同冻结。", style="X Lead")
    add_table(doc, ["编号", "默认选择", "理由与替代"], [
        ("Q-01", "安全代码的整数运算符默认检测溢出并 panic；回绕/饱和必须显式调用 core.num。", "防止静默错值，符合“失败显式”；若希望 C 风格默认回绕，可改为 headed 默认回绕但需明确模式差异，双模式语义风险更高。"),
        ("Q-02", "A/B 安全分配型 API 的 OOM/容量溢出按致命 panic，不返回 AllocError；低层可恢复分配以后再定义。", "保持第一个自举子集签名简单；若要求 OOM 也完全可恢复，大量签名要改 Result，复杂度上升。"),
        ("Q-03", "core.text.slice 返回独立的 str；借用子串视图不在首版。", "避免首版引入额外生命周期/视图类型；若优先性能，可后续加显式只读 StrSlice。"),
        ("Q-04", "原始 Map 的 K 仅 bool、定宽整数、str；泛型 Hash/Eq 与自定义键后置。", "简单、可快速有界测试；编译器符号表只需要 str 键。"),
        ("Q-05", "writeln 在 Windows 也固定写 LF，无 CRLF 翻译；args 不含可执行文件/启动器名；env.exit 立即终止、不清理。", "输出可复现、参数语义在 exe 与未来模式间一致、退出简单明确；若需要平台行尾可另设文本 writer。"),
        ("Q-06", "模块规范名 core.* / std.* 与上述函数名；&、&mut 等仅为规范记号，方法调用是降糖。", "先冻结契约而非语法糖；后续语法规格可为不同表面定义舒适的调用写法，但不得改语义。"),
    ], [1.45, 6.35, 9.2], font_size=8.8, first_col_color=False, first_col_bold=True,
       row_font_colors=[[ACCENT, TEXT, TEXT] for _ in range(6)], caption="供 Aster 审阅的六项默认（Q-01～Q-06）")
    add_h2(doc, "8.1　本稿自检（文档层面）")
    add_table(doc, ["检查", "结果"], [
        ("规范目录", f"{counts['modules']} 个模块、{counts['total']} 个候选函数（A {counts['A']} / B {counts['B']}）；编号、规范名唯一。"),
        ("结构完整", "每行都有规范签名、契约与档位；每模块有职责、OS 边界与读表说明；正/边/负/关系验收与 DoD 已列。"),
        ("可追溯", "由生成器从同一规范数据装配 Word；随机重排后的自检与 python-docx 重新打开计数留档。"),
        ("实现状态", "未实现、未做性能测试、未过 G1。X0 原有借宿主原型测试不属于本稿实现。"),
    ], [2.9, 14.1], font_size=9.0, first_col_color=True, first_col_bold=True)
    add_spacer(doc, 8)
    add_callout(doc, None, [
        "先把第一套能自举的标准函数写实，再向底层与 AI 两侧生长。",
    ], fill=GOLD_LIGHT, accent=GOLD, size=13.3, title_color=GOLD)
    add_para(doc, "Aster-ded（Aster）　第一署名 · 理论开发者 / 项目发起人", size=10.2, color=NAVY, bold=True, before=5, after=1)
    add_para(doc, "DSH Agent　第二署名 · 代码开发支持", size=9.5, color=MUTED, after=12)
    add_para(doc, "Aster 开源计划 · X 项目　|　2026-12-15　|　" + DOC_ID, size=8.8, color=MUTED, after=0)


def validate_catalog():
    seen_ids = set()
    seen_names = set()
    seen_sigs = set()
    total = a_count = b_count = 0
    for m in MODULES:
        if m["layer"] not in ("core", "std"):
            raise ValueError(f"bad layer: {m['layer']}")
        for suffix, sig, desc, tier in m["funcs"]:
            if tier not in ("A", "B"):
                raise ValueError(f"bad tier {tier}")
            key = f"{m['prefix']}-{suffix}"
            if key in seen_ids:
                raise ValueError(f"duplicate id {key}")
            seen_ids.add(key)
            name = sig.split("(")[0].split("<")[0]
            if not name.startswith(m["name"] + "."):
                raise ValueError(f"bad canonical name: {name} in {m['name']}")
            if name in seen_names:
                raise ValueError(f"duplicate name: {name}")
            seen_names.add(name)
            if sig in seen_sigs:
                raise ValueError(f"duplicate sig: {sig}")
            seen_sigs.add(sig)
            if not desc.strip():
                raise ValueError(f"empty contract: {key}")
            total += 1
            if tier == "A":
                a_count += 1
            else:
                b_count += 1
        if len(m["funcs"]) != len(set(f[0] for f in m["funcs"])):
            raise ValueError("duplicate suffix")
    core_modules = sum(1 for m in MODULES if m["layer"] == "core")
    std_modules = len(MODULES) - core_modules
    return {
        "modules": len(MODULES),
        "core_modules": core_modules,
        "std_modules": std_modules,
        "total": total,
        "A": a_count,
        "B": b_count,
    }


def _output_has_aster_addendum() -> bool:
    """检测现有 Word 是否含 Aster 2026-12-15 亲手加页的定义。

    本生成器只认识旧的 69 函数草案，尚不能重建 Aster 的增补页；如果直接
    覆盖会静默丢失第一手定义。因此在真正编辑文档前发现标记就拒绝写入。
    """
    if not OUT.exists():
        return False
    return has_aster_addendum(OUT)


def build_document():
    if _output_has_aster_addendum():
        raise RuntimeError(
            "拒绝覆盖：当前 Word 含 Aster 手工加页的 astdio.xh 定义，"
            "而本生成器尚未合并这些增补。请先更新内容源/生成器并跑回归，"
            "不得直接重跑生成器覆盖用户原文。"
        )
    counts = validate_catalog()
    doc = Document()
    setup_styles(doc)
    setup_page(doc)
    props = doc.core_properties
    props.title = "X 编程语言 · 原始标准库与原始函数定义"
    props.subject = f"{DOC_ID} / X1 规格草案 v0.1-draft"
    props.author = "Aster-ded（Aster）；DSH Agent（代码开发支持）"
    props.last_modified_by = "DSH Agent"
    props.keywords = "X 编程语言, 原始标准库, 原始函数, X1, 规格草案, Aster"
    props.comments = "设计草案，不是实现；A-01～A-05 已于 2026-12-15 13:41 获 Aster 批准。"
    props.category = "X1 Specification Draft"
    props.revision = 1

    build_cover(doc)
    build_front_matter(doc, counts)
    build_contents(doc)
    build_summary(doc, counts)
    chapter_1(doc, counts)
    chapter_2(doc, counts)
    chapter_3(doc, counts)
    chapter_4(doc, counts)
    chapter_5(doc, counts)
    chapter_6(doc, counts)
    chapter_7(doc, counts)
    chapter_8(doc, counts)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    doc.save(OUT)
    print(f"WROTE {OUT}")
    print(
        f"MODULES={counts['modules']} (core={counts['core_modules']}, std={counts['std_modules']}) "
        f"FUNCTIONS={counts['total']} A={counts['A']} B={counts['B']} TABLES={TABLE_COUNTER}"
    )


if __name__ == "__main__":
    build_document()
