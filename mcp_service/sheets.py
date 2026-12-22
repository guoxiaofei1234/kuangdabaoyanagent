# -*- coding: utf-8 -*-
"""生成 Excel 表格的工作簿构造器（openpyxl）。"""

import re
from datetime import datetime

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

INK = "12263A"
INK2 = "425466"
COPPER = "B87333"
MUTED = "7A8692"
RULE = "D6DDE4"
PANEL = "F4F6F8"
WHITE = "FFFFFF"
RED = "B42318"
GREEN = "1E7B34"
FONT_NAME = "微软雅黑"

_thin = Side(style="thin", color=RULE)
BORDER = Border(left=_thin, right=_thin, top=_thin, bottom=_thin)


def _display_len(text) -> int:
    s = str(text if text is not None else "")
    n = 0
    for ch in s:
        n += 2 if ord(ch) > 127 else 1
    return n


def _sheet_title(title: str) -> str:
    s = re.sub(r"[\[\]:*?/\\]", "_", title or "表格").strip() or "表格"
    return s[:31]


def _autofit(ws, columns, rows, start_row, min_w=10, max_w=46):
    for idx, _ in enumerate(columns, 1):
        best = _display_len(_) + 2
        for r in rows:
            cell = r[idx - 1] if idx - 1 < len(r) else ""
            # 只按最长片段估算：长文本按 24 字符换行
            for seg in str(cell if cell is not None else "").split("\n"):
                best = max(best, min(_display_len(seg), max_w))
        # 若单元格文本超长，宽度封顶，靠自动换行
        width = max(min_w, min(max_w, best + 2))
        ws.column_dimensions[get_column_letter(idx)].width = width


def _estimate_height(row, columns_widths, base=20):
    lines = 1
    for i, v in enumerate(row):
        w = columns_widths[i] if i < len(columns_widths) else 14
        text = str(v if v is not None else "")
        seg_lines = 0
        for seg in text.split("\n"):
            seg_lines += max(1, -(-_display_len(seg) // max(6, w - 1)))
        lines = max(lines, seg_lines)
    return min(120, max(base, lines * 16 + 6))


def write_table(ws, title, columns, rows, subtitle=None, start_row=1):
    """把标题 + 表格写到 ws，返回 (表头行号, 数据结束行号)。"""
    ncol = max(1, len(columns))
    r = start_row
    # 标题
    ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=ncol)
    c = ws.cell(row=r, column=1, value=title)
    c.font = Font(name=FONT_NAME, size=14, bold=True, color=INK)
    c.alignment = Alignment(horizontal="left", vertical="center")
    ws.row_dimensions[r].height = 30
    r += 1
    if subtitle:
        ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=ncol)
        c = ws.cell(row=r, column=1, value=subtitle)
        c.font = Font(name=FONT_NAME, size=9, color=MUTED)
        c.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
        ws.row_dimensions[r].height = 24 if len(str(subtitle)) < 60 else (38 if len(str(subtitle)) < 130 else 52)
        r += 1
    header_row = r
    for j, col in enumerate(columns, 1):
        c = ws.cell(row=r, column=j, value=str(col))
        c.font = Font(name=FONT_NAME, size=11, bold=True, color=WHITE)
        c.fill = PatternFill("solid", fgColor=INK)
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        c.border = BORDER
    ws.row_dimensions[r].height = 26
    r += 1
    # 先算列宽
    widths = []
    for idx, col in enumerate(columns):
        best = _display_len(col) + 2
        for row in rows:
            val = row[idx] if idx < len(row) else ""
            for seg in str(val if val is not None else "").split("\n"):
                best = max(best, min(_display_len(seg), 46))
        widths.append(max(10, min(46, best + 2)))
        ws.column_dimensions[get_column_letter(idx + 1)].width = widths[-1]
    for i, row in enumerate(rows):
        fill = PatternFill("solid", fgColor=PANEL) if i % 2 == 1 else PatternFill("solid", fgColor=WHITE)
        for j in range(ncol):
            val = row[j] if j < len(row) else ""
            c = ws.cell(row=r, column=j + 1, value=val)
            c.font = Font(name=FONT_NAME, size=10, color=INK2)
            c.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
            c.fill = fill
            c.border = BORDER
        ws.row_dimensions[r].height = _estimate_height(row, widths)
        r += 1
    ws.freeze_panes = ws.cell(row=header_row + 1, column=1)
    ws.auto_filter.ref = f"A{header_row}:{get_column_letter(ncol)}{max(header_row, r - 1)}"
    ws.sheet_view.showGridLines = False
    return header_row, r - 1


def build_generic_workbook(title: str, columns: list, rows: list) -> Workbook:
    wb = Workbook()
    ws = wb.active
    ws.title = _sheet_title(title)
    subtitle = f"生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M')}　|　共 {len(rows)} 行数据"
    write_table(ws, title, columns, rows, subtitle=subtitle)
    return wb


