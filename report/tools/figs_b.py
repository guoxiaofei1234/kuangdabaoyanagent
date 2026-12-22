# -*- coding: utf-8 -*-
"""图 6–10：ERD、模块结构图（SC）、资格判定流程图、排名测算 N-S 图。"""
from svglib import (BLUE, BLUE_L, DARK, GREEN, GREEN_L, GREY, GREY_L, LINE, ORANGE, ORANGE_L,
                    RED, RED_L, arrow, box, diamond, entity, frame, line, rect, svg, text, title)


# ---------------------------------------------------------------- 图 6 ER 图
def fig_erd():
    b = []
    b.append(title(560, 28, "实体—联系图（ERD，节选核心 13 个实体）", 15))

    E = {
        "users": (60, 60, 210, ["users 用户", "PK id / username", "role / name / college", "password_hash / active"]),
        "profile": (60, 230, 210, ["student_profiles 推免档案", "PK,FK user_id", "gpa / min_course_gpa", "failed_courses / bonus_score"]),
        "material": (60, 400, 210, ["material_items 材料项", "PK id / FK user_id", "name / priority", "status / note"]),
        "app": (60, 570, 210, ["applications 申请", "PK id / FK user_id", "school / deadline", "camp_status / pre_status"]),
        "session": (350, 60, 210, ["agent_sessions 会话", "PK id / FK user_id", "title / updated_at"]),
        "task": (350, 230, 210, ["agent_tasks 任务", "PK id / FK user_id", "type / status / risk_level", "input_json / output_json"]),
        "log": (350, 400, 210, ["tool_call_logs 调用日志", "PK id / FK task_id", "tool / args / ok", "duration_ms / summary"]),
        "file": (650, 230, 210, ["generated_files 生成文件", "PK id / FK user_id", "filename / tool / size", "download_url"]),
        "review": (650, 60, 210, ["review_tasks 复核任务", "PK id / FK task_id", "type / priority / status", "conclusion / comment"]),
        "notif": (650, 400, 210, ["notifications 通知", "PK id / FK user_id", "title / body / read"]),
        "audit": (650, 570, 210, ["audit_logs 审计日志", "PK id / FK user_id", "action / target / detail"]),
        "policy": (950, 60, 210, ["policy_docs 政策文件", "PK id / doc_no / version", "status / effective_date"]),
        "clause": (950, 230, 210, ["policy_clauses 条款", "PK id / FK doc_id", "clause_id / title / text"]),
        "rule": (950, 400, 210, ["rule_configs 规则参数", "PK key", "value / label / group"]),
    }
    for k, (x, y, w, lines) in E.items():
        b.append(entity(x, y, w, 92, *lines))

    def link(points, l1="1", l2="N", label="", dash=None, color=BLUE):
        out = line(points, color, 1.4, dash)
        x1, y1 = points[0]
        x2, y2 = points[-1]
        out += text(x1 + (10 if x1 == x2 else 12), y1 + (16 if y1 == y2 else 16), l1, size=10.5, fill=RED)
        out += text(x2 + (10 if x1 == x2 else -12), y2 - 6, l2, size=10.5, fill=RED)
        if label:
            mx = (x1 + x2) / 2
            my = (y1 + y2) / 2
            out += text(mx, my - 5, label, size=10.5, fill=GREY)
        return out

    b.append(link([(165, 152), (165, 230)], "1", "1", "1:1 拥有"))
    b.append(link([(150, 322), (150, 400)], "1", "N", ""))
    b.append(link([(150, 492), (150, 570)], "1", "N", ""))
    b.append(link([(270, 106), (350, 106)], "1", "N", "发起"))
    b.append(link([(455, 152), (455, 230)], "1", "N", "产生"))
    b.append(link([(455, 322), (455, 400)], "1", "N", "记录"))
    b.append(link([(560, 276), (650, 276)], "1", "N", "交付"))
    b.append(link([(560, 250), (650, 106)], "1", "N", "触发"))
    b.append(link([(755, 152), (755, 400)], "1", "N", "通知"))
    b.append(link([(560, 300), (560, 560), (650, 616)], "1", "N", "留痕"))
    b.append(link([(755, 322), (950, 322)], "1", "N", "依据"))
    b.append(link([(950, 152), (950, 230)], "1", "N", "包含"))

    b.append(rect(920, 520, 250, 150, "#ffffff", LINE, 8, 1.2))
    b.append(text(1045, 544, "其余字典/配置实体", size=12, bold=True))
    for i, s in enumerate(["announcements 公告", "school_infos 院校信息", "policy_notes 政策解读",
                           "settings 系统设置", "users.role ∈ {student, teacher, admin}"]):
        b.append(text(936, 568 + i * 19, "· " + s, size=10.5, anchor="start", fill=GREY))

    b.append(text(60, 700, "说明：所有 1:N 关系均带 ON DELETE CASCADE（会话→消息、政策→条款）；"
                           "敏感结论通过 review_tasks 与 audit_logs 双表留痕。", size=11, anchor="start", fill=GREY))
    return svg(1210, 720, "".join(b))


