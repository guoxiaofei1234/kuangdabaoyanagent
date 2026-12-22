# -*- coding: utf-8 -*-
"""报告内容：第 4 章 概要设计、第 5 章 详细设计。"""
from docx_helpers import Report


def chapter4(r: Report):
    r.h(1, "4  概要设计")

    r.h(2, "4.1  结构化设计")
    r.h(3, "4.1.1  模块结构图")
    r.p("模块结构图由 0 层 DFD 映射得到：数据流图中的加工对应模块，数据流对应模块间的数据参数。系统分为表现层、接口层、"
        "Agent 编排、工具适配、数据与审计五个模块组，下层模块只接收上层传入的数据参数，不共享全局状态，如图 4-1 所示。")
    r.figure("fig07_sc.png", "模块结构图（SC）", chapter=4)
    r.table("模块说明（节选）", ["模块", "功能", "输入", "输出", "内部数据"], [
        ["意图识别", "把自然语言映射为意图标签", "问题文本", "intent 字符串", "意图正则规则表"],
        ["参数校验", "检查该意图所需参数是否齐全", "intent + 学生档案", "缺失字段列表", "意图—字段映射表"],
        ["工具串联", "选择工具并装配参数，必要时串联", "intent + 参数", "工具结果列表", "工具路由表"],
        ["复核策略", "判定是否敏感、生成复核任务", "intent + 风险等级", "复核任务或空", "敏感意图集合、风险门槛"],
        ["工具适配", "屏蔽 local/http 差异，统一错误与耗时", "工具名 + 参数字典", "统一结果结构", "传输客户端、超时配置"],
        ["文件接管", "把工具产出的文件登记为平台文件", "工具返回的下载地址", "平台鉴权下载地址", "文件目录、归属关系"],
        ["规则参数", "读取/覆盖阈值、权重、名额", "键值对", "参数值", "默认值表"],
        ["审计与通知", "记录关键动作并生成站内通知", "动作、对象、接收人", "审计记录、通知", "动作枚举"],
    ], chapter=4, widths=[2.4, 4.4, 3.4, 3.0, 4.0], font=8.5)

    r.h(3, "4.1.2  耦合与内聚分析")
    r.p("设计质量的重点是控制耦合类型、提高内聚级别。系统在迭代中做过两次明确的改进：把“工具调用”从各处理器中抽出，"
        "统一经适配器（把内容耦合降为数据耦合）；把“哪些结论必须复核”的判断从流程代码中抽出成策略（把逻辑内聚提升为功能内聚）。")
    r.table("模块耦合与内聚分析", ["模块", "耦合类型", "内聚级别", "问题与改进"], [
        ["意图识别", "数据耦合（只接收文本）", "功能内聚", "规则表集中在一处，新增意图只改表"],
        ["工具串联", "数据耦合 + 接口耦合（依赖 IToolClient）", "功能内聚", "改进前各处理器直接 import 工具函数，属内容耦合；改为适配器后只传参数字典"],
        ["复核策略", "数据耦合", "功能内聚", "改进前风险判断散布在多个处理器，属逻辑内聚；抽出策略类后单一职责"],
        ["文件接管", "数据耦合", "时间内聚（生成后立即接管）", "接管动作必须紧跟工具返回，属于合理的时间内聚"],
        ["表现层视图", "数据耦合（只消费 JSON）", "功能内聚", "每个视图对应一组接口，不直接访问数据库"],
        ["管理配置", "数据耦合", "逻辑内聚", "规则、政策、MCP 三类配置共用一个处理器集合，是可接受的折中（同属配置域）"],
        ["序列化输出", "数据耦合", "功能内聚", "统一输出结构，避免各接口字段风格不一致"],
    ], chapter=4, widths=[2.8, 5.0, 3.2, 6.2], font=9)

    r.h(2, "4.2  面向对象设计")
    r.h(3, "4.2.1  包图与分层")
    r.p("系统采用五层结构：web（表现层）、app/routers（接口层）、app/services（业务与智能体层）、mcp_service（工具层）、"
        "app/models 与 db（持久层）。依赖方向严格自上而下，工具层不导入 app 包，因此可以独立成进程部署，如图 4-2 所示。")
    r.figure("fig13_package.png", "分层包图与依赖方向", chapter=4)

    r.h(3, "4.2.2  设计类图")
    r.p("设计类图细化到属性类型、方法签名与可见性，并给出接口与实现关系。核心是三条：IToolClient 屏蔽 local/http 两种传输；"
        "AgentContext 作为唯一状态载体；ReviewPolicy 独立承载“是否必须人工复核”的策略，如图 4-3 所示。")
    r.figure("fig14_design_class.png", "设计类图：Agent 编排与工具适配", chapter=4)

    r.h(3, "4.2.3  顺序图")
    r.p("三张顺序图分别覆盖“只读问答”“判定 + 复核”“文件生成 + 下载”三类典型交互，均标注了消息参数与返回，"
        "并体现 Agent 与工具、数据库、大模型之间的调用顺序，如图 4-4 至图 4-6 所示。")
    r.figure("fig15_seq_policy.png", "顺序图 1：政策问答（含 Agent 与 MCP 工具）", chapter=4)
    r.figure("fig16_seq_review.png", "顺序图 2：资格自评与人工复核", chapter=4)
    r.figure("fig17_seq_file.png", "顺序图 3：文件生成、接管与鉴权下载", chapter=4)

    r.h(3, "4.2.4  设计原则应用")
    r.table("设计原则与落地方式", ["原则", "落地方式", "收益"], [
        ["单一职责", "意图识别、参数装配、工具调用、文案生成、复核策略分属不同方法/类", "修改判定文案不影响工具调用逻辑"],
        ["开闭原则", "新增意图只增加规则表条目与处理器，不改主流程；新增工具只注册到适配器", "扩展不需要改动既有分支"],
        ["依赖倒置", "业务层依赖 IToolClient 接口而非具体客户端", "local 与 http 可切换，测试可注入假实现"],
        ["封装", "工具异常、耗时、日志在适配器内部处理，业务层只看到统一结果", "业务代码不需要写 try/except 样板"],
        ["多态", "两类客户端实现同一接口；文件工具与表格工具共用导出流程", "替换实现无需修改调用点"],
        ["策略", "ReviewPolicy 决定是否复核与优先级", "调整复核门槛只改策略参数"],
    ], chapter=4, widths=[2.6, 8.0, 5.0], font=9)

    r.h(2, "4.3  架构设计")
    r.h(3, "4.3.1  架构风格比较与选择")
    r.table("架构风格比较", ["候选风格", "优点", "代价", "结论"], [
        ["分层单体（前后端同进程托管静态资源）", "部署与调试简单，事务边界清晰，适合单人项目与课程演示",
         "横向扩展能力有限", "**采用**"],
        ["微服务（web / agent / tools 独立服务）", "工具服务可独立扩缩容，边界清晰",
         "需要服务发现、网关与分布式日志，运维成本高", "部分采用：工具层保留独立进程能力（http 模式）"],
        ["事件驱动 / 消息队列", "适合长任务与削峰",
         "本系统任务多为秒级同步，引入队列只增加复杂度", "不采用"],
        ["纯 Serverless", "免运维",
         "文件生成与本地工具依赖文件系统，冷启动影响体验", "不采用"],
    ], chapter=4, widths=[4.2, 5.2, 5.0, 3.2], font=9)
    r.p("最终形态是“分层单体 + 工具层可拆分”：默认单进程运行（local 模式，工具调用在进程内完成），"
        "需要独立部署时把工具层以 MCP 服务方式启动并切换为 http 模式，业务代码不变。这一取舍让课程演示零依赖，"
        "又保留了工程上的可扩展性。")

    r.h(3, "4.3.2  架构视图")
    r.p("逻辑视图见图 4-2（包图），开发视图见下表的目录结构，运行视图见图 4-5 与图 6-6（一次问答的运行期交互）。"
        "物理视图涉及部署环境，按课程要求在第 8 章留空。")
    r.table("开发视图：目录结构与职责", ["目录/文件", "职责"], [
        ["app/main.py", "FastAPI 入口，注册路由、挂载静态前端、启动时建表与写入演示数据"],
        ["app/config.py", "读取环境变量与 .env，集中管理数据库、模型、工具模式等配置"],
        ["app/db.py、app/models.py", "引擎与会话；19 张表模型"],
        ["app/security.py", "PBKDF2 口令散列、HMAC 令牌、角色守卫依赖"],
        ["app/routers/", "auth、portal、student、agent、teacher、admin、files 七组接口"],
        ["app/services/agent_orchestrator.py", "意图识别、处理器、复核策略"],
        ["app/services/mcp_adapter.py", "15 个工具适配、文件接管、调用日志、健康探测"],
        ["app/services/rules.py", "规则参数读取、档案→工具参数、风险分级"],
        ["app/services/llm.py", "可选大模型润色，失败即回落"],
        ["mcp_service/", "原始 MCP 工具服务（server、sheets、docs、data）"],
        ["web/", "门户与工作台页面、视图脚本、样式"],
        ["tests/", "接口测试、工具测试、规则测试"],
    ], chapter=4, widths=[6.2, 9.4], font=9)

    r.h(3, "4.3.3  质量属性设计")
    r.table("质量属性场景与设计策略", ["质量属性", "场景", "策略", "取舍"], [
        ["性能", "学生连续发起 3 次资格问答", "规则计算在本地完成；工具结果不重复计算；文件生成异步返回附件",
         "不引入缓存，避免陈旧数据误导判定"],
        ["安全性", "学生尝试访问他人文件或管理接口", "令牌 + 角色守卫 + 归属校验三重检查；越权写审计",
         "增加一次数据库查询，换取可追溯"],
        ["可修改性", "学院把名额从 8 改为 12、权重从 85/15 改为 80/20", "阈值与权重全部落在规则参数表，管理端可改",
         "参数分散在多表读取，需保证默认值完备"],
        ["可用性", "大模型超时或密钥失效", "关闭润色，返回规则文案；界面标注“规则判定”",
         "表达略生硬，但结论不受影响"],
        ["可测试性", "对判定逻辑做边界测试", "规则与意图识别为纯函数；工具层可注入假客户端",
         "需要在设计期就把依赖显式传入"],
        ["可追溯性", "复核争议时回溯当时结论", "任务保存输出快照；工具调用日志记录参数与耗时",
         "存储开销增加，通过保留期控制"],
    ], chapter=4, widths=[2.6, 4.6, 6.4, 3.6], font=9)

    r.h(3, "4.3.4  技术选型")
    r.table("技术选型与理由", ["选项", "候选", "选择", "理由"], [
        ["后端语言/框架", "FastAPI / Flask / Spring Boot", "FastAPI", "自带 OpenAPI 文档，异步支持好，类型提示友好，依赖少"],
        ["数据库", "SQLite / PostgreSQL / MySQL", "SQLite 默认，可切 PostgreSQL", "演示零依赖；模型不写方言 SQL，生产可平滑切换"],
        ["前端", "Vue/React 工程化 / 原生 ES Module", "原生 ES Module", "无需构建链，FastAPI 直接托管，降低演示失败风险"],
        ["智能层", "纯大模型 / 纯规则 / 规则 + 大模型润色", "规则为主 + 模型润色", "判定可复现、可测试，模型只改善表达"],
        ["工具协议", "直接函数调用 / MCP 协议", "MCP 协议 + 适配器", "工具可独立部署，协议标准化"],
        ["文件生成", "前端导出 / 后端生成", "后端 openpyxl + python-docx", "格式统一、可审计、便于接管下载"],
        ["测试", "手工 / unittest + coverage + Playwright", "三者结合", "单元与接口自动化保证回归，截图证明真实运行"],
    ], chapter=4, widths=[3.4, 5.0, 4.4, 6.0], font=9)

    r.h(2, "4.4  数据库设计")
    r.h(3, "4.4.1  ER 图转关系模式")
    r.p("把图 3-5 的 ER 图转换为 19 张关系表，全部满足第三范式：每个非主属性完全函数依赖于主键，且不存在传递依赖。"
        "例如学生档案表以 user_id 为主键兼外键，绩点、加分等属性只依赖该主键；政策条款表把“文号、版本”留在政策文件表，"
        "条款表只保留条款自身属性，避免“条款 → 文件 → 文号”的传递依赖。")
    r.table("关系模式（19 张表）", ["表名", "主键", "外键", "主要字段与约束"], [
        ["users", "id", "—", "username 唯一；role ∈ {student, teacher, admin}；active 默认 1"],
        ["student_profiles", "user_id", "user_id → users.id", "gpa、min_course_gpa、failed_courses、general_credits、math_gpa、dev_rank_percent、english_*、bonus_score、target_schools(JSON)"],
        ["policy_docs", "id", "—", "title、doc_no、version、status（draft/published）、effective_date"],
        ["policy_clauses", "id", "doc_id → policy_docs.id", "clause_id、title、text、tags(JSON)"],
        ["policy_notes", "id", "author_id", "title、category、summary、content、published、views"],
        ["announcements", "id", "—", "title、body、category、pinned、published"],
        ["school_infos", "id", "—", "name、level、major、deadline、note"],
        ["rule_configs", "key", "—", "value、label、group、updated_by"],
        ["settings", "key", "—", "value（模型与工具配置等）"],
        ["agent_sessions", "id", "user_id → users.id", "title、created_at、updated_at"],
        ["agent_messages", "id", "session_id → agent_sessions.id", "role、content、intent、tool_calls(JSON)、attachments(JSON)"],
        ["agent_tasks", "id", "user_id → users.id", "type、status、risk_level、needs_review、input_json、output_json、error"],
        ["tool_call_logs", "id", "task_id", "tool、args(JSON)、ok、duration_ms、summary、error"],
        ["review_tasks", "id", "task_id → agent_tasks.id", "type、priority、status、conclusion、comment、student_id、reviewer_id"],
        ["material_items", "id", "user_id → users.id", "name、priority（P0/P1/P2）、status、note"],
        ["applications", "id", "user_id → users.id", "school、major、level、deadline、camp_status、pre_status、system_status、material_status"],
        ["generated_files", "id", "user_id → users.id", "filename、tool、size、download_url、created_at"],
        ["notifications", "id", "user_id → users.id", "title、body、read、created_at"],
        ["audit_logs", "id", "user_id", "action、target、detail、ip、created_at"],
    ], chapter=4, widths=[3.6, 2.2, 3.8, 6.8], font=8)
    r.p("范式检查的两个具体例子：一是材料项表最初把“材料模板说明”也放在材料行里，导致同一材料在不同学生记录中重复存储说明文字，"
        "属于对主键的部分依赖之外的数据冗余，改为模板单独维护；二是复核任务表最初保存了学生姓名与绩点副本，"
        "属于传递依赖（复核任务 → 学生 → 绩点），改为只保存 student_id 与结论快照 JSON，"
        "快照字段是有意为之的“历史留痕”，与规范化并不冲突。")

    r.h(3, "4.4.2  Agent 会话与记忆数据结构")
    r.table("Agent 会话与记忆结构", ["表", "作用", "关键字段", "设计说明"], [
        ["agent_sessions", "会话容器", "id、user_id、title", "一个学生会话可多次追问，按更新时间排序"],
        ["agent_messages", "对话消息", "role（user/agent）、content、intent、tool_calls、attachments",
         "tool_calls 与 attachments 用 JSON 数组保存，前端据此渲染工具标签与附件卡片"],
        ["agent_tasks", "一次任务的执行记录", "type、status、risk_level、input_json、output_json",
         "input/output 为快照，用于复核与追溯；status 反映状态机迁移"],
        ["tool_call_logs", "工具调用明细", "tool、args、ok、duration_ms、summary、error",
         "与任务解耦，同一任务可有多条；测试与统计均基于此表"],
    ], chapter=4, widths=[3.2, 3.0, 5.4, 6.0], font=8.5)
    r.p("这里的“记忆”不是向量记忆，而是可审计的结构化记忆：Agent 不把上一轮的自由文本当作事实来源，"
        "而是每轮重新读取数据库中的档案与任务状态，避免模型幻觉进入判定链路。")

    r.h(3, "4.4.3  数据访问层与业务逻辑分离")
    r.p("所有 SQL 都通过 SQLAlchemy 会话完成，路由层只处理参数与权限，业务层只处理规则与编排，二者都不拼接 SQL 字符串。"
        "数据库连接串由环境变量注入，模型定义中不出现方言特有类型，因此 SQLite 与 PostgreSQL 可以共用同一套模型与查询。")

    r.h(2, "4.5  接口设计")
    r.p("接口统一返回 JSON，认证接口返回令牌，其余接口要求 Authorization 头。错误遵循“HTTP 状态码 + 业务提示”的双层约定，"
        "前端根据状态码做统一提示。")
    r.table("关键接口输入输出（节选）", ["接口", "输入", "输出", "主要错误"], [
        ["POST /api/auth/login", "{username, password}", "{token, user:{id, role, name}}", "401 口令错误；403 账号停用"],
        ["GET /api/student/eligibility", "—", "{result:{eligible_basic, items[], failed_critical[]}}", "401/403"],
        ["POST /api/student/transcript", "{text}", "{result:{course_count, weighted_gpa, summary_for_check_eligibility}}", "400 文本为空或无法解析"],
        ["POST /api/agent/chat", "{content, session_id?}", "{reply, intent, tool_calls[], attachments[], needs_review, review_id}", "400 内容为空；502 工具异常（降级后仍 200）"],
        ["POST /api/agent/sessions/{id}/actions", "{action, params}", "{reply, attachments[]}", "400 动作不存在；403 非本人会话"],
        ["POST /api/teacher/reviews/{id}/decision", "{decision, conclusion, comment}", "{review:{status, conclusion}}", "403 非老师；404 任务不存在"],
        ["PUT /api/admin/rules", "{values:{key:value}}", "{items[]}", "400 非法值；403 非管理员"],
        ["GET /api/files/{id}", "—", "文件流（Content-Disposition）", "401 未登录；403 非本人；404 文件缺失"],
    ], chapter=4, widths=[4.6, 4.0, 5.0, 4.4], font=8.5)