def build_eligibility_workbook(result: dict) -> Workbook:
    wb = Workbook()
    ws = wb.active
    ws.title = "资格自评"
    status_map = {"pass": "通过", "fail": "不通过", "warn": "需关注", "unknown": "待确认"}
    rows = []
    for i, it in enumerate(result.get("items", []), 1):
        rows.append([
            i, it.get("item", ""), it.get("requirement", ""), str(it.get("actual", "")),
            status_map.get(it.get("status", ""), it.get("status", "")),
            it.get("basis", ""), it.get("advice", "") or "—",
        ])
    cols = ["序号", "检查项", "政策要求", "实际情况", "判定", "依据条款", "建议"]
    subtitle = (
        f"结论：{result.get('conclusion', '')}　|　"
        f"不通过项：{'、'.join(result.get('failed_critical', [])) or '无'}　|　"
        f"待确认/风险项：{'、'.join(result.get('warnings', []) + result.get('failed_soft', [])) or '无'}\n"
        f"依据：{result.get('basis_doc', '')}　|　生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M')}"
    )
    header_row, last_row = write_table(ws, "中国矿业大学推免资格自评表", cols, rows, subtitle=subtitle)
    # 状态着色
    color_map = {"通过": GREEN, "不通过": RED, "需关注": COPPER, "待确认": MUTED}
    for r in range(header_row + 1, last_row + 1):
        cell = ws.cell(row=r, column=5)
        val = str(cell.value or "")
        if val in color_map:
            cell.font = Font(name=FONT_NAME, size=10, bold=True, color=color_map[val])
        ws.cell(row=r, column=1).alignment = Alignment(horizontal="center", vertical="center")
    # 说明区
    last_row += 2
    ws.merge_cells(start_row=last_row, start_column=1, end_row=last_row, end_column=len(cols))
    c = ws.cell(row=last_row, column=1, value="说明：" + result.get("disclaimer", ""))
    c.font = Font(name=FONT_NAME, size=9, color=MUTED)
    c.alignment = Alignment(wrap_text=True, vertical="center")
    ws.row_dimensions[last_row].height = 28

    # Sheet2：条款依据
    ws2 = wb.create_sheet("条款依据")
    from data import POLICY_DOC, POLICY_CLAUSES
    cols2 = ["条款编号", "条目标题", "条款原文"]
    rows2 = [[c0["id"], c0["title"], c0["text"]] for c0 in POLICY_CLAUSES]
    write_table(ws2, "政策条款库", cols2, rows2, subtitle=f"来源：{POLICY_DOC}")
    return wb


def build_material_workbook(result: dict) -> Workbook:
    wb = Workbook()
    ws = wb.active
    ws.title = "材料清单"
    have_names = {h["name"] for h in result.get("have", [])}
    # 还原完整顺序
    from data import CHECKLIST
    rows = []
    for i, item in enumerate(CHECKLIST, 1):
        status = "已有" if item["name"] in have_names else "待准备"
        rows.append([
            i, item["priority"], item["name"], item["group"], status,
            "□" if status == "待准备" else "√", item["note"],
        ])
    cols = ["序号", "优先级", "材料名称", "类别", "状态", "完成勾选", "办理说明"]
    p0_left = [m["name"] for m in result.get("missing", {}).get("P0", [])]
    subtitle = (
        f"申报类型：{result.get('category', '普通推免')}　|　已有 {result.get('have_count', 0)} / {result.get('total', 0)} 项　|　"
        f"P0 待办：{'、'.join(p0_left) or '无'}\n"
        f"生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M')}"
    )
    header_row, last_row = write_table(ws, "推免材料准备清单", cols, rows, subtitle=subtitle)
    prio_color = {"P0": RED, "P1": COPPER, "P2": MUTED}
    for r in range(header_row + 1, last_row + 1):
        pcell = ws.cell(row=r, column=2)
        pv = str(pcell.value or "")
        if pv in prio_color:
            pcell.font = Font(name=FONT_NAME, size=10, bold=True, color=prio_color[pv])
        pcell.alignment = Alignment(horizontal="center", vertical="center")
        scell = ws.cell(row=r, column=5)
        if str(scell.value) == "已有":
            scell.font = Font(name=FONT_NAME, size=10, bold=True, color=GREEN)
        else:
            scell.font = Font(name=FONT_NAME, size=10, bold=True, color=COPPER)
        ws.cell(row=r, column=6).alignment = Alignment(horizontal="center", vertical="center")
        ws.cell(row=r, column=1).alignment = Alignment(horizontal="center", vertical="center")
    last_row += 2
    ws.merge_cells(start_row=last_row, start_column=1, end_row=last_row, end_column=len(cols))
    c = ws.cell(row=last_row, column=1, value="说明：" + result.get("disclaimer", "") + (result.get("special_note") or ""))
    c.font = Font(name=FONT_NAME, size=9, color=MUTED)
    c.alignment = Alignment(wrap_text=True, vertical="center")
    ws.row_dimensions[last_row].height = 30
    return wb


