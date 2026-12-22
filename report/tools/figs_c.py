# -*- coding: utf-8 -*-
"""图 10–14：用例图、活动图、领域类图、包图、设计类图。"""
from svglib import (BLUE, BLUE_L, DARK, GREEN, GREEN_L, GREY, GREY_L, LINE, ORANGE, ORANGE_L,
                    RED, RED_L, actor, arrow, box, cls_box, diamond, frame, legend, line, rect,
                    svg, text, title, usecase)


# ---------------------------------------------------------------- 图 10 用例图
def fig_usecase():
    b = []
    b.append(title(620, 28, "系统用例图（含 Agent 参与者与 include / extend / 泛化）", 15))
    b.append(rect(300, 46, 880, 790, "#ffffff", LINE, 12, 1.2))
    b.append(text(740, 68, "矿大升学指导与推免服务平台", size=12, fill=GREY))

    b.append(actor(60, 120, "访客"))
    b.append(actor(60, 340, "学生"))
    b.append(actor(1180, 180, "系统管理员"))
    b.append(actor(1180, 600, "升学指导老师"))
    b.append(actor(720, 782, "Agent（智能执行参与者）"))

    U = {
        "browse": (390, 120, 100, ["浏览政策公告"]),
        "login": (390, 210, 90, ["登录 / 注册"]),
        "profile": (390, 300, 105, ["维护推免档案"]),
        "qa": (390, 390, 95, ["智能问答"]),
        "elig": (390, 480, 95, ["资格自评"]),
        "rank": (390, 570, 95, ["排名测算"]),
        "material": (390, 660, 110, ["材料与风险核对"]),
        "transcript": (390, 750, 105, ["成绩单解析"]),
        "file": (700, 300, 110, ["生成并下载文件"]),
        "tool": (700, 430, 105, ["调用 MCP 工具"]),
        "review": (990, 470, 100, ["人工复核"]),
        "rule": (990, 180, 105, ["配置规则参数"]),
        "note": (990, 300, 105, ["维护政策解读"]),
        "review2": (990, 610, 105, ["资格复核"]),
    }
    for cx, cy, rx, lab in U.values():
        b.append(usecase(cx, cy, rx, 30, lab))

    def assoc(p1, p2):
        return line([p1, p2], "#7f8fa6", 1.2)

    # 参与者关联
    b.append(assoc((82, 120), (290, 120)))
    b.append(assoc((82, 120), (300, 205)))
    for cy in (300, 390, 480, 570, 660, 750):
        b.append(assoc((82, 340), (285, cy)))
    b.append(assoc((1160, 180), (1095, 180)))
    b.append(assoc((1160, 600), (1095, 608)))
    b.append(assoc((1156, 580), (1095, 300)))
    b.append(assoc((720, 746), (704, 462)))

    # include / extend / 泛化
    b.append(arrow([(480, 402), (600, 424)], "«include»", GREY, "ahg", dash="6 4", lx=508, ly=404, size=9.5))
    b.append(arrow([(484, 486), (886, 472)], "«include»", GREY, "ahg", dash="6 4", lx=700, ly=462, size=9.5))
    b.append(arrow([(700, 330), (700, 400)], "«include»", GREY, "ahg", dash="6 4", lx=744, ly=368, size=9.5))
    b.append(arrow([(470, 462), (612, 322)], "«extend»", ORANGE, dash="6 4", lx=576, ly=370, size=9.5))

    b.append(arrow([(60, 306), (60, 168)], "", BLUE, "tri"))
    b.append(text(74, 240, "泛化", size=10, fill=BLUE, anchor="start"))

    b.append(arrow([(975, 582), (975, 502)], "", BLUE, "tri"))
    b.append(text(902, 546, "泛化", size=10, fill=BLUE))

    b.append(text(620, 870, "说明：Agent 作为参与者承担「调用 MCP 工具」；资格自评、材料核对等敏感用例通过 «include» "
                            "触发「人工复核」，复核结论由老师签署。", size=11, fill=GREY))
    return svg(1280, 892, "".join(b))