def chapter5(r: Report):
    r.h(1, "5  详细设计")

    r.h(2, "5.1  核心类详细设计")
    r.p("表 5-1 给出核心类的属性（含类型与可见性）与方法签名，方法职责与实现保持一致，可直接对照源码阅读。")
    r.table("核心类详细设计", ["类", "属性（可见性 名称: 类型）", "方法（签名与职责）"], [
        ["AgentOrchestrator", "- db: Session\n- adapter: MCPAdapter\n- policy: ReviewPolicy",
         "+ handle(text, user): AgentReply —— 编排入口，串联识别、执行、复核\n"
         "- classify(text): str —— 意图识别\n- require_params(intent): list —— 缺失参数清单\n"
         "- dispatch(intent, ctx): None —— 分发到处理器\n- maybe_review(ctx, risk): int —— 生成复核任务"],
        ["AgentContext", "+ db / user / session / task\n+ text / params\n+ tool_results: list\n+ attachments: list",
         "+ profile: StudentProfile —— 懒加载档案\n+ call(tool, args): dict —— 调用工具并登记附件"],
        ["MCPAdapter", "- client: IToolClient\n- db: Session\n- files_dir: Path",
         "+ call(tool, args, user, task_id): dict —— 统一调用、计时、写日志\n"
         "+ takeover(result): GeneratedFile —— 接管文件并改写下地址\n+ health(): dict —— 工具健康探测"],
        ["LocalToolClient / HttpToolClient", "- registry: dict / - url: str, timeout: int",
         "+ call(tool, args): ToolResult —— 进程内调用 / MCP 协议调用"],
        ["ReviewPolicy", "- sensitive: set[str]\n- risk_min: str",
         "+ should_review(intent, risk): bool —— 是否必须人工\n+ priority(risk): str —— P0/P1/P2"],
        ["RuleConfigService（rules 模块）", "- defaults: dict",
         "+ value(db, key) / float(db, key) / int(db, key) —— 读参数带兜底\n"
         "+ profile_to_tool_args(profile): dict —— 档案转工具参数\n+ risk_level_of(...): str —— 风险分级"],
        ["StudentProfile（实体）", "- gpa: float\n- failed_courses: int\n- target_schools: Text(JSON)",
         "+ targets(): list —— 解析目标院校"],
        ["ReviewTask（实体）", "- priority: str\n- status: str\n- conclusion: str",
         "+ decide(decision, comment) —— 写入结论与处理人\n+ is_pending(): bool"],
    ], chapter=5, widths=[4.0, 5.2, 8.4], font=8.5)

    r.h(2, "5.2  程序流程图与 N-S 图")
    r.p("图 5-1 是资格判定与复核生成的程序流程图，包含两个判断节点与三条汇合路径；图 5-2 是排名测算的 N-S 图，"
        "用顺序、选择、循环三种结构描述权重归一化、合法性校验、排序与擦边分析。")
    r.figure("fig08_flow_eligibility.png", "资格判定与复核生成程序流程图", chapter=5, width_cm=13.5)
    r.figure("fig09_ns_rank.png", "排名测算 N-S 图", chapter=5, width_cm=14.5)

    r.h(2, "5.3  关键加工伪代码（PDL）")
    r.p("以下伪代码与源码保持同构，省略了日志与异常包装，用于说明判定与编排的核心逻辑。")
    r.p("**（1）意图识别**：按“越具体越靠前”的顺序匹配规则，保证“材料清单文件”不会被识别成“材料核对”。", indent=True)
    r.code("""FUNCTION classify(text):
    t ← trim(lower(text))
    IF t = "" THEN RETURN "general"
    FOR EACH (intent, pattern) IN INTENT_PATTERNS:      # 具体意图在前
        IF regex_search(pattern, t) THEN RETURN intent
    RETURN "general"
END""")
    r.p("**（2）资格判定**：先做关键项，再做软性项；任何关键项不通过即结论“暂不符合”，并记录失败项用于复核优先级。")
    r.code("""FUNCTION check_eligibility(args):
    items ← []; failed_critical ← []; failed_soft ← []; warnings ← []
    COMPARE avg_gpa WITH gpa_threshold:                  # 关键项
        IF avg_gpa < threshold THEN failed_critical.append("平均学分绩点")
    COMPARE failed_courses WITH 2:  IF > 2 THEN failed_critical.append("不及格门数")
    COMPARE general_credits WITH 10: IF < 10 THEN failed_critical.append("公选课学分")
    COMPARE dev_rank_percent WITH 60: IF > 60 THEN failed_critical.append("测评排名")
    IF integrity_ok = FALSE THEN failed_critical.append("诚信记录")
    IF english_score < english_threshold THEN failed_soft.append("外语水平")   # 软性
    IF math_gpa = 0 THEN warnings.append("高等数学绩点")                        # 待补
    eligible ← (failed_critical = ∅)
    conclusion ← eligible ? "符合推免基本条件" : "暂不符合推免基本条件"
    RETURN {items, eligible_basic: eligible, failed_critical, failed_soft, warnings, conclusion}
END""")
    r.p("**（3）复核转办**：把“是否必须人工”的判断集中在策略函数，流程代码只调用一次。")
    r.code("""FUNCTION maybe_review(ctx, risk):
    IF NOT policy.should_review(ctx.task.type, risk) THEN RETURN NULL
    IF exists_pending_review(ctx.task) THEN RETURN existing.id          # 不重复建单
    review ← ReviewTask(task_id=ctx.task.id, student_id=ctx.user.id,
                        priority=policy.priority(risk), status="pending")
    save(review); ctx.task.status ← "needs_review"; ctx.task.needs_review ← TRUE
    notify_teacher(review); audit("create_review", review.id)
    RETURN review.id
END""")

    r.h(2, "5.4  Agent 状态图与决策设计")
    r.p("Agent 的状态机体现“感知—决策—行动”循环：感知阶段读取文本与档案；决策阶段识别意图、校验参数、选择工具；"
        "行动阶段调用工具、解释结论、交付文件；随后进入风险分级，决定直接答复还是转人工复核，如图 5-3 所示。")
    r.figure("fig18_state.png", "Agent 状态图（感知—决策—行动循环）", chapter=5)
    r.p("复核策略的具体口径见表 5-2。策略的目标是“让 Agent 做它擅长且可验证的事，把需要担责的结论留给人”。")
    r.table("复核策略表", ["意图", "默认风险", "是否强制复核", "优先级", "理由"], [
        ["资格判定 eligibility", "high/medium", "是", "P0（关键项不通过）/ P1（边缘）", "结论直接影响学生决策，必须由老师签署"],
        ["风险扫描 risk", "high", "是（存在高风险项时）", "P0", "涉及是否放弃申请，属重大建议"],
        ["材料核对 material", "medium", "否（缺 P0 材料时提示）", "P1", "缺项可由学生自行补齐，老师抽检"],
        ["个人陈述 statement", "medium", "是", "P1", "陈述定稿需人工把关表达与事实"],
        ["政策问答 policy_qa", "low", "否", "—", "只引用条款原文，可追溯"],
        ["排名测算 rank", "low", "否", "—", "结果为模拟，附免责声明"],
        ["成绩单解析 transcript", "low", "否", "—", "解析结果写回档案，学生可复核"],
    ], chapter=5, widths=[3.8, 2.4, 3.6, 3.6, 4.2], font=9)

    r.h(2, "5.5  异常与边界处理")
    r.table("异常场景与降级策略", ["异常场景", "检测方式", "降级动作", "用户可见结果"], [
        ["大模型超时/未配置", "调用异常或 enabled=false", "跳过润色，使用规则文案", "答复正常，界面标注“规则判定”"],
        ["MCP 工具调用异常", "适配器捕获异常，ok=false", "返回政策条款与人工建议，记录 error", "提示“工具暂不可用”，不编造数字"],
        ["工具返回空结果", "结果字段为空", "提示换关键词或补档案", "给出可执行的下一步"],
        ["参数缺失", "参数校验不通过", "追问缺失字段（最多两轮）", "列出缺哪几项，引导去“我的档案”"],
        ["文件生成失败", "工具返回 error", "回复文字版结论，不提供附件", "说明失败原因并建议重试"],
        ["重复发起复核", "存在同任务的 pending 复核", "不重复建单", "提示“已有复核中，请等待老师处理”"],
        ["越权访问文件", "归属校验失败", "返回 403 并写审计", "提示无权限"],
        ["并发修改规则", "参数值非法（权重和为 0 等）", "拒绝保存并返回 400", "提示合法取值范围"],
    ], chapter=5, widths=[3.4, 4.4, 4.6, 5.0], font=9)
    r.p("在测试阶段发现并修复了一个真实缺陷：风险扫描处理器把档案参数整体传给 risk_scan_application，"
        "其中包含该工具不接受的 is_fresh_graduate 与 is_ordinary_undergrad，导致每次风险扫描都因 TypeError 降级为“工具失败”。"
        "修复方式是在装配前剔除工具不接受的参数，并新增一条接口用例（TC-28）锁定该行为。该缺陷记录见 7.5 节。")

    r.h(2, "5.6  界面设计与交互")
    r.table("主要界面与交互设计", ["界面", "主要控件", "交互与确认机制"], [
        ["公共门户", "公告列表、政策库卡片、院校信息表、登录/注册按钮", "未登录只能浏览；点击需要权限的内容弹出登录框"],
        ["学生概览", "完整度环形、材料进度、待复核卡片、时间节点", "关键数值来自接口，卡片可跳转到对应页面"],
        ["智能问答", "会话列表、输入框、快捷动作、工具标签、附件卡片", "工具标签可展开查看原始 JSON；敏感结论提示“已提交复核”"],
        ["资格自评", "判定项表格（状态着色）、结论卡、依据折叠面板", "结论处提供“查看复核进度”，避免学生误解为最终结论"],
        ["排名测算", "名额输入、权重展示、排名表格、擦边建议", "本人行高亮；表格下方固定免责声明"],
        ["材料清单", "P0/P1/P2 分组、状态勾选、生成清单按钮、风险扫描入口", "勾选即保存；风险扫描跳转问答并自动发起"],
        ["成绩单解析", "多行文本框、解析按钮、结果表、写回档案确认", "解析结果需学生点击“写回档案”才落库"],
        ["老师复核列表", "状态筛选、优先级徽标、任务卡片", "按 P0/P1 排序，超过时限标红"],
        ["复核详情弹窗", "档案表、任务快照、材料、院校、工具日志、结论表单", "必须填写结论才能提交；退回需写意见"],
        ["管理端规则参数", "分组参数表、输入校验、保存按钮", "保存即写审计；非法值前端与后端双重拦截"],
        ["MCP 工具测试", "工具下拉、参数编辑、执行按钮、结果 JSON", "执行结果原样展示，便于排查工具与配置问题"],
    ], chapter=5, widths=[3.0, 6.0, 6.4], font=9)
    r.p("Agent 交互界面的关键设计是“让过程可见”：每条答复下都挂着工具标签，点开可以看到工具名、耗时与原始返回；"
        "涉及复核的答复会显式提示“已提交老师复核”，并在学生端“复核与通知”中持续可见，避免学生把 Agent 的初筛当成最终结论。")

    r.h(2, "5.7  关键算法与复杂度")
    r.table("关键算法与复杂度", ["算法", "时间复杂度", "空间复杂度", "说明"], [
        ["加权绩点计算", "O(n)，n 为课程数", "O(1)", "一次遍历累加学分与学分×绩点"],
        ["资格判定", "O(1)", "O(1)", "固定 11 项条件，与数据规模无关"],
        ["排名测算", "O(n log n)", "O(n)", "合法性校验 O(n)，排序 O(n log n)，擦边分析 O(slots)"],
        ["成绩单解析", "O(m)，m 为文本行数", "O(k)，k 为课程数", "逐行正则匹配，兼容空格/竖线/“绩点”前缀"],
        ["风险扫描", "O(n·log n)（日期排序）", "O(n)", "截止时间排序后按 3/7/14 天分档"],
        ["意图识别", "O(p)，p 为规则数（14）", "O(1)", "正则匹配，最坏情况遍历全部规则"],
        ["政策检索", "O(c)，c 为条款数（9）", "O(1)", "关键词倒排 + 字段加权打分"],
        ["综合分排序稳定性", "O(n log n)", "O(n)", "三级排序键（综合分、绩点、姓名）保证同分可复现"],
    ], chapter=5, widths=[3.8, 4.0, 3.4, 4.6], font=9)

    r.h(2, "5.8  设计模式应用")
    r.table("设计模式应用说明", ["模式", "应用位置", "解决的问题", "不采用会更糟的地方"], [
        ["适配器 Adapter", "MCPAdapter + LocalToolClient / HttpToolClient", "屏蔽进程内调用与 MCP 协议调用的差异，统一异常、耗时与日志", "每个处理器都要写两套调用代码"],
        ["策略 Strategy", "ReviewPolicy", "把“是否人工复核、优先级”从流程中独立出来", "流程里塞满 if-else，改口径要改多处"],
        ["模板方法", "文件生成工具族（生成 → 落盘 → 返回元数据）", "Excel/Word 生成共用骨架，差异在内容组装", "7 个生成工具重复实现落盘与元数据"],
        ["数据传送对象（DTO）", "ToolResult、AgentReply、统一序列化器", "跨层传递结构化结果，避免字典键名漂移", "前端与后端字段对不上"],
        ["外观 Facade", "routers 层对 services 的聚合", "页面只依赖少量接口，不关心内部编排", "前端要串多个内部接口"],
        ["状态机（简化实现）", "AgentTask.status 的迁移", "把任务生命周期显式化，支撑复核与追溯", "用布尔标志组合表达状态，难以排查"],
    ], chapter=5, widths=[3.2, 5.2, 7.0, 5.0], font=8.5)
    r.p("也有模块刻意**没有**使用模式：例如规则参数读取只是三个小函数（value/float/int），"
        "引入配置工厂或依赖注入容器反而增加理解成本；再如前端视图采用直接的函数渲染，没有引入状态管理框架，"
        "因为页面状态简单、数据来自单一接口。判断标准是“模式是否消除了真实的重复或变化点”，而不是是否显得工程化。")

    r.h(2, "5.9  对象创建、持久化与生命周期")
    r.p("所有实体对象由 SQLAlchemy 会话创建并持久化，业务代码不手工拼 SQL。一次问答的对象生命周期是："
        "请求进入 → 创建或复用 AgentSession → 创建 AgentTask（状态 created）→ 处理器更新状态为 running → "
        "调用工具并写 ToolCallLog → 生成结论写入 output_json 并置为 answered 或 needs_review → "
        "若需复核则创建 ReviewTask → 老师决策后更新 ReviewTask 与 AgentTask，并生成 Notification。"
        "会话与消息采用级联删除（删除会话即删除消息），而任务、工具日志与复核记录**不随会话删除**，"
        "以保证审计链完整。")
