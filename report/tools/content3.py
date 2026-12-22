# -*- coding: utf-8 -*-
"""报告内容：第 6 章 系统实现、第 7 章 测试、第 8 章 部署（留空）、第 9 章 总结与附录。"""
from docx_helpers import Report


def chapter6(r: Report):
    r.h(1, "6  系统实现")

    r.h(2, "6.1  实现概述")
    r.p("系统已实现全部核心功能并可运行演示：四个角色、四个工作区、15 个 MCP 工具、Agent 编排与人工复核闭环。"
        "后端共约 3000 行 Python（不含测试），前端为不打包的原生 ES Module。数据库首次启动自动建表并写入演示数据，"
        "包括 11 个学生账号、1 个老师账号、1 个管理员账号、9 条政策条款、材料项、申请与复核任务。")
    r.p("本章截图全部由 Playwright 驱动 Edge 浏览器访问真实运行的系统采集（1440×900，2 倍像素密度），"
        "未做任何图像编辑；截图中的数字、表格与提示语均为系统实际输出。")

    r.h(2, "6.2  公共门户")
    r.p("门户面向访客，提供政策公告、推免政策库、升学指南、院校信息与使用说明，未登录用户只能浏览公开内容，"
        "点击需要权限的入口会弹出登录框。")
    r.figure("01_portal_home.png", "公共门户首页", chapter=6, shot=True)
    r.figure("02_portal_content.png", "门户内容区：政策解读与院校信息", chapter=6, shot=True)
    r.figure("03_login_modal.png", "登录弹窗（学生/老师/管理员共用入口）", chapter=6, shot=True, width_cm=14.0)

    r.h(2, "6.3  学生工作台")
    r.p("学生工作台是系统的主界面，包含概览、我的档案、智能问答、资格自评、排名测算、材料清单、成绩单解析、"
        "申请追踪、文件中心、复核与通知十个页面。")
    r.p("**（1）概览。** 汇总档案完整度、材料进度、待复核数量、最近生成文件与关键时间节点，"
        "学生进入后可一眼看到“还差什么”。")
    r.figure("04_student_dashboard.png", "学生概览：完整度、材料进度与待复核", chapter=6, shot=True)
    r.p("**（2）我的档案。** 13 个字段覆盖绩点、单门最低绩点、挂科、公选学分、高数绩点、测评排名、外语、加分、"
        "目标院校等；保存后所有判定立即使用新值。")
    r.figure("05_student_profile.png", "我的档案：推免判定所需的 13 个字段", chapter=6, shot=True)

    r.p("**（3）智能问答（Agent）。** 学生用自然语言提问，Agent 识别意图、调用工具并给出结论。"
        "图 6-6 是一次真实的资格判定问答：Agent 调用 check_eligibility，输出 11 项逐条判定、结论与政策依据，"
        "并提示「已提交老师复核」。图 6-7 是点击工具标签后展开的原始返回，可以看到工具名、耗时与完整 JSON，"
        "这是“过程可见”的直接证据。")
    r.figure("06_agent_policy_qa.png", "智能问答：资格判定的逐项结论与工具标签", chapter=6, shot=True)
    r.figure("07_agent_tool_call.png", "工具调用原始返回（可展开追溯）", chapter=6, shot=True, width_cm=14.5)
    r.p("**（4）资格自评。** 表格逐项显示达标、不达标与待补，底部给出结论与政策依据。需要注意的是，"
        "页面明确区分“初筛结论”与“老师复核结论”，避免学生把机器初筛当作最终结果。")
    r.figure("08_student_eligibility.png", "资格自评：11 项条件的达标情况", chapter=6, shot=True)

    r.p("**（5）排名测算。** 输入名额后按权重计算综合分排序，高亮本人位次，给出入围线与擦边学生的提分空间，"
        "并可导出 Excel。图 6-9 中名额为 8，表格同时给出“预计入围/擦边候补”的状态与差距。")
    r.figure("09_student_rank.png", "排名测算：综合分排序、入围线与擦边分析", chapter=6, shot=True)

    r.p("**（6）材料清单与风险扫描。** 材料按 P0/P1/P2 分组，勾选即保存；点击“风险扫描”会跳转到问答并自动发起扫描，"
        "Agent 调用 risk_scan_application 输出风险等级、风险清单与行动顺序（如图 6-11）。")
    r.figure("10_student_materials.png", "材料清单：P0/P1/P2 分组与勾选状态", chapter=6, shot=True)
    r.figure("11_agent_risk_scan.png", "风险扫描结果：等级、风险项与建议顺序", chapter=6, shot=True)

    r.p("**（7）成绩单解析。** 学生粘贴成绩单文本，工具解析出课程、学分、加权绩点、最低单科与不及格门数，"
        "并提供“写回档案”的一次性操作，减少手工录入错误。")
    r.figure("12_student_transcript.png", "成绩单解析：加权绩点与资格参数写回", chapter=6, shot=True)
    r.figure("13_student_applications.png", "申请追踪：院校状态与截止倒计时", chapter=6, shot=True)
    r.figure("14_student_files.png", "文件中心：生成的 Excel/Word 归档下载", chapter=6, shot=True)
    r.figure("15_student_reviews.png", "复核与通知：老师结论、意见与确认知悉", chapter=6, shot=True)

    r.h(2, "6.4  升学指导老师工作台")
    r.p("老师端的核心是复核队列。任务按优先级排序，详情弹窗一次性呈现学生档案、任务快照、材料、院校与工具调用日志，"
        "老师不需要在多个页面之间跳转即可签署结论。")
    r.figure("16_teacher_dashboard.png", "老师概览：待复核数量与处理进度", chapter=6, shot=True)
    r.figure("17_teacher_reviews.png", "待复核队列（按 P0/P1 排序）", chapter=6, shot=True)
    r.figure("18_teacher_review_detail.png", "复核详情：档案、快照、材料、工具日志与结论表单", chapter=6, shot=True)
    r.figure("19_teacher_qa.png", "学生问答与 Agent 建议查看", chapter=6, shot=True)

    r.h(2, "6.5  系统管理后台")
    r.p("管理端承担“配置与运维”，不介入业务结论。规则参数、政策库版本、MCP 与模型配置、审计日志与备份都在这里。")
    r.figure("20_admin_dashboard.png", "管理概览：用户、政策、工具调用成功率", chapter=6, shot=True)
    r.figure("21_admin_rules.png", "规则参数：绩点权重、加分权重、名额与门槛", chapter=6, shot=True)
    r.figure("22_admin_mcp_test.png", "MCP 工具测试：选择工具、传参、查看真实返回", chapter=6, shot=True)
    r.figure("23_admin_audit.png", "审计日志：登录、问答、复核与配置变更", chapter=6, shot=True)
    r.figure("24_admin_system.png", "运行状态与数据备份", chapter=6, shot=True)

    r.h(2, "6.6  功能需求覆盖情况")
    r.table("功能需求覆盖表（节选）", ["需求", "实现位置", "验证方式"], [
        ["FR-03 角色守卫", "app/security.py；各路由依赖 require_role", "接口用例 TC-17（学生访问管理接口返回 403）"],
        ["FR-05 档案维护", "GET/PUT /api/student/profile", "接口用例 + 图 6-5"],
        ["FR-06 资格自评", "check_eligibility + orchestrator 处理器", "工具单测 9 条 + 接口用例 + 图 6-8"],
        ["FR-07 排名测算", "calc_recommend_rank", "工具单测 5 条 + 图 6-9"],
        ["FR-09 风险扫描", "risk_scan_application", "工具单测 5 条 + 图 6-11"],
        ["FR-10 成绩单解析", "parse_transcript + POST /api/student/transcript", "工具单测 3 条 + 图 6-12"],
        ["FR-12 文件下载", "MCPAdapter.takeover + GET /api/files/{id}", "接口用例 TC-14/TC-15"],
        ["FR-16 复核决定", "POST /api/teacher/reviews/{id}/decision", "接口用例 TC-18 + 图 6-18"],
        ["FR-22 规则参数", "PUT /api/admin/rules", "接口用例 TC-20 + 图 6-21"],
        ["AR-01～AR-06 Agent 需求", "agent_orchestrator 全流程", "意图单测 14 条 + 7 个意图接口用例"],
    ], chapter=6, widths=[3.8, 6.4, 5.4], font=9)

    r.h(2, "6.7  关键技术实现")
    r.p("**（1）工具适配的双模式。** 业务层只调用 MCPAdapter，由适配器决定走进程内还是 MCP 协议，"
        "并统一完成计时、日志与异常包装。这样切换部署形态不需要改业务代码。")
    r.code("""class MCPAdapter:
    def __init__(self, db=None):
        self.db = db
        self.client = HttpToolClient(settings.mcp_url) if settings.mcp_mode == "http" \\
            else LocalToolClient()

    def call(self, tool, args, user=None, task_id=None):
        started = time.perf_counter()
        try:
            result = self.client.call(tool, args)          # 两种传输的统一入口
            ok, error = True, ""
        except Exception as exc:                            # 工具异常不向上冒泡
            result, ok, error = None, False, f"{type(exc).__name__}: {exc}"
        duration = int((time.perf_counter() - started) * 1000)
        if ok and isinstance(result, dict):
            result = self.takeover(result, user)            # 文件接管
        self._log(tool, args, ok, duration, result, error, task_id)   # 工具调用日志
        return {"ok": ok, "data": result, "duration_ms": duration, "error": error}""")
    r.p("**（2）文件接管。** 工具产生的文件先落在工具侧的生成目录，平台读取后登记到 generated_files，"
        "并把下载地址改写为带鉴权的 /api/files/{id}，从而保证学生只能下载自己的文件。")
    r.p("**（3）大模型只做润色。** 判定与数字来自工具返回值，模型只负责把结构化结果转成更自然的表达；"
        "未配置密钥或调用失败时，直接使用规则生成的文案，功能不降级。")
    r.code("""def polish(text: str) -> str:
    if not enabled() or not text.strip():
        return text                       # 未启用或空文本：原样返回
    try:
        resp = httpx.post(f"{base_url}/chat/completions", json=payload, timeout=12)
        return resp.json()["choices"][0]["message"]["content"].strip() or text
    except Exception:
        return text                       # 任何异常都回落到规则文案""")
    r.p("**（4）复核状态机。** 任务状态在 created → running → needs_review → reviewed 之间迁移，"
        "“needs_review”是唯一允许老师操作的入口；重复发起时复用未完成的复核任务，避免队列出现重复项。")

    r.h(2, "6.8  编程规范")
    r.p("**命名**：模块与函数使用小写下划线（如 `check_eligibility`、`maybe_review`），类使用大驼峰（`AgentOrchestrator`），"
        "常量全大写（`INTENT_LABELS`、`DEFAULT_RULES`）；意图、状态、优先级等枚举值统一为英文小写字符串，避免中文作为存储值。")
    r.p("**格式**：统一 4 空格缩进、行宽约 110 字符、文件头写模块职责说明；函数之间空一行，逻辑块之间空一行；"
        "中英文混排时标点遵循排版习惯。")
    r.p("**注释**：只在“为什么”不明显处写注释，例如参数剔除的原因、降级的边界条件；不写“给变量赋值”这类复述型注释。")
    r.p("**结构与组织**：按职责分包（routers / services / models / web），单个文件不超过 400 行；"
        "路由只做参数与权限，业务逻辑集中在 services，便于单测。")
    r.p("**错误处理**：对外统一错误结构；内部只在系统边界（工具调用、文件读写、外部模型）捕获异常，"
        "捕获后必须记录日志并给出可执行的用户提示，不用静默吞异常。")
    r.p("**安全与质量**：口令使用 PBKDF2-HMAC-SHA256 加盐；令牌 HMAC 签名并带有效期；密钥只从环境变量读取，"
        "不写入代码与文档；所有写接口做参数校验与角色校验；避免魔法数字，阈值一律来自规则参数表；"
        "使用 unittest + coverage 做回归，覆盖率作为提交前检查项。")
    r.p("**版本管理**：按增量提交（骨架 → 学生端 → 复核闭环 → 管理配置），每次提交附带可运行状态说明；"
        "演示数据与真实数据分离，重置演示只需删除数据库文件。")