def build_interview_workbook(result: dict) -> Workbook:
    wb = Workbook()
    ws = wb.active
    ws.title = "面试题练习"
    rows = []
    for i, q in enumerate(result.get("questions", []), 1):
        rows.append([i, q["category"], q["question"], q["hint"], "", "", ""])
    cols = ["序号", "类别", "题目", "答题提示", "我的回答要点", "自评（1-5）", "复习备注"]
    subtitle = f"类别：{result.get('category', '全部')}　|　共 {len(rows)} 题　|　生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M')}"
    header_row, last_row = write_table(ws, "推免面试题练习表", cols, rows, subtitle=subtitle)
    for r in range(header_row + 1, last_row + 1):
        ws.row_dimensions[r].height = max(ws.row_dimensions[r].height or 20, 44)
        ws.cell(row=r, column=1).alignment = Alignment(horizontal="center", vertical="center")
        ws.cell(row=r, column=2).alignment = Alignment(horizontal="center", vertical="center")
        ws.cell(row=r, column=6).alignment = Alignment(horizontal="center", vertical="center")
    ws2 = wb.create_sheet("答题方法")
    tips = [
        ["STAR 法则", "情境(Situation) → 任务(Task) → 行动(Action) → 结果(Result)", "讲项目、竞赛、团队合作题时使用，重点说清“我做了什么”和量化结果"],
        ["1 分钟自我介绍", "姓名专业 + 成绩排名 + 1 个代表成果 + 推免意向", "控制在 50-60 秒，提前背熟"],
        ["压力题", "先接住情绪，再给证据", "不辩解、不贬低他人，承认差距并说明改进"],
        ["不会的问题", "诚实说明 + 给出思路", "“这块我了解不深，我的理解是……后续我会……”"],
    ]
    write_table(ws2, "面试答题方法", ["方法", "要点", "使用场景"], tips)
    return wb


def build_tracker_workbook() -> Workbook:
    wb = Workbook()
    ws = wb.active
    ws.title = "申请追踪"
    cols = [
        "序号", "院校", "学院", "专业/方向", "院校层次",
        "夏令营报名截止", "夏令营结果", "预推免报名截止", "预推免结果",
        "推免系统状态", "意向导师", "联系记录", "材料状态", "备注",
    ]
    rows = [[i] + [""] * (len(cols) - 1) for i in range(1, 9)]
    subtitle = f"填写说明：每投递一个院校/方向填一行；结果列可下拉选择　|　生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M')}"
    header_row, last_row = write_table(ws, "推免院校申请追踪表", cols, rows, subtitle=subtitle)
    for r in range(header_row + 1, last_row + 1):
        ws.row_dimensions[r].height = 26
        ws.cell(row=r, column=1).alignment = Alignment(horizontal="center", vertical="center")
    # 下拉选项
    dvs = [
        ("E", '"985,211,双一流,普通本科,科研院所,其他"'),
        ("G", '"未申请,已投递,已入营,已获优营,未通过,放弃"'),
        ("I", '"未申请,已投递,已面试,已通过,未通过,放弃"'),
        ("J", '"未填报,已填报,已发复试通知,已待录取,已拒绝"'),
        ("M", '"未准备,准备中,已齐全,已寄出"'),
    ]
    for col, formula in dvs:
        dv = DataValidation(type="list", formula1=formula, allow_blank=True, showDropDown=False)
        ws.add_data_validation(dv)
        dv.add(f"{col}{header_row + 1}:{col}{last_row}")

    ws2 = wb.create_sheet("推免时间线")
    cols2 = ["阶段", "时间（参考）", "要做的事", "状态"]
    rows2 = [
        ["准备阶段", "大三下学期 3–5 月", "核对绩点/排名/挂科/公选课学分；准备成绩单、排名证明、英语证明；打磨个人陈述与简历", "未开始"],
        ["夏令营", "5–7 月投递，6–7 月入营", "筛选目标院校，按各校清单投递材料，参加夏令营考核并记录优营结果", "未开始"],
        ["预推免", "8–9 月", "补充投递预推免，参加笔试/面试；同步关注学院推免资格审核与公示", "未开始"],
        ["推免服务系统", "9 月下旬–10 月", "填报志愿、接收复试通知与待录取通知，注意确认时限", "未开始"],
        ["收尾", "10 月", "确认待录取，按要求提交纸质材料，完成本科阶段学业", "未开始"],
    ]
    header2, last2 = write_table(ws2, "推免关键时间线", cols2, rows2, subtitle="时间仅供参考，以学院和研招网当年通知为准")
    dv2 = DataValidation(type="list", formula1='"未开始,进行中,已完成"', allow_blank=True, showDropDown=False)
    ws2.add_data_validation(dv2)
    dv2.add(f"D{header2 + 1}:D{last2}")
    for r in range(header2 + 1, last2 + 1):
        ws2.row_dimensions[r].height = max(ws2.row_dimensions[r].height or 20, 34)
    return wb