# ---------------------------------------------------------------- 图 11 活动图
def fig_activity():
    b = []
    b.append(title(480, 26, "资格自评活动图（含 Agent 决策与并行分支）", 14.5))
    lanes = [("学生", 40, 300), ("Agent 编排层", 340, 300), ("政策老师", 640, 300)]
    for name, x, w in lanes:
        b.append(rect(x, 44, w, 830, "#ffffff", LINE, 0, 1.2))
        b.append(f'<rect x="{x}" y="44" width="{w}" height="30" fill="{GREY_L}" stroke="{LINE}" stroke-width="1.2"/>')
        b.append(text(x + w / 2, 64, name, size=12, bold=True))

    def act(cx, y, w, h, lines, fill=BLUE_L, stroke=BLUE, rx=8):
        return box(cx - w / 2, y, w, h, lines, fill, stroke, rx, 11, 17)

    b.append(f'<circle cx="190" cy="96" r="11" fill="{DARK}"/>')
    b.append(act(190, 126, 200, 42, ["提交「资格自评」请求"]))
    b.append(act(510, 140, 250, 46, ["读取档案与规则参数", "（绩点/单科/挂科/公选/测评/英语）"]))
    b.append(diamond(510, 244, 210, 70, ["必填参数齐全？"]))
    b.append(act(510, 318, 210, 44, ["追问缺失字段", "不猜测、不默认"], ORANGE_L, ORANGE))
    b.append(act(180, 318, 170, 40, ["补充档案信息"], ORANGE_L, ORANGE))
    b.append(act(510, 404, 220, 42, ["装配参数并调用", "check_eligibility"]))
    b.append(act(510, 476, 220, 44, ["风险分级 risk_level_of()", "high / medium / low"]))
    b.append(diamond(510, 570, 230, 66, ["敏感结论或需人工复核？"]))
    b.append(act(510, 648, 230, 56, ["创建 ReviewTask", "P0 / P1 优先级"], GREEN_L, GREEN))
    b.append(act(820, 648, 200, 56, ["打开待复核任务", "查看快照与工具日志"], ORANGE_L, ORANGE))
    b.append(act(820, 736, 200, 56, ["填写结论并提交", "通过 / 退回 / 不通过"], ORANGE_L, ORANGE))
    b.append(act(510, 748, 230, 44, ["回写结论 + 站内通知"]))
    b.append(act(180, 748, 180, 44, ["查看结论与意见"]))
    b.append(act(180, 812, 180, 34, ["确认已知悉"], GREEN_L, GREEN))
    b.append(f'<circle cx="180" cy="868" r="12" fill="none" stroke="{DARK}" stroke-width="2"/>')
    b.append(f'<circle cx="180" cy="868" r="7" fill="{DARK}"/>')

    b.append(arrow([(190, 107), (190, 124)]))
    b.append(arrow([(290, 147), (383, 152)]))
    b.append(arrow([(510, 186), (510, 209)]))
    b.append(arrow([(510, 279), (510, 316)], "否", ORANGE, lx=534, ly=300))
    b.append(arrow([(405, 340), (267, 340)]))
    b.append(arrow([(180, 318), (180, 196), (400, 196), (400, 176)], "补充后重新提交",
                   GREY, "ahg", dash="5 4", lx=300, ly=190, size=10))
    b.append(arrow([(615, 244), (660, 244), (660, 426), (622, 426)], "是", GREEN, "ah", lx=676, ly=238))
    b.append(arrow([(510, 446), (510, 474)]))
    b.append(arrow([(510, 520), (510, 537)]))
    b.append(arrow([(510, 603), (510, 646)], "是，需人工", ORANGE, lx=546, ly=625))
    b.append(arrow([(625, 676), (718, 676)], "转人工", GREEN, lx=672, ly=668, size=10))
    b.append(arrow([(820, 704), (820, 734)]))
    b.append(arrow([(720, 764), (627, 764)], ""))
    b.append(arrow([(395, 770), (272, 770)]))
    b.append(arrow([(180, 792), (180, 810)]))
    b.append(arrow([(180, 846), (180, 854)]))
    b.append(text(650, 600, "否：直接答复并附条款依据", size=10, anchor="start", fill=GREY))
    return svg(940, 900, "".join(b))


