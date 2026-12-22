# -*- coding: utf-8 -*-
"""图 1–5：过程模型、顶层 DFD、0 层 DFD、1 层子图（Agent 编排、资格判定）。"""
from svglib import (BLUE, BLUE_L, DARK, GREEN, GREEN_L, GREY, GREY_L, LINE, ORANGE, ORANGE_L,
                    RED, arrow, box, circle_proc, entity, legend, rect, store, svg, text, title)


# ---------------------------------------------------------------- 图 1 过程模型
def fig_process():
    b = []
    b.append(title(560, 30, "增量模型 + 原型验证：四个增量与两次原型迭代", 15))
    b.append(rect(40, 56, 1020, 92, GREY_L, LINE, 10))
    b.append(text(70, 82, "需求基线", size=12.5, anchor="start", bold=True))
    b.append(text(70, 106, "推免办法 / 三类角色诉求 / 15 个 MCP 工具能力", size=11.5, anchor="start", fill=GREY))

    steps = [
        ("增量 1\n平台骨架与门户", "FastAPI 骨架、登录鉴权、\n门户首页、静态前端", 90),
        ("增量 2\n学生工作台", "档案、智能问答、资格自评、\n排名、材料、成绩单", 330),
        ("增量 3\n老师复核闭环", "复核队列、结论回写、\n通知、汇总导出", 570),
        ("增量 4\n管理配置与运维", "规则参数、MCP 配置、\n审计、备份", 810),
    ]
    for i, (name, desc, x) in enumerate(steps):
        n, t = name.split("\n")
        b.append(box(x, 176, 160, 96, [(n, {"bold": True, "size": 12}),
                                       (t, {"size": 10.5, "fill": GREY})], "#ffffff", BLUE, 8, 12, 20))
        b.append(box(x, 292, 160, 62, desc.split("\n"), ORANGE_L, ORANGE, 8, 10.5, 17))
        b.append(arrow([(x + 80, 272), (x + 80, 290)]))
        if i < 3:
            b.append(arrow([(x + 160, 224), (x + 240, 224)], "可运行版本", GREEN))
            b.append(arrow([(x + 240, 250), (x + 160, 250)], "反馈调整", GREY, "ahg", dash="5 4"))

    # 原型迭代环
    b.append(rect(90, 386, 880, 92, "#ffffff", GREEN, 10, 1.4, "6 4"))
    b.append(text(110, 410, "每个增量内部的原型验证环", size=12, anchor="start", bold=True))
    labels = ["快速原型", "角色试用", "问题清单", "修订设计"]
    for i, lab in enumerate(labels):
        x = 150 + i * 210
        b.append(box(x, 418, 130, 36, lab, GREEN_L, GREEN, 18, 11.5))
        if i < 3:
            b.append(arrow([(x + 130, 436), (x + 210, 436)], ""))
    b.append(arrow([(870, 470), (160, 470)], "", GREEN))
    b.append(text(160, 496, "每次迭代回到设计并补文档", size=11, fill=GREEN, anchor="start"))

    b.append(text(60, 526, "全过程：", size=11.5, anchor="start", bold=True, fill=GREY))
    b.append(text(120, 526, "需求 → 设计 → 编码 → 测试 → 交付；每次增量结束都做回归测试与现场演示。",
                  size=11.5, anchor="start", fill=GREY))
    b.append(text(60, 550, "取舍理由：", size=11.5, anchor="start", bold=True, fill=GREY))
    b.append(text(132, 550, "课程周期内需要可运行演示，增量 + 原型能及早暴露权限与复核流程的风险。",
                  size=11.5, anchor="start", fill=GREY))
    return svg(1100, 570, "".join(b))


# ---------------------------------------------------------------- 图 2 顶层 DFD
def fig_dfd_top():
    b = []
    b.append(title(560, 28, "顶层数据流图（0 层上下文图）", 15))
    b.append(entity(60, 210, 150, 70, "学生/访客", "〔外部实体〕"))
    b.append(entity(470, 40, 170, 70, "升学指导老师", "〔外部实体〕"))
    b.append(entity(470, 390, 170, 70, "系统管理员", "〔外部实体〕"))
    b.append(entity(830, 210, 150, 70, "政策库/院校信息", "〔外部实体〕"))

    b.append(f'<circle cx="545" cy="250" r="86" fill="{BLUE_L}" stroke="{BLUE}" stroke-width="2"/>')
    b.append(text(545, 238, "0", size=18, bold=True))
    b.append(text(545, 262, "升学指导与", size=14, bold=True))
    b.append(text(545, 282, "推免服务平台", size=14, bold=True))

    b.append(arrow([(210, 232), (458, 232)], "档案/问题/材料/成绩单"))
    b.append(arrow([(462, 268), (210, 268)], "判定结论/文件/复核结果"))
    b.append(arrow([(505, 110), (505, 164)], "复核决定", lx=462, ly=142))
    b.append(arrow([(590, 164), (590, 110)], "待复核任务", lx=640, ly=142))
    b.append(arrow([(505, 336), (505, 388)], "规则参数", lx=462, ly=368))
    b.append(arrow([(590, 388), (590, 336)], "审计日志", lx=640, ly=368))
    b.append(arrow([(808, 232), (632, 232)], "政策条款/院校截止时间"))
    b.append(arrow([(632, 268), (808, 268)], "工具调用/检索请求"))

    b.append(text(60, 330, "平台内部：Agent 编排 + 15 个 MCP 工具 + 人工复核", size=10.5, fill=GREY, anchor="start"))
    b.append(legend(60, 380, [("proc", "加工（平台核心）"), ("entity", "外部实体"),
                              ("store", "数据存储（见 0 层图）")]))
    return svg(1030, 490, "".join(b))


