# -*- coding: utf-8 -*-
"""图 15–18：三张顺序图与 Agent 状态图。"""
from svglib import (BLUE, BLUE_L, DARK, GREEN, GREEN_L, GREY, GREY_L, LINE, ORANGE, ORANGE_L,
                    RED, RED_L, arrow, box, line, rect, svg, text, title)


def seq(w, h, parts, msgs, note=None, title_text=""):
    """顺序图：parts=[(cx, label)]，msgs=[(i, j, y, label, dashed, kind)]"""
    b = []
    if title_text:
        b.append(title(w / 2, 24, title_text, 14))
    top = 46
    for cx, label in parts:
        bw = max(96, len(label) * 11 + 14)
        b.append(box(cx - bw / 2, top, bw, 38, [label], "#f7f9ff", BLUE, 6, 11, 16, True))
        b.append(line([(cx, top + 38), (cx, h - 34)], "#9fb0c6", 1.1, "6 5"))
    for (i, j, y, label, dashed, kind) in msgs:
        x1, x2 = parts[i][0], parts[j][0]
        if i == j:
            b.append(line([(x1, y), (x1 + 46, y), (x1 + 46, y + 18), (x1 + 6, y + 18)], BLUE, 1.3))
            b.append(arrow([(x1 + 6, y + 18), (x1 + 2, y + 18)], "", BLUE))
            b.append(text(x1 + 54, y + 4, label, size=10, anchor="start", fill=GREY))
            continue
        color = {"ret": GREY, "db": ORANGE, "ext": GREEN}.get(kind, BLUE)
        marker = "ahg" if kind in ("ret", "db") else "ah"
        b.append(arrow([(x1, y), (x2, y)], "", marker, color, "6 4" if (dashed or kind == "ret") else None))
        b.append(text((x1 + x2) / 2, y - 6, label, size=10, fill=DARK))
    if note:
        b.append(box(40, h - 88, w - 80, 46, note, "#fffdf5", ORANGE, 6, 10.5, 18, color="#6b4a00"))
    return svg(w, h, "".join(b))


# ---------------------------------------------------------------- 图 15 政策问答
def fig_seq_policy():
    parts = [(90, "学生界面"), (280, "Agent 路由"), (470, "Orchestrator"),
             (660, "MCPAdapter"), (830, "search_policy"), (990, "数据库"), (1130, "DeepSeek")]
    msgs = [
        (0, 1, 110, "POST /sessions/{id}/messages {content}", False, "call"),
        (1, 2, 140, "handle(text, user)", False, "call"),
        (2, 2, 176, "classify(text) → policy_qa", False, "self"),
        (2, 3, 218, "call('search_policy', {query, top_k=3})", False, "call"),
        (3, 4, 248, "invoke tool", False, "call"),
        (4, 3, 286, "{results:[条款…], doc}", True, "ret"),
        (3, 5, 320, "insert tool_call_logs(tool, args, ms, ok)", False, "db"),
        (3, 2, 356, "ToolResult{ok=True, data}", True, "ret"),
        (2, 6, 396, "polish(草稿)（可选）", False, "ext"),
        (6, 2, 428, "润色后的表达（数字不变）", True, "ret"),
        (2, 5, 462, "insert agent_messages / agent_tasks", False, "db"),
        (2, 1, 498, "AgentReply{reply, tool_calls}", True, "ret"),
        (1, 0, 532, "200 {reply, tool_calls, session_id}", True, "ret"),
        (0, 0, 576, "渲染 Markdown + 工具标签", False, "self"),
    ]
    return seq(1220, 700, parts, msgs,
               "数字、条款与文号全部来自 MCP 工具返回值；大模型只负责把结果说得更清楚，不参与判定。",
               "顺序图 1：政策问答（含 Agent 与 MCP 工具、可选大模型润色）")


# ---------------------------------------------------------------- 图 16 资格自评与复核
def fig_seq_review():
    parts = [(70, "学生界面"), (235, "Orchestrator"), (400, "MCPAdapter"), (560, "资格工具"),
             (720, "数据库"), (890, "老师界面"), (1060, "通知服务")]
    msgs = [
        (0, 1, 110, "提交资格自评请求", False, "call"),
        (1, 4, 142, "select StudentProfile / RuleConfig", False, "db"),
        (1, 1, 178, "校验必填字段（缺失则追问）", False, "self"),
        (1, 2, 220, "call('check_eligibility', args)", False, "call"),
        (2, 3, 250, "逐项判定 11 项条件", False, "call"),
        (3, 2, 288, "{items, conclusion, failed_critical}", True, "ret"),
        (2, 1, 322, "ToolResult", True, "ret"),
        (1, 1, 358, "risk_level_of(结论) → high", False, "self"),
        (1, 4, 398, "insert agent_tasks / tool_call_logs", False, "db"),
        (1, 4, 430, "insert review_tasks(priority=P0)", False, "db"),
        (4, 6, 462, "创建待复核通知", False, "db"),
        (1, 0, 496, "逐项结论 + 「已提交老师复核」", True, "ret"),
        (5, 4, 540, "GET /teacher/reviews?status=pending", False, "call"),
        (5, 4, 576, "POST /reviews/{id}/decision{approved, 结论}", False, "call"),
        (4, 6, 608, "生成复核结果通知", False, "db"),
        (6, 0, 642, "站内通知：复核完成", True, "ret"),
        (0, 0, 684, "学生点「确认已知悉」→ 留痕", False, "self"),
    ]
    return seq(1200, 800, parts, msgs,
               "资格结论不由 Agent 直接定稿：任何 failed_critical 或边缘情况都生成复核任务，老师签署后才对学生生效。",
               "顺序图 2：资格自评 → 人工复核 → 结果通知")


