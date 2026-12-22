# -*- coding: utf-8 -*-
"""生成 Word 文档（python-docx）：个人陈述初稿、通用结构化文本导出。"""

import io
from datetime import datetime

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

HEI = "黑体"
SONG = "宋体"
LATIN = "Times New Roman"
GRAY = RGBColor(0x7A, 0x86, 0x92)


def _new_document():
    doc = Document()
    sec = doc.sections[0]
    sec.top_margin = Cm(2.4)
    sec.bottom_margin = Cm(2.4)
    sec.left_margin = Cm(2.8)
    sec.right_margin = Cm(2.8)
    normal = doc.styles["Normal"]
    normal.font.name = LATIN
    normal.font.size = Pt(12)
    normal.element.rPr.rFonts.set(qn("w:eastAsia"), SONG)
    # 页脚提示
    fp = sec.footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = fp.add_run("本文件由「矿大保研综合助手」生成初稿，请结合个人实际情况修改后使用")
    run.font.size = Pt(8.5)
    run.font.color.rgb = GRAY
    run.font.name = LATIN
    run._element.get_or_add_rPr().get_or_add_rFonts().set(qn("w:eastAsia"), SONG)
    return doc


def _styled_run(paragraph, text, size=12, bold=False, cn_font=SONG, color=None):
    run = paragraph.add_run(text)
    run.font.name = LATIN
    run.font.size = Pt(size)
    run.bold = bold
    if color is not None:
        run.font.color.rgb = color
    rPr = run._element.get_or_add_rPr()
    rPr.get_or_add_rFonts().set(qn("w:eastAsia"), cn_font)
    return run