# ---------------------------------------------------------------- 图 7 模块结构图
def fig_sc():
    b = []
    b.append(title(660, 28, "模块结构图（SC）：由 0 层 DFD 映射", 15))
    b.append(box(555, 50, 210, 46, [("升学指导与推免服务平台", {"bold": True, "size": 13})], BLUE_L, BLUE, 8))

    groups = [
        ("表现层模块", 60, ["门户页面渲染", "学生工作台视图", "老师复核视图", "管理后台视图"], "页面/JSON"),
        ("接口层模块", 300, ["认证接口", "学生接口", "老师接口", "管理接口"], "令牌/角色"),
        ("Agent 编排模块", 540, ["意图识别", "参数校验", "工具串联", "复核策略"], "tool+args"),
        ("工具适配模块", 780, ["local 调用", "http 调用", "文件接管", "调用日志"], "tool_result"),
        ("数据与审计模块", 1020, ["模型映射", "规则参数", "审计与通知", "备份"], ""),
    ]
    for name, x, leaves, param in groups:
        color = GREEN if "Agent" in name else BLUE
        fill = GREEN_L if "Agent" in name else BLUE_L
        b.append(box(x, 160, 200, 44, [name], fill, color, 8, 12, 19, True))
        b.append(arrow([(660, 96), (660, 120), (x + 100, 120), (x + 100, 158)], ""))
        for j, leaf in enumerate(leaves):
            lx = x + (j % 2) * 100
            ly = 250 + (j // 2) * 78
            b.append(box(lx, ly, 96, 40, leaf, "#ffffff", GREY, 6, 10))
            b.append(arrow([(x + 100, 204), (x + 100, 226), (lx + 48, 226), (lx + 48, ly - 2)], ""))

    b.append(text(660, 434, "模块间只传递数据参数，不共享全局状态（数据耦合）；Agent 模块对工具模块只依赖 IToolClient 接口（接口耦合）。",
                  size=11, fill=GREY))
    b.append(rect(60, 456, 1160, 108, "#ffffff", LINE, 8, 1.1))
    b.append(text(76, 478, "模块说明（节选）", size=12, anchor="start", bold=True))
    rows = [
        ("意图识别", "输入：用户自然语言 + 档案；输出：intent 标签；内部数据：正则规则表；接口：classify(text)"),
        ("工具串联", "输入：intent + 参数；输出：工具调用结果列表；内部数据：工具路由表；接口：AgentContext.call(tool, args)"),
        ("复核策略", "输入：风险等级 + 结论类型；输出：ReviewTask；内部数据：敏感类型集合；接口：maybe_create_review()"),
        ("文件接管", "输入：工具返回 download_url；输出：平台鉴权下载地址；内部：generated_files；接口：takeover()"),
    ]
    for i, (m, d) in enumerate(rows):
        y = 500 + i * 17
        b.append(text(76, y, f"· {m}：{d}", size=10.5, anchor="start", fill="#334c66"))
    return svg(1280, 580, "".join(b))


# ---------------------------------------------------------------- 图 8 资格判定流程图
def fig_flow_eligibility():
    b = []
    b.append(title(430, 28, "资格判定与复核生成程序流程图", 14.5))
    cx = 430

    def n(y, h, lines, fill=BLUE_L, stroke=BLUE, rx=10):
        return box(cx - 130, y, 260, h, lines, fill, stroke, rx, 11.5, 18)

    def side(cxs, y, w, h, lines, fill, stroke):
        return box(cxs - w / 2, y, w, h, lines, fill, stroke, 10, 11, 17)

    b.append(box(cx - 55, 46, 110, 34, "开始", GREEN_L, GREEN, 17, 12, 18, True))
    b.append(n(104, 40, ["读取 StudentProfile 与 RuleConfig"]))
    b.append(n(170, 40, ["校验必填字段（绩点/单科/公选/测评/英语）"]))
    b.append(diamond(cx, 262, 190, 62, ["字段齐全？"]))
    b.append(n(356, 40, ["装配 11 项判定参数"]))
    b.append(n(424, 40, ["调用 check_eligibility（MCP 工具）"]))
    b.append(diamond(cx, 522, 220, 66, ["关键项全部达标？"]))
    b.append(diamond(cx, 700, 220, 66, ["敏感结论或边缘情况？"]))
    b.append(box(cx - 55, 890, 110, 34, "结束", GREEN_L, GREEN, 17, 12, 18, True))

    # 三分支结论与动作
    b.append(side(150, 620, 230, 62, ["结论：暂不符合基本条件", "failed_critical → 风险 high"], RED_L, RED))
    b.append(side(cx, 620, 250, 62, ["结论：符合基本条件", "warning / 外语软性失败"], GREEN_L, GREEN))
    b.append(side(150, 790, 230, 56, ["创建 ReviewTask", "P0/P1 并通知老师"], ORANGE_L, ORANGE))
    b.append(side(cx, 790, 250, 56, ["直接返回结论与政策依据"], BLUE_L, BLUE))
    b.append(box(40, 300, 200, 56, ["返回缺失字段清单", "不猜数据，先追问"], ORANGE_L, ORANGE, 10, 10.5, 17))

    # 主干
    b.append(arrow([(cx, 80), (cx, 102)]))
    b.append(arrow([(cx, 144), (cx, 168)]))
    b.append(arrow([(cx, 210), (cx, 229)]))
    b.append(arrow([(cx, 295), (cx, 354)], "是"))
    b.append(arrow([(cx, 396), (cx, 422)]))
    b.append(arrow([(cx, 464), (cx, 489)]))
    b.append(arrow([(cx, 555), (cx, 617)], "是", GREEN, lx=cx + 24, ly=590))
    b.append(arrow([(cx, 667), (cx, 700)]))
    b.append(arrow([(cx, 733), (cx, 788)], "否", GREY, "ahg", lx=cx + 24, ly=762))

    # 字段缺失分支
    b.append(arrow([(cx - 95, 262), (240, 262), (240, 300)], "否", ORANGE, lx=310, ly=254))
    b.append(arrow([(240, 328), (600, 328), (600, 930), (430, 930), (430, 926)], "", GREY, "ahg", dash="5 4"))

    # 关键项不达标 / 达标
    b.append(arrow([(cx - 110, 522), (150, 522), (150, 618)], "否", RED, "ahr", lx=196, ly=514))

    # 结论汇合到敏感判断
    b.append(arrow([(150, 682), (150, 700), (cx - 112, 700)]))
    b.append(arrow([(cx, 682), (cx, 700)]))
    b.append(arrow([(cx - 110, 700), (150, 700), (150, 788)], "是", ORANGE, lx=196, ly=692))

    # 两个动作汇合到结束
    b.append(arrow([(150, 846), (150, 890), (373, 890)], "", GREY, "ahg"))
    b.append(arrow([(cx, 846), (cx, 888)]))

    b.append(text(700, 300, "规则口径：绩点 ≥3.00、单科 ≥1.00、挂科 ≤2、", size=10.5, anchor="start", fill=GREY))
    b.append(text(700, 318, "公选 ≥10、测评 ≤60%、外语 425；外语不达标", size=10.5, anchor="start", fill=GREY))
    b.append(text(700, 336, "列为软性失败，不直接否决资格。", size=10.5, anchor="start", fill=GREY))
    b.append(text(700, 760, "复核任务写入 review_tasks，", size=10.5, anchor="start", fill=GREY))
    b.append(text(700, 778, "学生在「复核与通知」查看结论。", size=10.5, anchor="start", fill=GREY))
    return svg(880, 950, "".join(b))


# ---------------------------------------------------------------- 图 9 排名测算 N-S 图
def fig_ns_rank():
    b = []
    b.append(title(480, 28, "排名测算（calc_recommend_rank）N-S 图", 14.5))
    x, w = 140, 620

    def band(y, h, label, fill="#ffffff", stroke=GREY, size=11.5):
        return box(x, y, w, h, label, fill, stroke, 6, size, 18)

    b.append(band(50, 40, "输入：students[]、slots、gpa_weight、bonus_weight"))
    b.append(band(98, 46, ["归一化权重：nw = 权重 / (gpa_weight + bonus_weight)"]))
    b.append(band(152, 60, ["逐条校验：0 ≤ gpa ≤ 5，0 ≤ bonus ≤ 5", "不合格项放入 invalid[]，不参与排名"]))
    b.append(box(x, 220, w, 40, ["所有记录均无效？"], ORANGE_L, ORANGE, 6, 11.5))
    b.append(box(x, 268, w, 36, ["是：返回 error + invalid 明细"], RED_L, RED, 6, 10.5))
    b.append(box(x, 312, w, 78, ["否：计算综合分", "composite = gpa × nw_gpa + bonus × nw_bonus",
                                 "并按 composite、gpa、name 三级排序"], BLUE_L, BLUE, 6, 11.5))
    b.append(rect(x, 398, w, 150, "#ffffff", GREY, 6, 1.3))
    b.append(text(x + w / 2, 418, "若 slots > 0：遍历排名（循环）", size=11.5, bold=True))
    b.append(text(x + 14, 442, "rank ≤ slots：状态「预计入围」，cutoff = 第 slots 名综合分", size=10.5, anchor="start", fill="#334c66"))
    b.append(text(x + 14, 464, "slots < rank ≤ slots+2：状态「擦边候补」，计算差值与所需加分", size=10.5, anchor="start", fill="#334c66"))
    b.append(rect(x + 14, 476, w - 28, 60, "#ffffff", ORANGE, 4, 1.1))
    b.append(text(x + w / 2, 494, "若 bonus_needed = bonus + (cutoff − composite) / nw_bonus ≤ 5", size=10.2))
    b.append(text(x + w / 2, 514, "则 feasible = true，输出「提到 X 分可追平」；否则提示难度大", size=10.2))
    b.append(text(x + 14, 570, "rank > slots+2：状态「竞争激烈」，仅给出差距", size=10.5, anchor="start", fill="#334c66"))
    b.append(band(584, 60, ["输出：model（权重/名额/入围线）、ranking[]、", "borderline_analysis[]、tips、disclaimer"]))
    b.append(band(654, 36, "返回 JSON（含 error / invalid 兜底）"))

    b.append(text(770, 250, "复杂度：", size=11, anchor="start", bold=True, fill=GREY))
    b.append(text(770, 272, "校验 O(n)", size=11, anchor="start", fill=GREY))
    b.append(text(770, 292, "排序 O(n log n)", size=11, anchor="start", fill=GREY))
    b.append(text(770, 312, "擦边分析 O(slots)", size=11, anchor="start", fill=GREY))
    b.append(text(770, 332, "空间 O(n)", size=11, anchor="start", fill=GREY))
    return svg(940, 700, "".join(b))


FIGURES = {
    "fig_erd": fig_erd,
    "fig_sc": fig_sc,
    "fig_flow_eligibility": fig_flow_eligibility,
    "fig_ns_rank": fig_ns_rank,
}