# ---------------------------------------------------------------- 图 17 文件生成与下载
def fig_seq_file():
    parts = [(70, "学生界面"), (240, "Orchestrator"), (410, "MCPAdapter"), (580, "生成工具"),
             (740, "文件系统"), (900, "generated_files"), (1090, "GET /api/files")]
    msgs = [
        (0, 1, 110, "点击「生成资格自评表」", False, "call"),
        (1, 2, 148, "call('generate_eligibility_report', args)", False, "call"),
        (2, 3, 180, "invoke tool", False, "call"),
        (3, 4, 212, "写 xlsx + meta.json", False, "db"),
        (3, 2, 250, "{file_name, download_url}", True, "ret"),
        (2, 4, 292, "读取生成文件（http 模式回源下载）", False, "db"),
        (2, 5, 330, "insert generated_files(owner, tool, size)", False, "db"),
        (2, 1, 366, "改写 download_url=/api/files/{id}", True, "ret"),
        (1, 0, 400, "消息内附件卡片（文件名 + 大小）", True, "ret"),
        (0, 6, 470, "GET /api/files/12  Authorization: Bearer", False, "call"),
        (6, 5, 506, "校验归属与学生角色", False, "db"),
        (6, 0, 548, "200 文件流（Excel / Word）", True, "ret"),
    ]
    return seq(1200, 680, parts, msgs,
               "文件一律先落库再改写为平台鉴权地址：学生只能下载自己的文件，老师与管理员可查看全部，下载行为写入审计日志。",
               "顺序图 3：文件生成、接管与鉴权下载")


# ---------------------------------------------------------------- 图 18 Agent 状态图
def fig_state():
    b = []
    b.append(title(600, 26, "Agent 状态图（感知 — 决策 — 行动循环）", 15))
    b.append(f'<circle cx="70" cy="150" r="12" fill="{DARK}"/>')
    b.append(text(70, 128, "开始", size=11, fill=GREY))

    def st(x, y, w, h, lines, fill, stroke):
        return box(x, y, w, h, lines, fill, stroke, 20, 11, 17)

    b.append(st(130, 120, 170, 56, ["S0 待命", "（等待用户输入）"], GREY_L, GREY))
    b.append(st(370, 120, 190, 56, ["S1 感知输入", "文本/档案/材料/截止时间"], BLUE_L, BLUE))
    b.append(st(640, 120, 170, 56, ["S2 意图识别", "classify(text)"], BLUE_L, BLUE))
    b.append(st(880, 210, 200, 60, ["S3 参数补全", "（缺字段则追问，不猜）"], ORANGE_L, ORANGE))
    b.append(st(880, 330, 200, 60, ["S4 工具执行", "单工具 / 多工具串联"], GREEN_L, GREEN))
    b.append(st(640, 330, 180, 60, ["S5 结果分级", "risk_level_of()"], BLUE_L, BLUE))
    b.append(st(370, 330, 190, 60, ["S6 已答复", "结论 + 依据 + 建议"], "#f7f9ff", BLUE))
    b.append(st(370, 460, 190, 60, ["S7 待人工复核", "ReviewTask(P0/P1)"], ORANGE_L, ORANGE))
    b.append(st(130, 460, 180, 60, ["S8 已复核", "结论回写 + 通知"], GREEN_L, GREEN))
    b.append(st(880, 470, 200, 60, ["S9 降级答复", "工具失败/超时兜底"], RED_L, RED))

    b.append(arrow([(82, 150), (128, 148)], "用户消息", BLUE, lx=104, ly=138, size=10))
    b.append(arrow([(300, 148), (368, 148)], "读取上下文", BLUE, lx=334, ly=138, size=10))
    b.append(arrow([(560, 148), (638, 148)], "文本就绪", BLUE, lx=598, ly=138, size=10))
    b.append(arrow([(810, 148), (930, 200)], "缺参数", ORANGE, lx=930, ly=170, size=10))
    b.append(arrow([(980, 270), (980, 328)], "参数齐全", GREEN, lx=1016, ly=302, size=10))
    b.append(arrow([(880, 360), (822, 360)], "返回结果", GREEN, lx=850, ly=350, size=10))
    b.append(arrow([(640, 360), (562, 360)], "无需人工", BLUE, lx=600, ly=350, size=10))
    b.append(arrow([(730, 390), (465, 458)], "敏感/高风险", ORANGE, lx=610, ly=436, size=10))
    b.append(arrow([(370, 490), (312, 490)], "老师签署", GREEN, lx=340, ly=480, size=10))
    b.append(arrow([(1010, 360), (1050, 360), (1050, 468)], "异常/超时", RED, "ahr", lx=1062, ly=420, size=10))
    b.append(arrow([(880, 500), (820, 500), (820, 390), (824, 372)], "提示补充材料", GREY, "ahg", dash="5 4",
                   lx=760, ly=514, size=10))
    b.append(arrow([(240, 176), (240, 300), (368, 300), (368, 328)], "下一轮对话", BLUE, lx=286, ly=294, size=10))

    b.append(box(60, 580, 1080, 96,
                 ["状态约束：① S4 中任一工具异常 → S9，回复「工具暂不可用，以下为政策条款与人工建议」并记 error，不编造数字；",
                  "② S3 追问最多两轮，仍缺字段则只给通用建议并引导去「我的档案」；",
                  "③ 处于 S7 的任务在老师处理前，学生再次提问不重复建单，只提示「已有复核中」。"],
                 "#ffffff", GREY, 8, 10.5, 24, color="#334c66"))
    return svg(1200, 700, "".join(b))


FIGURES = {
    "fig_seq_policy": fig_seq_policy,
    "fig_seq_review": fig_seq_review,
    "fig_seq_file": fig_seq_file,
    "fig_state": fig_state,
}