def _title(doc, text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(6)
    _styled_run(p, text, size=18, bold=True, cn_font=HEI)


def _subtitle(doc, text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(14)
    _styled_run(p, text, size=10.5, cn_font=SONG, color=GRAY)


def _heading(doc, text, level=1):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(12 if level == 1 else 8)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.keep_with_next = True
    _styled_run(p, text, size=14 if level == 1 else 12.5, bold=True, cn_font=HEI)


def _body(doc, text, indent=True, align="justify"):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
    if indent:
        pf.first_line_indent = Pt(24)
    pf.space_after = Pt(2)
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY if align == "justify" else (
        WD_ALIGN_PARAGRAPH.RIGHT if align == "right" else WD_ALIGN_PARAGRAPH.LEFT)
    _styled_run(p, text, size=12, cn_font=SONG)
    return p


def build_personal_statement_docx(
    name: str,
    major: str,
    gpa: float,
    rank: str,
    english: str,
    awards: str,
    research: str,
    target_school: str,
    target_major: str,
    practice: str = "",
    grade: str = "2028 届",
    extra: str = "",
) -> tuple:
    """返回 (bytes, tips)。"""
    name_disp = name.strip() if name and name.strip() else "（请填写姓名）"
    major_disp = (major or "软件工程").strip()
    gpa_disp = f"{gpa:.2f}" if gpa else "（请填写）"
    rank_disp = (rank or "（请填写）").strip()
    english_disp = (english or "（请填写）").strip()
    school_disp = (target_school or "贵校").strip()
    major_target = (target_major or "相关专业").strip()
    awards = (awards or "").strip()
    research = (research or "").strip()
    practice = (practice or "").strip()
    extra = (extra or "").strip()

    doc = _new_document()
    _title(doc, "推免研究生个人陈述")
    _subtitle(doc, f"申请人：{name_disp}　｜　专业：{major_disp}　｜　申请方向：{school_disp} {major_target}")

    _body(doc, "尊敬的各位老师：", indent=False, align="left")
    _body(
        doc,
        f"您好！我是{major_disp}专业{grade}本科生{name_disp}，平均学分绩点 {gpa_disp}，专业排名 {rank_disp}，"
        f"英语水平为 {english_disp}。现诚挚申请{school_disp}{major_target}的推荐免试研究生，现将我的情况汇报如下。",
    )

    _heading(doc, "一、学业基础")
    _body(
        doc,
        f"本科期间，我始终把课程学习放在首位，平均学分绩点达到 {gpa_disp}，专业排名 {rank_disp}，英语水平为 {english_disp}。"
        "在打好专业基础的同时，我注重理解知识背后的原理，养成了课前预习、课后整理与主动请教的习惯，为后续科研与工程实践打下了较为扎实的基础。",
    )

    _heading(doc, "二、科研与竞赛经历")
    parts = []
    if research:
        parts.append(research if research.endswith(("。", ".")) else research + "。")
    if awards:
        parts.append(awards if awards.endswith(("。", ".")) else awards + "。")
    if extra:
        parts.append(extra if extra.endswith(("。", ".")) else extra + "。")
    if not parts:
        parts.append("本科阶段我积极参与课程项目与学科竞赛，在团队协作中锻炼了需求分析、方案设计与动手实践能力，也让我更加明确了自己对科研与工程实践的兴趣。")
    _body(doc, "".join(parts))

    _heading(doc, "三、综合素质与实践经历")
    _body(
        doc,
        practice or "学习之余，我积极参与班级与社团事务，在沟通协作、任务拆解和时间管理方面积累了经验。遇到问题时我习惯先查阅资料、独立分析，再与同学和老师讨论，这些经历让我具备了较好的执行力与责任心。",
    )

    _heading(doc, "四、报考动机与研究生规划")
    _body(
        doc,
        f"选择{school_disp}{major_target}，一方面是因为这里在该领域有扎实的学科基础和良好的科研平台，另一方面也与我的专业背景和发展方向相契合。"
        f"如果能有幸进入{major_target}继续深造，我希望在研究生阶段做到：第一年夯实专业基础，尽快融入课题组；第二至三年围绕研究方向认真开展科研训练，争取形成较完整的成果；同时积极参与项目实践与学术交流，不断提升独立思考和解决问题的能力。",
    )

    _heading(doc, "五、结语")
    _body(
        doc,
        "以上是我的个人陈述，恳请各位老师审阅。无论结果如何，我都会保持积极踏实的态度继续努力，不断提升自己。感谢老师在百忙之中阅读我的材料！",
    )

    _body(doc, "此致", indent=True)
    _body(doc, "敬礼！", indent=False, align="left")
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p.paragraph_format.space_before = Pt(18)
    _styled_run(p, f"申请人：{name_disp}", size=12, cn_font=SONG)
    p2 = doc.add_paragraph()
    p2.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    _styled_run(p2, datetime.now().strftime("%Y 年 %m 月 %d 日"), size=12, cn_font=SONG)

    buf = io.BytesIO()
    doc.save(buf)
    tips = [
        "把“科研与竞赛经历”中的项目描述替换为你真实参与的项目名称、个人分工和量化结果",
        "“报考动机”里补充 1–2 位目标导师/课题组的具体方向，体现你做过功课",
        "若目标院校要求字数限制（常见 800–1500 字），可删减“综合素质”一段或合并结语",
        "落款处补上签名与日期后导出 PDF 提交，Word 版方便继续修改",
    ]
    return buf.getvalue(), tips


def build_generic_docx(title: str, paragraphs: list[str], author: str = "") -> bytes:
    doc = _new_document()
    _title(doc, title or "文档")
    if author:
        _subtitle(doc, author)
    for item in paragraphs or []:
        text = str(item).strip()
        if not text:
            continue
        if text.startswith("## "):
            _heading(doc, text[3:].strip(), level=2)
        elif text.startswith("# "):
            _heading(doc, text[2:].strip(), level=1)
        elif text.startswith(("- ", "· ", "* ")):
            _body(doc, "· " + text[2:].strip(), indent=False)
        else:
            _body(doc, text)
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()