# ---------------------------------------------------------------- 图 12 领域类图
def fig_domain_class():
    b = []
    b.append(title(600, 26, "领域类图（边界类 / 控制类 / 实体类）", 15))

    def cb(x, y, w, name, attrs, methods, stereo, head):
        s, h = cls_box(x, y, w, name, attrs, methods, stereo=stereo, head=head)
        return s, h

    # 边界类
    boundary = [("门户页面", 40, 80, "浏览公告/政策库"), ("学生工作台界面", 40, 240, "档案/问答/自评"),
                ("复核工作台界面", 40, 400, "任务列表/结论"), ("管理后台界面", 40, 545, "规则/MCP/审计")]
    for name, x, y, op in boundary:
        s, _ = cb(x, y, 180, name, ["+ 当前用户：User"], [f"+ {op}()"], "«boundary»", "#f7f9ff")
        b.append(s)

    # 控制类
    ctrl = [("AuthService", 300, 70, ["- db: Session"], ["+ login(u, p): Token", "+ register(d): User", "+ require_role(r): User"]),
            ("AgentOrchestrator", 300, 250, ["- ctx: AgentContext", "- adapter: MCPAdapter"],
             ["+ handle(text): AgentReply", "- classify(text): str", "- handle_eligibility(ctx)", "- maybe_review(ctx, risk)"]),
            ("ReviewService", 300, 470, ["- db: Session"], ["+ create(task, priority)", "+ decide(id, dto)", "+ summary(): list"]),
            ("FileService", 300, 620, ["- files_dir: Path"], ["+ takeover(res): GeneratedFile", "+ open(id, user): bytes"])]
    for name, x, y, a, m in ctrl:
        s, _ = cb(x, y, 210, name, a, m, "«control»", GREEN_L)
        b.append(s)

    # 实体类
    ent = [("User", 610, 60, ["- id: int", "- username: str", "- role: str", "- college: str"], ["+ is_student(): bool", "+ is_reviewer(): bool"]),
           ("StudentProfile", 610, 230, ["- gpa: float", "- min_course_gpa: float", "- bonus_score: float", "- dev_rank_percent: float"], ["+ targets(): list"]),
           ("PolicyDoc", 610, 420, ["- title: str", "- doc_no: str", "- version: str", "- status: str"], ["+ published_clauses(): list"]),
           ("AgentTask", 890, 60, ["- type: str", "- status: str", "- risk_level: str", "- input_json: str"], ["+ snapshot(): dict"]),
           ("ReviewTask", 890, 230, ["- priority: str", "- status: str", "- conclusion: str"], ["+ decide(d, c)", "+ is_pending(): bool"]),
           ("GeneratedFile", 890, 420, ["- filename: str", "- tool: str", "- size: int", "- download_url: str"], ["+ owned_by(u): bool"]),
           ("MaterialItem", 890, 580, ["- name: str", "- priority: str", "- status: str"], ["+ ready(): bool"])]
    for name, x, y, a, m in ent:
        s, _ = cb(x, y, 210, name, a, m, "«entity»", "#ffffff")
        b.append(s)

    # 依赖/关联
    b.append(arrow([(220, 130), (298, 110)], "", GREY, "ahg", dash="4 3"))
    b.append(arrow([(220, 290), (298, 300)], "", GREY, "ahg", dash="4 3"))
    b.append(arrow([(220, 450), (298, 500)], "", GREY, "ahg", dash="4 3"))
    b.append(arrow([(220, 590), (298, 650)], "", GREY, "ahg", dash="4 3"))
    b.append(arrow([(510, 320), (608, 300)], "使用", GREY, "ahg", dash="4 3"))
    b.append(arrow([(510, 350), (608, 480)], "检索", GREY, "ahg", dash="4 3"))
    b.append(arrow([(510, 530), (608, 300)], "写入", GREY, "ahg", dash="4 3"))
    b.append(arrow([(510, 520), (888, 300)], "创建", GREY, "ahg", dash="4 3"))
    b.append(arrow([(510, 690), (888, 460)], "归档", GREY, "ahg", dash="4 3"))
    b.append(line([(820, 100), (888, 100)], ORANGE, 1.4))
    b.append(text(854, 92, "1..1", size=10, fill=RED))
    b.append(line([(820, 300), (888, 300)], ORANGE, 1.4))
    b.append(text(854, 292, "1..n", size=10, fill=RED))

    b.append(legend(40, 700, [("proc", "控制类：业务与编排"), ("entity", "实体类：持久化对象"),
                              ("agent", "边界类：界面/接口")]))
    return svg(1150, 790, "".join(b))