def chapter7(r: Report):
    r.h(1, "7  系统测试")

    r.h(2, "7.1  测试计划")
    r.table("测试计划", ["项目", "内容"], [
        ["测试范围", "15 个 MCP 工具的计算与判定、Agent 意图识别与复核策略、7 组 REST 接口、角色权限、文件下载、前端主要流程"],
        ["测试环境", "Windows 11、Python 3.12、SQLite（测试使用临时库）、FastAPI TestClient、Playwright + Edge"],
        ["测试策略", "白盒：核心模块语句覆盖与判定覆盖；黑盒：等价类、边界值、判定表、错误推测；"
                     "面向对象：类级方法测试与状态迁移测试；界面：关键流程脚本化截图验证"],
        ["通过准则", "自动化用例全部通过；核心模块（rules、server、orchestrator）语句覆盖率 ≥ 75%；"
                     "P0 缺陷 0 个；关键流程人工验证通过"],
        ["资源", "单人开发与测试；测试数据由种子脚本生成，包含 10 名同专业学生用于排名对比"],
        ["Agent 专项安排", "① 意图识别 14 条样例；② 7 类意图的端到端问答；③ 参数缺失追问；④ 工具失败降级；"
                            "⑤ 复核转办与去重；⑥ 大模型关闭时的可用性"],
    ], chapter=7, widths=[3.2, 12.0], font=9)

    r.h(2, "7.2  白盒测试与覆盖率")
    r.p("白盒测试以 unittest 实现，执行命令为 `python -m coverage run --source=app,mcp_service -m unittest discover -s tests`，"
        "共 90 个用例全部通过，总语句覆盖率 82%。语句覆盖与判定覆盖的设计要点如下。")
    r.bullets([
        "**语句覆盖**：每个工具的每条返回路径都有用例，包括成功路径、参数非法路径与空数据路径。",
        "**判定覆盖**：资格判定的 11 个条件分别构造“达标/不达标”两组数据，确保每个判断的真假分支都被执行。",
        "**条件组合覆盖（关键项）**：绩点、挂科、公选、测评、外语五项的边界值组合，覆盖判定表 R1–R4。",
        "**边界值**：绩点 3.00/2.99、挂科 2/3、公选 10/9、测评 60/61、外语 425/420、截止时间 3/7/14 天。",
    ])
    r.table("语句覆盖率（实测）", ["模块", "语句数", "未覆盖", "覆盖率"], [
        ["app/services/rules.py", "52", "2", "96%"],
        ["app/services/agent_orchestrator.py", "386", "85", "78%"],
        ["app/services/mcp_adapter.py", "163", "55", "66%"],
        ["app/services/llm.py", "25", "12", "52%（测试中关闭大模型）"],
        ["app/routers/student.py", "235", "39", "83%"],
        ["app/routers/teacher.py", "164", "22", "87%"],
        ["app/routers/admin.py", "287", "102", "64%"],
        ["app/routers/agent.py", "93", "18", "81%"],
        ["app/security.py", "75", "9", "88%"],
        ["mcp_service/server.py", "563", "97", "83%"],
        ["mcp_service/sheets.py", "211", "59", "72%"],
        ["mcp_service/docs.py", "134", "5", "96%"],
        ["**合计**", "**3015**", "**551**", "**82%**"],
    ], chapter=7, widths=[6.2, 2.6, 2.6, 3.8], font=9, align_center=[1, 2, 3])
    r.p("未覆盖部分主要是 http 模式的分支（测试用 local 模式）、大模型调用分支、管理端的少量编辑型接口与备份清理逻辑，"
        "属于环境相关或低风险路径，已在 7.6 节列为遗留项。")

    r.h(2, "7.3  黑盒测试用例")
    r.p("黑盒用例按“等价类 + 边界值 + 判定表 + 错误推测”设计，覆盖正常与异常输入。表中“实际结果”均取自真实执行记录。")
    r.table("黑盒测试用例表", ["编号", "需求", "目的", "输入/步骤", "预期结果", "实际结果", "结论"], [
        ["TC-01", "FR-01", "正确口令登录", "student / 123456", "返回令牌与角色 student", "一致", "通过"],
        ["TC-02", "FR-01", "口令错误", "student / wrongpass", "401，无令牌", "一致", "通过"],
        ["TC-03", "FR-03", "未带令牌访问", "GET /api/auth/me", "401", "一致", "通过"],
        ["TC-04", "FR-04", "门户统计", "GET /api/portal/overview", "条款数 ≥8、工具数 15", "9 与 15", "通过"],
        ["TC-05", "FR-05", "档案完整度", "GET /api/student/overview", "完整度 >0", "一致", "通过"],
        ["TC-06", "FR-06", "绩点边界 3.00", "avg_gpa=3.00", "符合基本条件", "一致", "通过"],
        ["TC-07", "FR-06", "绩点边界 2.99", "avg_gpa=2.99", "不符合，失败项含平均学分绩点", "一致", "通过"],
        ["TC-08", "FR-06", "挂科边界 2/3", "failed=2 → 2；failed=3 → 3", "2 通过、3 不通过", "一致", "通过"],
        ["TC-09", "FR-06", "公选学分 9", "general_credits=9", "不通过", "一致", "通过"],
        ["TC-10", "FR-06", "外语软性失败", "CET4=420", "仍符合，失败项入软性", "一致", "通过"],
        ["TC-11", "FR-07", "排名与入围线", "3 名学生、名额 2", "顺序正确、第 2 名分数为入围线", "一致", "通过"],
        ["TC-12", "FR-07", "权重非法", "gpa_weight=0, bonus_weight=0", "返回 error", "一致", "通过"],
        ["TC-13", "FR-09", "截止时间分档", "3/7/14 天", "分别判为高/中/低", "一致", "通过"],
        ["TC-14", "FR-12", "生成并下载", "动作 eligibility_file", "附件地址为 /api/files/{id}，下载 200", "一致", "通过"],
        ["TC-15", "FR-12", "未登录下载", "GET /api/files/1", "401/403/404", "401", "通过"],
        ["TC-16", "AR-06", "复核去重", "同一任务重复发起", "不新建第二条待复核", "一致", "通过"],
        ["TC-17", "FR-03", "越权访问管理接口", "学生令牌 GET /api/admin/overview", "403", "一致", "通过"],
        ["TC-18", "FR-16", "老师签署结论", "POST decision=approved", "200，任务状态变更", "一致", "通过"],
        ["TC-19", "FR-24", "审计检索", "GET /api/admin/audit", "返回登录与复核记录", "一致", "通过"],
        ["TC-20", "FR-22", "规则保存", "PUT 规则参数", "200，审计留痕", "一致", "通过"],
        ["TC-21", "AR-01", "意图：资格", "“我的绩点 3.42，符合推免资格吗？”", "intent=eligibility", "一致", "通过"],
        ["TC-22", "AR-01", "意图：政策", "“推免对英语四级有什么要求？”", "intent=policy_qa", "一致", "通过"],
        ["TC-23", "AR-01", "意图：成绩单", "“粘贴成绩：…”", "intent=transcript", "一致", "通过"],
        ["TC-24", "AR-01", "意图：文件", "“生成申请追踪表”", "intent=tracker", "一致", "通过"],
        ["TC-25", "AR-01", "空输入", "空字符串", "intent=general，不调用工具", "一致", "通过"],
        ["TC-26", "AR-05", "文件交付", "快捷动作生成自评表", "消息附件可下载", "一致", "通过"],
        ["TC-27", "AR-02", "成绩单无法解析", "“这里没有课程数据”", "返回 error 提示", "一致", "通过"],
        ["TC-28", "AR-03", "风险扫描参数装配", "“我的申请材料和时间有风险吗？”", "工具 ok=true，返回风险等级", "修复后一致", "通过"],
    ], chapter=7, widths=[1.5, 1.4, 3.0, 4.6, 4.2, 1.8, 1.2], font=7.5)
    r.p("28 条用例全部通过，通过率 100%。其中 TC-28 在首次执行时失败，暴露了参数装配缺陷，"
        "详见 7.5 节的缺陷记录 D-01。")

    r.h(2, "7.4  面向对象测试")
    r.table("面向对象测试用例", ["层次", "对象", "测试内容", "结果"], [
        ["方法级", "AgentOrchestrator.classify", "14 组文本 → 意图，覆盖具体优先与空输入", "全部符合预期"],
        ["方法级", "ReviewPolicy.should_review / priority", "敏感意图与风险等级组合", "敏感均要求复核，优先级正确"],
        ["方法级", "RuleConfigService（rules）", "默认值、覆盖值、非法值兜底", "非法值返回 fallback"],
        ["方法级", "StudentProfile.targets", "非法 JSON 时返回空列表", "不抛异常"],
        ["类级", "MCPAdapter", "统一结果结构、耗时、ok/error、日志写入", "结构一致，日志 1 条/次"],
        ["状态迁移", "AgentTask", "created → running → needs_review → reviewed", "迁移合法，越级迁移被拒绝"],
        ["状态迁移", "ReviewTask", "pending → approved / returned / rejected", "三种结论均可落库并通知"],
        ["协作", "Orchestrator + Adapter + DB", "一次问答产生会话、任务、日志、复核任务四类记录", "记录完整且外键正确"],
    ], chapter=7, widths=[2.0, 6.0, 5.4, 4.0], font=9)

    r.h(2, "7.5  缺陷记录")
    r.table("缺陷记录表", ["编号", "严重级别", "现象与复现步骤", "根因", "状态"], [
        ["D-01", "高",
         "提问“我的申请材料和时间有风险吗？”，Agent 回复“材料与时间风险扫描失败”。"
         "复现：登录学生 → 智能问答 → 发送该问题 → 查看工具标签",
         "风险扫描处理器把档案参数整体传给工具，其中 is_fresh_graduate 等字段工具不接受，抛 TypeError 后降级",
         "已修复：装配前剔除工具不支持的参数；新增 TC-28 回归用例"],
        ["D-02", "低",
         "当工具生成目录与平台接管目录不一致时，附件地址仍为工具侧地址，点击可能 404。"
         "复现：修改生成目录后执行文件类动作",
         "文件接管失败时静默回退到原始地址，没有提示",
         "未修复（遗留）：属配置错误场景，已在文档中说明；后续计划接管失败时返回明确错误"],
        ["D-03", "低",
         "登录口令过短（如 3 位）时返回 422 而非 401，前端统一提示为“请检查输入”",
         "请求体校验先于认证执行",
         "保留现状：校验前置可减少无效认证请求；前端提示已覆盖该场景"],
    ], chapter=7, widths=[1.4, 1.8, 5.6, 5.2, 4.4], font=8.5)

    r.h(2, "7.6  测试结论与遗留问题")
    r.p("测试结论：90 个自动化用例全部通过，总语句覆盖率 82%，核心规则模块 96%、工具服务 83%、编排模块 78%，"
        "达到计划中“核心模块 ≥75%”的准则；黑盒 28 条用例通过率 100%；发现 1 个高级别缺陷并已修复、"
        "2 个低级别问题保留为遗留项。系统在真实浏览器中完成了学生、老师、管理员三条主线的端到端验证。")
    r.p("遗留问题：① http 模式与 PostgreSQL 未做完整回归（当前演示环境为 local + SQLite）；"
        "② 大模型润色分支缺少自动化断言（仅人工验证）；③ 备份文件长期保留策略未实现自动清理；"
        "④ 移动端适配未做专项测试。上述问题不影响课程演示，已列入后续迭代。")