# ---------------------------------------------------------------- 图 3 0 层 DFD
def fig_dfd0():
    b = []
    b.append(title(660, 28, "0 层数据流图", 15))
    b.append(entity(30, 210, 120, 62, "学生/访客", ""))
    b.append(entity(30, 330, 120, 62, "升学指导老师", ""))
    b.append(entity(30, 450, 120, 62, "系统管理员", ""))

    b.append(circle_proc(310, 150, 56, "1", "身份与", "权限管理"))
    b.append(circle_proc(310, 300, 56, "2", "学生档案", "管理"))
    b.append(circle_proc(310, 450, 56, "3", "政策库与", "配置管理"))
    b.append(circle_proc(600, 150, 60, "4", "智能问答与", "任务编排"))
    b.append(box(535, 220, 130, 34, "〔Agent〕", GREEN_L, GREEN, 8, 10.5))
    b.append(circle_proc(600, 330, 56, "5", "资格/排名", "计算"))
    b.append(circle_proc(600, 510, 56, "6", "材料与", "风险核对"))
    b.append(circle_proc(880, 240, 56, "7", "人工复核", "与通知"))
    b.append(circle_proc(880, 420, 56, "8", "文件生成", "与下载"))

    b.append(store(455, 60, 150, 34, "D1", "用户表"))
    b.append(store(760, 60, 165, 34, "D3", "政策条款表"))
    b.append(store(455, 600, 150, 34, "D4", "会话/任务表"))
    b.append(store(640, 600, 150, 34, "D5", "工具调用日志"))
    b.append(store(825, 600, 150, 34, "D6", "复核任务表"))
    b.append(store(1010, 300, 130, 34, "D7", "生成文件表"))
    b.append(store(1010, 430, 130, 34, "D8", "审计日志表"))
    b.append(store(255, 600, 160, 34, "D2", "学生档案表"))

    # 数据流
    b.append(arrow([(150, 232), (254, 218)], "账号/口令"))
    b.append(arrow([(258, 172), (150, 200)], "令牌/角色"))
    b.append(arrow([(150, 355), (256, 320)], "复核结论"))
    b.append(arrow([(150, 470), (256, 452)], "规则参数"))
    b.append(arrow([(366, 150), (540, 150)], "身份上下文"))
    b.append(arrow([(366, 292), (545, 170)], "档案"))
    b.append(arrow([(366, 300), (545, 322)], "档案参数"))
    b.append(arrow([(366, 440), (545, 340)], "门槛/名额"))
    b.append(arrow([(656, 150), (824, 228)], "敏感任务"))
    b.append(arrow([(824, 252), (656, 170)], "复核决定"))
    b.append(arrow([(656, 330), (824, 260)], "文件请求"))
    b.append(arrow([(936, 240), (1010, 300)], "复核记录"))
    b.append(arrow([(880, 470), (1010, 430)], "生成/下载"))
    b.append(arrow([(900, 470), (960, 330)], "附件"))
    b.append(arrow([(600, 206), (600, 274)], "工具参数"))
    b.append(arrow([(656, 330), (656, 470)], "材料状态"))
    b.append(arrow([(310, 206), (310, 244)], ""))
    b.append(arrow([(600, 566), (600, 598)], "风险清单"))
    b.append(arrow([(310, 356), (310, 394)], ""))
    b.append(arrow([(880, 296), (880, 364)], "结论"))

    b.append(text(40, 655, "父子平衡说明：0 层图每个数据流都能在顶层图找到对应输入/输出；加工 4 为 Agent 编排，"
                           "其内部串联调用 15 个 MCP 工具。", size=11, fill=GREY, anchor="start"))
    return svg(1160, 672, "".join(b))