# ---------------------------------------------------------------- 图 13 包图
def fig_package():
    b = []
    b.append(title(430, 26, "分层包图与依赖方向", 15))
    packs = [
        ("web/（表现层）", 90, 60, 300, 70, "index.html / app.html / assets/js/views", "#f7f9ff", BLUE),
        ("app/routers（接口层）", 90, 175, 300, 70, "auth / portal / student / agent / teacher / admin / files", BLUE_L, BLUE),
        ("app/services（业务与智能体层）", 90, 290, 300, 90, "agent_orchestrator / rules / llm / notify / audit / mcp_adapter", GREEN_L, GREEN),
        ("mcp_service（工具层）", 90, 425, 300, 80, "server.py（15 个 MCP 工具）/ sheets / docs / data", ORANGE_L, ORANGE),
        ("app/models + db（持久层）", 90, 550, 300, 70, "SQLAlchemy 模型 / 会话 / SQLite·PostgreSQL", GREY_L, GREY),
    ]
    for name, x, y, w, h, sub, fill, stroke in packs:
        b.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}" stroke="{stroke}" stroke-width="1.5" rx="6"/>')
        b.append(f'<rect x="{x}" y="{y}" width="{min(w, len(name) * 12 + 24)}" height="26" fill="{stroke}" opacity="0.14"/>')
        b.append(text(x + 10, y + 18, name, size=11.5, anchor="start", bold=True))
        b.append(text(x + 10, y + 48, sub, size=9.5, anchor="start", fill=GREY))

    b.append(rect(460, 60, 240, 120, "#ffffff", GREY, 8, 1.2, "5 4"))
    b.append(text(580, 84, "外部依赖", size=12, bold=True))
    b.append(text(472, 108, "· DeepSeek / OpenAI 兼容接口", size=10, anchor="start", fill=GREY))
    b.append(text(472, 128, "· MCP 独立服务（http 模式）", size=10, anchor="start", fill=GREY))
    b.append(text(472, 148, "· 文件系统 data/files、generated", size=10, anchor="start", fill=GREY))
    b.append(text(472, 168, "· 浏览器（原生 ES Module）", size=10, anchor="start", fill=GREY))

    b.append(arrow([(240, 130), (240, 173)], "HTTP / JSON", BLUE, lx=280, ly=150, size=10))
    b.append(arrow([(240, 245), (240, 288)], "调用服务", BLUE, lx=276, ly=264, size=10))
    b.append(arrow([(240, 380), (240, 423)], "工具调用", GREEN, lx=278, ly=400, size=10))
    b.append(arrow([(240, 505), (240, 548)], "ORM 读写", ORANGE, lx=282, ly=524, size=10))
    b.append(arrow([(390, 320), (458, 250)], "可选润色", GREY, "ahg", dash="5 4", lx=430, ly=276, size=10))
    b.append(arrow([(150, 548), (150, 505)], "✗ 禁止反向依赖", RED, "ahr", dash="4 3", lx=150, ly=524, size=9))

    b.append(box(460, 320, 240, 300, [], "#ffffff", LINE, 8))
    b.append(text(580, 344, "依赖规则", size=12, bold=True))
    rules = ["① 上层依赖下层，下层不感知上层；", "② 表现层只通过 REST 接口访问，",
             "   不直接读数据库；", "③ 业务层依赖 IToolClient 接口，",
             "   不依赖具体 MCP 传输方式；", "④ 工具层不导入 app.*，可独立部署；",
             "⑤ 持久层只被 services 使用。"]
    for i, r in enumerate(rules):
        b.append(text(472, 370 + i * 24, r, size=10.5, anchor="start", fill="#334c66"))
    b.append(text(472, 560, "结果：包间为单向依赖，", size=10.5, anchor="start", fill=GREY))
    b.append(text(472, 580, "替换模型或 MCP 传输不改业务代码。", size=10.5, anchor="start", fill=GREY))
    return svg(760, 650, "".join(b))