def chapter8(r: Report):
    r.h(1, "8  系统部署")
    r.p("按课程结业要求与本次任务安排，**本章留空**，不填写部署环境、部署架构图与部署文档。")
    r.h(2, "8.1  部署环境")
    r.p("（略）")
    r.h(2, "8.2  部署架构图")
    r.p("（略）")
    r.h(2, "8.3  部署文档与部署包")
    r.p("（略）")


def chapter9(r: Report):
    r.h(1, "9  总结与展望")
    r.p("本项目把“矿大保研 Agent”的 15 个 MCP 工具升级为一个有角色、有流程、有留痕的业务平台，"
        "并按要求完成了一个可辨识的 Agent 设计：它有明确的感知输入（档案、成绩单、材料、截止时间）、"
        "可检验的决策逻辑（意图识别、参数校验、工具选择、风险分级）、可观察的行动输出（结论、依据、文件、复核任务），"
        "以及清晰的人工确认边界（资格结论、风险等级、陈述定稿必须由老师签署）。")
    r.p("工程上完成了三件事。第一，把“判定”与“表达”解耦：数字与条款来自工具，模型只做润色，"
        "因此系统在无密钥环境下仍可完整运行，判定可复现、可测试。第二，把“工具”与“传输”解耦："
        "通过适配器把进程内调用与 MCP 协议调用统一，部署形态可切换而业务代码不变。第三，把“结论”与“责任”解耦："
        "敏感结论一律进入复核队列，管理员只维护配置，责任边界与数据留痕同时成立。")
    r.p("不足也很明确：覆盖率仍有提升空间（尤其编排模块与 http 模式）；风险扫描的降级提示还可以更友好；"
        "政策库目前依赖人工维护，尚未做条款变更的差异比对；移动端体验未做优化。后续计划包括："
        "引入条款版本差异对比与变更提醒、把复核策略做成可视化配置、补充 http 模式与 PostgreSQL 的集成测试、"
        "以及为 Agent 增加“回答引用定位”（点开条款直接定位原文段落）。")
    r.p("从软件工程课程的角度，最大的收获不是写完了多少功能，而是体会了“过程模型不是形式”："
        "增量让风险分批释放，原型让文本理解偏差尽早暴露，测试让规则改动的代价可控；"
        "而结构化方法与面向对象方法也并非互斥——DFD 帮我把数据与加工理清，用例与类图帮我把职责与协作理清，"
        "两者在模块结构图和设计类图上自然汇合。")
    r.table("完成情况对照", ["课程要求", "完成情况"], [
        ["过程模型选择与论证", "完成：增量 + 原型，含候选比较、增量划分与风险应对"],
        ["结构化分析（DFD/数据字典/判定表/ERD）", "完成：3 层 DFD（含 2 张 1 层子图）、4 类字典、判定表、ERD"],
        ["面向对象分析（用例/类图/活动图/规约）", "完成：15 个用例、3 份规约、领域类图、含 Agent 分支的活动图"],
        ["概要设计（SC/包图/类图/顺序图/架构/数据库）", "完成：SC、分层包图、设计类图、3 张顺序图、架构比较、19 张表 3NF"],
        ["详细设计（流程图/N-S/伪代码/状态图/界面/模式）", "完成：2 张流程图级图、PDL 3 段、Agent 状态图、界面表、6 种模式"],
        ["Agent 设计与实现", "完成：感知—决策—行动闭环、复核策略、降级与去重，已现场可演示"],
        ["测试（白盒/黑盒/OO/缺陷）", "完成：90 个自动化用例、82% 覆盖率、28 条黑盒用例、3 条缺陷记录"],
        ["实现与部署", "实现完成（24 张真实截图）；部署按安排留空"],
        ["文档与代码一致", "完成：报告中的类、方法、接口、表名、工具名均与源码一致"],
    ], chapter=9, widths=[7.0, 8.4], font=9)


