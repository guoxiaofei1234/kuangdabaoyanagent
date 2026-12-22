# -*- coding: utf-8 -*-
"""DOCX 排版工具：中文正文样式、图题表题、目录域、页码、代码块。"""
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

BODY_FONT = "宋体"
HEAD_FONT = "黑体"
LATIN_FONT = "Times New Roman"
CODE_FONT = "Consolas"
INK = RGBColor(0x1f, 0x1f, 0x1f)
GREY = RGBColor(0x59, 0x59, 0x59)


def _set_run_font(run, name_cn=BODY_FONT, name_en=LATIN_FONT, size=12, bold=False, color=INK):
    run.font.name = name_en
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    rfonts.set(qn("w:eastAsia"), name_cn)
    rfonts.set(qn("w:ascii"), name_en)
    rfonts.set(qn("w:hAnsi"), name_en)


def _shade(cell, hex_color):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_color)
    tc_pr.append(shd)


class Report:
    def __init__(self, fig_dir: Path, shot_dir: Path):
        self.doc = Document()
        self.fig_dir = Path(fig_dir)
        self.shot_dir = Path(shot_dir)
        self.fig_no = {}
        self.tbl_no = {}
        self._setup_styles()
        self._setup_page()

    # ------------------------------------------------------------ 基础设置
    def _setup_page(self):
        for section in self.doc.sections:
            section.page_width = Cm(21.0)
            section.page_height = Cm(29.7)
            section.top_margin = Cm(2.54)
            section.bottom_margin = Cm(2.54)
            section.left_margin = Cm(2.6)
            section.right_margin = Cm(2.6)
            section.header_distance = Cm(1.5)
            section.footer_distance = Cm(1.5)

    def _setup_styles(self):
        normal = self.doc.styles["Normal"]
        normal.font.name = LATIN_FONT
        normal.font.size = Pt(12)
        normal.element.rPr.rFonts.set(qn("w:eastAsia"), BODY_FONT)
        pf = normal.paragraph_format
        pf.line_spacing = 1.5
        pf.space_before = Pt(0)
        pf.space_after = Pt(0)

        specs = {
            "Heading 1": (16, True, 18, 12),
            "Heading 2": (14, True, 12, 8),
            "Heading 3": (12, True, 8, 6),
        }
        for name, (size, bold, before, after) in specs.items():
            st = self.doc.styles[name]
            st.font.name = LATIN_FONT
            st.font.size = Pt(size)
            st.font.bold = bold
            st.font.color.rgb = RGBColor(0, 0, 0)
            st.element.rPr.rFonts.set(qn("w:eastAsia"), HEAD_FONT)
            st.paragraph_format.space_before = Pt(before)
            st.paragraph_format.space_after = Pt(after)
            st.paragraph_format.line_spacing = 1.5
            st.paragraph_format.keep_with_next = True

    # ------------------------------------------------------------ 段落
    def h(self, level, text):
        p = self.doc.add_heading(level=level)
        run = p.add_run(text)
        _set_run_font(run, HEAD_FONT, LATIN_FONT, {1: 16, 2: 14, 3: 12}[level], True)
        return p

    def p(self, text, indent=True, size=12, bold=False, align="justify", color=INK, space_after=0):
        para = self.doc.add_paragraph()
        para.paragraph_format.first_line_indent = Pt(size * 2) if indent else None
        para.paragraph_format.space_after = Pt(space_after)
        para.alignment = {"justify": WD_ALIGN_PARAGRAPH.JUSTIFY, "left": WD_ALIGN_PARAGRAPH.LEFT,
                          "center": WD_ALIGN_PARAGRAPH.CENTER}[align]
        self._rich(para, text, size, bold, color)
        return para

    def _rich(self, para, text, size=12, bold=False, color=INK):
        """支持 **粗体** 与 `等宽` 两种行内标记。"""
        tokens = []
        buf = ""
        i = 0
        while i < len(text):
            if text.startswith("**", i):
                if buf:
                    tokens.append(("n", buf))
                    buf = ""
                end = text.find("**", i + 2)
                if end == -1:
                    buf += text[i:]
                    break
                tokens.append(("b", text[i + 2:end]))
                i = end + 2
            elif text[i] == "`":
                if buf:
                    tokens.append(("n", buf))
                    buf = ""
                end = text.find("`", i + 1)
                if end == -1:
                    buf += text[i:]
                    break
                tokens.append(("c", text[i + 1:end]))
                i = end + 1
            else:
                buf += text[i]
                i += 1
        if buf:
            tokens.append(("n", buf))
        for kind, chunk in tokens:
            run = para.add_run(chunk)
            if kind == "c":
                _set_run_font(run, CODE_FONT, CODE_FONT, size - 1.0, False, RGBColor(0x8b, 0x1a, 0x1a))
            else:
                _set_run_font(run, BODY_FONT, LATIN_FONT, size, bold or kind == "b", color)

    def bullets(self, items, size=12, numbered=False):
        for idx, item in enumerate(items, 1):
            para = self.doc.add_paragraph()
            para.paragraph_format.left_indent = Pt(24)
            para.paragraph_format.first_line_indent = Pt(-12)
            para.paragraph_format.space_after = Pt(2)
            prefix = f"（{idx}）" if numbered else "· "
            run = para.add_run(prefix)
            _set_run_font(run, BODY_FONT, LATIN_FONT, size)
            self._rich(para, item, size)

    def code(self, text, size=9):
        para = self.doc.add_paragraph()
        para.paragraph_format.left_indent = Pt(18)
        para.paragraph_format.line_spacing = 1.05
        para.paragraph_format.space_before = Pt(3)
        para.paragraph_format.space_after = Pt(3)
        run = para.add_run(text)
        _set_run_font(run, CODE_FONT, CODE_FONT, size, False, RGBColor(0x22, 0x33, 0x44))
        ppr = para._p.get_or_add_pPr()
        shd = OxmlElement("w:shd")
        shd.set(qn("w:val"), "clear")
        shd.set(qn("w:color"), "auto")
        shd.set(qn("w:fill"), "F4F6F9")
        ppr.append(shd)
        borders = OxmlElement("w:pBdr")
        for edge in ("top", "left", "bottom", "right"):
            el = OxmlElement(f"w:{edge}")
            el.set(qn("w:val"), "single")
            el.set(qn("w:sz"), "4")
            el.set(qn("w:color"), "D7DEE8")
            borders.append(el)
        ppr.append(borders)

    # ------------------------------------------------------------ 图表
    def figure(self, filename, caption, chapter, width_cm=15.0, shot=False):
        folder = self.shot_dir if shot else self.fig_dir
        path = folder / filename
        if not path.exists():
            raise FileNotFoundError(path)
        para = self.doc.add_paragraph()
        para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        para.paragraph_format.space_before = Pt(6)
        para.paragraph_format.space_after = Pt(2)
        para.add_run().add_picture(str(path), width=Cm(width_cm))
        n = self.fig_no.get(chapter, 0) + 1
        self.fig_no[chapter] = n
        return self._caption(f"图 {chapter}-{n}  {caption}")

    def _caption(self, text):
        para = self.doc.add_paragraph()
        para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        para.paragraph_format.space_after = Pt(10)
        run = para.add_run(text)
        _set_run_font(run, BODY_FONT, LATIN_FONT, 10.5, False, GREY)
        return para

    def table(self, caption, headers, rows, chapter, widths=None, font=9.5, align_center=None):
        n = self.tbl_no.get(chapter, 0) + 1
        self.tbl_no[chapter] = n
        cap = self.doc.add_paragraph()
        cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
        cap.paragraph_format.space_before = Pt(8)
        cap.paragraph_format.space_after = Pt(3)
        cap.paragraph_format.keep_with_next = True
        run = cap.add_run(f"表 {chapter}-{n}  {caption}")
        _set_run_font(run, BODY_FONT, LATIN_FONT, 10.5, False, GREY)

        table = self.doc.add_table(rows=1, cols=len(headers))
        table.style = "Table Grid"
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        table.autofit = True
        # 表头跨页重复
        tr_pr = table.rows[0]._tr.get_or_add_trPr()
        tbl_header = OxmlElement("w:tblHeader")
        tbl_header.set(qn("w:val"), "true")
        tr_pr.append(tbl_header)
        hdr = table.rows[0].cells
        for i, head in enumerate(headers):
            hdr[i].text = ""
            para = hdr[i].paragraphs[0]
            para.alignment = WD_ALIGN_PARAGRAPH.CENTER
            para.paragraph_format.line_spacing = 1.0
            run = para.add_run(str(head))
            _set_run_font(run, BODY_FONT, LATIN_FONT, font, True)
            _shade(hdr[i], "E8EEF7")

        for row in rows:
            cells = table.add_row().cells
            tr_pr = table.rows[-1]._tr.get_or_add_trPr()
            cant_split = OxmlElement("w:cantSplit")
            tr_pr.append(cant_split)
            for i, val in enumerate(row):
                cells[i].text = ""
                para = cells[i].paragraphs[0]
                para.paragraph_format.line_spacing = 1.0
                para.paragraph_format.space_after = Pt(0)
                center = align_center and i in align_center
                para.alignment = WD_ALIGN_PARAGRAPH.CENTER if (center or i == 0 and len(str(val)) <= 6) \
                    else WD_ALIGN_PARAGRAPH.LEFT
                run = para.add_run(str(val))
                _set_run_font(run, BODY_FONT, LATIN_FONT, font)

        if widths:
            for i, w in enumerate(widths):
                for row in table.rows:
                    row.cells[i].width = Cm(w)
        # 表后留白
        spacer = self.doc.add_paragraph()
        spacer.paragraph_format.space_after = Pt(2)
        spacer.paragraph_format.line_spacing = 1.0
        return table

    # ------------------------------------------------------------ 结构件
    def page_break(self):
        self.doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)

    def toc(self, levels="1-3"):
        para = self.doc.add_paragraph()
        run = para.add_run()
        fld_begin = OxmlElement("w:fldChar")
        fld_begin.set(qn("w:fldCharType"), "begin")
        instr = OxmlElement("w:instrText")
        instr.set(qn("xml:space"), "preserve")
        instr.text = f' TOC \\o "{levels}" \\h \\z \\u '
        fld_sep = OxmlElement("w:fldChar")
        fld_sep.set(qn("w:fldCharType"), "separate")
        t = OxmlElement("w:t")
        t.text = "（在 Word 中按 Ctrl+A 后 F9，或右键「更新域」生成目录）"
        fld_end = OxmlElement("w:fldChar")
        fld_end.set(qn("w:fldCharType"), "end")
        for el in (fld_begin, instr, fld_sep, t, fld_end):
            run._r.append(el)
        _set_run_font(run, BODY_FONT, LATIN_FONT, 12)

    def footer_page_number(self):
        section = self.doc.sections[0]
        footer = section.footer
        para = footer.paragraphs[0]
        para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = para.add_run()
        fld_begin = OxmlElement("w:fldChar")
        fld_begin.set(qn("w:fldCharType"), "begin")
        instr = OxmlElement("w:instrText")
        instr.set(qn("xml:space"), "preserve")
        instr.text = " PAGE "
        fld_end = OxmlElement("w:fldChar")
        fld_end.set(qn("w:fldCharType"), "end")
        for el in (fld_begin, instr, fld_end):
            run._r.append(el)
        _set_run_font(run, BODY_FONT, LATIN_FONT, 10.5, False, GREY)

    def save(self, path):
        self.doc.save(str(path))
        return path