# ---------------------------------------------------------------- 图 4 1 层：加工 4
def fig_dfd_agent():
    b = []
    b.append(title(560, 28, "1 层图：加工 4「智能问答与任务编排」（Agent 内部）", 15))
    b.append(f'<rect x="30" y="46" width="1060" height="330" fill="none" stroke="{GREEN}" stroke-width="1.4" stroke-dasharray="6 4" rx="10"/>')
    b.append(text(46, 66, "4 智能问答与任务编排", size=12, anchor="start", fill=GREEN, bold=True))

    b.append(circle_proc(150, 160, 52, "4.1", "意图识别", "与参数校验"))
    b.append(circle_proc(370, 160, 52, "4.2", "工具选择", "与参数装配"))
    b.append(circle_proc(590, 160, 52, "4.3", "调用 MCP", "工具"))
    b.append(circle_proc(810, 160, 52, "4.4", "结论解释", "与文件交付"))
    b.append(circle_proc(980, 280, 52, "4.5", "风险分级", "与复核策略"))

    b.append(entity(40, 300, 130, 56, "学生", ""))
    b.append(store(250, 400, 170, 34, "D4", "会话/任务表"))
    b.append(store(470, 400, 190, 34, "D5", "工具调用日志"))
    b.append(store(700, 400, 170, 34, "D6", "复核任务表"))
    b.append(store(900, 400, 180, 34, "D7", "生成文件表"))

    b.append(arrow([(170, 300), (150, 214)], "问题/档案"))
    b.append(arrow([(203, 160), (316, 160)], "intent+params"))
    b.append(arrow([(422, 160), (536, 160)], "tool+args"))
    b.append(arrow([(642, 160), (756, 160)], "tool_result"))
    b.append(arrow([(836, 212), (952, 236)], "risk_level"))
    b.append(arrow([(150, 214), (150, 300)], "追问/结论", GREEN, lx=96, ly=262))
    b.append(arrow([(590, 214), (590, 398)], "调用记录"))
    b.append(arrow([(810, 212), (810, 398)], "文件元数据"))
    b.append(arrow([(980, 332), (980, 398)], "复核任务"))
    b.append(arrow([(590, 396), (590, 340)], "工具返回", GREY, "ahg"))
    b.append(text(46, 448, "说明：4.1 发现缺少维度时先追问（最多两轮），不以默认值代替学生真实数据；"
                            "4.5 判定 risk_level 后决定是否生成复核任务。", size=10.5, anchor="start", fill=GREY))

    b.append(box(30, 456, 1060, 74,
                 ["工具清单（15 个）：search_policy、check_eligibility、calc_weighted_gpa、parse_transcript、"
                  "calc_recommend_rank、material_checklist、",
                  "risk_scan_application、interview_questions、export_table、generate_eligibility_report、"
                  "generate_material_checklist_file、generate_interview_sheet、",
                  "generate_application_tracker、generate_personal_statement_docx、export_docx"],
                 "#ffffff", GREY, 8, 10.5, 20))
    return svg(1120, 550, "".join(b))


# ---------------------------------------------------------------- 图 5 1 层：加工 5
def fig_dfd_check():
    b = []
    b.append(title(520, 28, "1 层图：加工 5「资格/排名计算」（规则与工具层）", 15))
    b.append(f'<rect x="30" y="46" width="980" height="300" fill="none" stroke="{GREEN}" stroke-width="1.4" stroke-dasharray="6 4" rx="10"/>')
    b.append(text(46, 66, "5 资格/排名计算", size=12, anchor="start", fill=GREEN, bold=True))

    b.append(circle_proc(140, 150, 50, "5.1", "读取档案", "与规则参数"))
    b.append(circle_proc(360, 150, 50, "5.2", "规则判定", "check_eligibility"))
    b.append(circle_proc(590, 150, 50, "5.3", "综合分", "排序测算"))
    b.append(circle_proc(820, 150, 50, "5.4", "结论", "与建议生成"))

    b.append(store(60, 300, 170, 34, "D2", "学生档案表"))
    b.append(store(280, 300, 170, 34, "D9", "规则参数表"))
    b.append(store(500, 300, 210, 34, "D3", "政策条款表"))
    b.append(store(760, 300, 170, 34, "D4", "Agent 任务表"))

    b.append(arrow([(145, 300), (140, 202)], "档案"))
    b.append(arrow([(355, 300), (350, 202)], "门槛/权重"))
    b.append(arrow([(200, 150), (306, 150)], "参数"))
    b.append(arrow([(410, 150), (536, 150)], "达标项"))
    b.append(arrow([(640, 150), (766, 150)], "排名"))
    b.append(arrow([(605, 300), (600, 202)], "条款依据"))
    b.append(arrow([(820, 202), (820, 298)], "结论快照"))
    b.append(arrow([(140, 100), (140, 66), (960, 66), (960, 110), (870, 128)],
                   "规则版本变化 → 重算", GREY, "ahg", dash="5 4", lx=560, ly=60))

    b.append(box(30, 372, 980, 96,
                 ["判定要点：① 身份/诚信/绩点/单科/挂科/公选/高数/测评/外语/科研/健康 共 11 项逐条判定；",
                  "② 绩点门槛 3.00、单科 1.00、挂科 ≤2、公选 ≥10、测评 ≤60%、外语 425 均可由规则参数覆盖；",
                  "③ 综合分 = 绩点×学业权重 + 加分×加分权重，权重默认 85/15，可按学院细则调整；",
                  "④ 任一关键项不达标即判定「暂不符合」，外语不达标仅记软性失败并提示替代口径。"],
                 "#ffffff", GREY, 8, 11, 21))
    b.append(text(1100, 404, "→ 结果写入 D4，", size=10.5, anchor="end", fill=GREY))
    b.append(text(1100, 422, "并交加工 7 复核", size=10.5, anchor="end", fill=GREY))
    return svg(1120, 490, "".join(b))