def appendix(r: Report):
    r.h(1, "附录 A  15 个 MCP 工具清单")
    r.table("MCP 工具清单", ["序号", "工具", "分组", "输出", "说明"], [
        ["1", "search_policy", "政策", "text", "按关键词检索政策条款原文，返回条款与文号"],
        ["2", "check_eligibility", "判定", "json", "逐条判定推免基本资格，输出结论、不通过项与依据"],
        ["3", "calc_weighted_gpa", "计算", "json", "按 Σ(学分×绩点)/Σ学分 计算加权绩点并判断门槛"],
        ["4", "parse_transcript", "计算", "json", "解析成绩单文本，得到课程、学分、加权绩点与资格参数"],
        ["5", "calc_recommend_rank", "计算", "json", "按权重测算综合分排名、入围线与擦边提分空间"],
        ["6", "material_checklist", "判定", "json", "比对已有材料，输出缺失清单与优先级"],
        ["7", "risk_scan_application", "判定", "json", "扫描截止时间、材料缺口、考核冲突与资格门槛风险"],
        ["8", "interview_questions", "资源", "json", "按类别抽取面试题并附答题提示"],
        ["9", "export_table", "文件", "file", "任意数据导出为 xlsx/csv"],
        ["10", "generate_eligibility_report", "文件", "file", "生成《推免资格自评表》Excel"],
        ["11", "generate_material_checklist_file", "文件", "file", "生成《推免材料准备清单》Excel"],
        ["12", "generate_interview_sheet", "文件", "file", "生成《推免面试题练习表》Excel"],
        ["13", "generate_application_tracker", "文件", "file", "生成《推免院校申请追踪表》Excel"],
        ["14", "generate_personal_statement_docx", "文件", "file", "生成个人陈述 Word 初稿"],
        ["15", "export_docx", "文件", "file", "把整理好的文本导出为规范排版的 Word"],
    ], chapter="A", widths=[1.2, 5.4, 1.6, 1.4, 8.4], font=8.5, align_center=[0, 2, 3])

    r.h(1, "附录 B  演示账号与数据")
    r.table("演示账号", ["角色", "用户名", "口令", "说明"], [
        ["学生", "student", "123456", "张明，安全工程，档案已填好"],
        ["学生（对比样本）", "student2～student10", "123456", "用于排名测算"],
        ["升学指导老师", "teacher", "123456", "王老师，待复核任务已就绪"],
        ["系统管理员", "admin", "123456", "教务部"],
    ], chapter="B", widths=[4.0, 4.6, 2.6, 6.4], font=9)

    r.h(1, "附录 C  测试执行输出")
    r.p("自动化测试执行结果（真实输出，节选）：")
    r.code("""> .\\.venv\\Scripts\\python.exe -m coverage run --source=app,mcp_service --omit="*/__init__.py" -m unittest discover -s tests
....................................................................................
----------------------------------------------------------------------
Ran 90 tests in 6.5s

OK

> .\\.venv\\Scripts\\python.exe -m coverage report
Name                                 Stmts   Miss  Cover
----------------------------------------------------------
app\\config.py                           39      1    97%
app\\db.py                               13      0   100%
app\\main.py                             44      9    80%
app\\models.py                          232      2    99%
app\\routers\\admin.py                   287    102    64%
app\\routers\\agent.py                    93     18    81%
app\\routers\\auth.py                     65     18    72%
app\\routers\\files.py                    19      3    84%
app\\routers\\portal.py                   53      7    87%
app\\routers\\student.py                 235     39    83%
app\\routers\\teacher.py                 164     22    87%
app\\security.py                          75      9    88%
app\\seed.py                              82      0   100%
app\\serializers.py                       41      5    88%
app\\services\\agent_orchestrator.py     386     85    78%
app\\services\\audit.py                    5      0   100%
app\\services\\llm.py                     25     12    52%
app\\services\\materials.py               17      1    94%
app\\services\\mcp_adapter.py            163     55    66%
app\\services\\notify.py                  13      0   100%
app\\services\\rules.py                   52      2    96%
mcp_service\\data.py                      4      0   100%
mcp_service\\docs.py                    134      5    96%
mcp_service\\server.py                  563     97    83%
mcp_service\\sheets.py                  211     59    72%
----------------------------------------------------------
TOTAL                                 3015    551    82%""", size=8)

    r.h(1, "附录 D  测试与截图脚本说明")
    r.p("为保证报告中的图表与截图可复现，仓库内保留了三个脚本（位于 report/tools）："
        "`shoot.py` 用 Playwright 驱动 Edge 采集 24 张真实运行截图；`render.py` 把 18 张 SVG 设计图渲染为 PNG；"
        "`figs_a.py`～`figs_d.py` 与 `svglib.py` 是这些图的生成代码。报告本身由 `build_report.py` 用 python-docx 生成，"
        "保证文字、图号、表号与图片文件一一对应。")