# ---------------------------------------------------------------- 图 14 设计类图
def fig_design_class():
    b = []
    b.append(title(640, 26, "设计类图：Agent 编排与工具适配（策略 / 适配器）", 15))

    s, _ = cls_box(60, 60, 250, "IToolClient", [], ["+ call(tool, args): ToolResult", "+ health(): dict"], "«interface»", "#eef7f2")
    b.append(s)
    s, _ = cls_box(60, 200, 190, "LocalToolClient", ["- registry: dict"], ["+ call(tool, args): ToolResult"], "«realize»", GREEN_L)
    b.append(s)
    s, _ = cls_box(60, 320, 190, "HttpToolClient", ["- url: str", "- timeout: int"], ["+ call(tool, args): ToolResult"], "«realize»", GREEN_L)
    b.append(s)
    s, _ = cls_box(60, 470, 210, "MCPAdapter", ["- client: IToolClient", "- db: Session"],
                   ["+ call(tool, args, **kw): dict", "+ takeover(res): GeneratedFile", "+ health(): dict"], "«adapter»", BLUE_L)
    b.append(s)

    s, _ = cls_box(360, 60, 270, "AgentOrchestrator", ["- db: Session", "- adapter: MCPAdapter"],
                   ["+ handle(text, user): AgentReply", "- classify(text): str",
                    "- require_params(intent): list", "- dispatch(intent, ctx): None",
                    "- maybe_review(ctx, risk): int"], "«control»", "#f7f9ff")
    b.append(s)
    s, _ = cls_box(360, 320, 270, "AgentContext", ["+ db / user / session / task", "+ text / params", "+ tool_results / attachments"],
                   ["+ profile: StudentProfile", "+ call(tool, args): dict"], "«dataclass»", "#f7f9ff")
    b.append(s)
    s, _ = cls_box(360, 500, 270, "ToolResult", ["+ tool: str", "+ ok: bool", "+ data: dict", "+ duration_ms: int", "+ error: str"], [], "«dataclass»", "#f7f9ff")
    b.append(s)

    s, _ = cls_box(700, 60, 250, "AgentTask", ["- id: int", "- type: str", "- status: str"], ["+ snapshot(): dict"], "«entity»", "#ffffff")
    b.append(s)
    s, _ = cls_box(700, 230, 250, "ReviewTask", ["- id: int", "- task_id: int", "- priority: str"], ["+ is_pending(): bool"], "«entity»", "#ffffff")
    b.append(s)
    s, _ = cls_box(700, 400, 250, "GeneratedFile", ["- id: int", "- filename: str", "- download_url: str"], ["+ owned_by(u): bool"], "«entity»", "#ffffff")
    b.append(s)
    s, _ = cls_box(700, 570, 250, "ToolCallLog", ["- tool: str", "- ok: bool", "- duration_ms: int"], ["+ summary(): str"], "«entity»", "#ffffff")
    b.append(s)

    s, _ = cls_box(990, 60, 230, "LLMClient", ["- enabled: bool", "- model: str"], ["+ polish(text): str", "+ available(): bool"], "«utility»", GREY_L)
    b.append(s)
    s, _ = cls_box(990, 300, 230, "ReviewPolicy", ["- sensitive: set[str]", "- risk_min: str"], ["+ should_review(intent, risk): bool", "+ priority(risk): str"], "«strategy»", ORANGE_L)
    b.append(s)

    # 实现关系
    b.append(arrow([(140, 200), (140, 154)], "", BLUE, "tri", dash="6 3"))
    b.append(arrow([(250, 360), (278, 360), (278, 156)], "", BLUE, "tri", dash="6 3"))
    b.append(arrow([(60, 510), (32, 510), (32, 100), (58, 100)], "", BLUE, "tri", dash="6 3"))
    b.append(text(36, 550, "依赖", size=9.5, fill=BLUE, anchor="start"))
    b.append(text(150, 190, "实现", size=9.5, fill=BLUE))

    # 组合 / 关联
    b.append(arrow([(360, 200), (272, 470)], "持有", BLUE, lx=330, ly=330, size=9.5))
    b.append(arrow([(500, 244), (500, 318)], "创建", BLUE, lx=524, ly=282, size=9.5))
    b.append(arrow([(500, 472), (500, 498)], "调用", BLUE, lx=524, ly=486, size=9.5))
    b.append(arrow([(630, 100), (698, 100)], "写入", BLUE, lx=664, ly=92, size=9.5))
    b.append(arrow([(630, 185), (698, 280)], "创建", BLUE, lx=650, ly=240, size=9.5))
    b.append(arrow([(630, 160), (698, 600)], "记录", BLUE, lx=674, ly=430, size=9.5))
    b.append(arrow([(185, 622), (185, 742), (680, 742), (680, 530), (698, 530)], "接管文件", BLUE, lx=430, ly=734, size=9.5))
    b.append(arrow([(630, 225), (965, 225), (965, 330), (988, 330)], "", ORANGE))
    b.append(text(1105, 292, "查询复核策略", size=9.5, fill=ORANGE))
    b.append(arrow([(630, 205), (965, 205), (965, 110), (986, 110)], "润色（可选）", GREY, "ahg", dash="5 4",
                   lx=800, ly=197, size=9.5))

    b.append(box(60, 790, 1170, 96,
                 ["设计原则：① IToolClient 隔离传输方式（local 进程内 / http 独立服务），换实现不改业务代码；",
                  "② ReviewPolicy 把「哪些结论必须人工复核」独立成策略类，调整策略不影响问答主流程；",
                  "③ AgentContext 是唯一状态载体，处理器不持有全局变量，可对 classify / require_params / maybe_review 单独单测。"],
                 "#ffffff", GREY, 8, 10, 22, color="#334c66"))
    return svg(1280, 900, "".join(b))


FIGURES = {
    "fig_usecase": fig_usecase,
    "fig_activity": fig_activity,
    "fig_domain_class": fig_domain_class,
    "fig_package": fig_package,
    "fig_design_class": fig_design_class,
}
