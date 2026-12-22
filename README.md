# 矿大升学指导与推免服务平台

中国矿业大学升学指导与推免业务的一体化工作台：公共门户 + 学生工作台 + 升学指导老师工作台 + 系统管理后台，
以原有「矿大保研 Agent」的 15 个 MCP 工具作为智能执行层 —— **程序做判定与出文件，Agent 做理解与串联，政策老师做最终复核**。

- 前端：原生 ES Module + CSS（无需构建，FastAPI 直接托管）
- 后端：FastAPI + SQLAlchemy（默认 SQLite，可切 PostgreSQL）
- 智能层：MCP 工具适配（local 进程内 / http 独立服务）+ 规则编排 + 可选大模型润色
- 部署：Docker Compose（web + mcp + postgres）或 VSCode 本地一键启动

---

## 一、功能地图

### 公共门户（访客）
政策公告、政策库（条款原文 + 文号）、升学指南、院校信息与截止时间、公开问答示例、使用说明、登录 / 注册。

### 学生工作台
| 模块 | 说明 |
|---|---|
| 概览 | 档案完整度、材料进度、待复核、关键时间节点、最近文件 |
| 我的档案 | 绩点、单门最低绩点、挂科数、公选学分、高数绩点、测评排名、英语、加分、排名、目标院校 |
| 智能问答 | Agent 会话，工具调用标签可展开查看原始 JSON，文件在消息内直接下载 |
| 资格自评 | 逐条判定 7 项基本条件，输出达标情况与依据，自动生成复核任务 |
| 排名测算 | 按名额与权重测算综合分排名、入围线、擦边学生提分空间，可导出 Excel |
| 材料清单 | P0/P1/P2 三档、状态勾选、生成清单文件、材料与时间风险扫描 |
| 成绩单解析 | 粘贴成绩单 → 加权绩点 / 最低单科 / 不及格门数，自动写回档案 |
| 申请追踪 | 夏令营 / 预推免 / 推免系统 / 材料状态维护，截止时间倒计时 |
| 文件中心 | 所有生成的 Excel / Word 归档下载 |
| 复核与通知 | 老师结论、意见、确认已知悉；站内通知 |

### 升学指导老师工作台
待复核任务（按优先级排序，详情含学生档案、任务快照、材料、院校、工具调用日志）→ 复核通过 / 退回补充 / 不通过；
学生申请查看；政策解读与升学指南维护；学生问答与 Agent 建议查看；学生汇总与复核汇总导出 Excel。

### 系统管理后台
系统概览、用户与角色（停用 / 重置密码）、政策库与版本（草稿 / 发布 / 新版本 / 条款编辑）、
规则参数（绩点权重、加分权重、名额、门槛、复核策略）、文件模板、MCP 与模型服务配置及工具测试、
审计日志、运行状态与工具调用统计、数据备份下载。

---

## 二、Agent 在业务流程中的位置

```
学生问题 / 档案 / 成绩单 / 材料 / 截止时间
        │
        ▼
┌─────────────────────────────────────────────┐
│  Agent 编排层（app/services/agent_orchestrator.py） │
│  1 意图识别（政策/资格/排名/材料/风险/成绩单/文书/表格）│
│  2 参数校验（缺什么先追问，不猜数据）              │
│  3 工具选择与串联（单工具 / 多工具链）              │
│  4 结论解释 + 文件交付 + 审计留痕                  │
│  5 风险分级 → 生成 ReviewTask 转人工               │
└─────────────────────────────────────────────┘
        │  MCPAdapter（local / http 双模式）
        ▼
15 个 MCP 工具（规则计算、政策检索、Excel/Word 生成）
        │
        ▼
政策老师复核（资格结论 / 风险等级 / 陈述定稿）→ 学生确认
```

**人工确认边界**：资格结论、风险等级、个人陈述定稿不由 Agent 直接决定，一律写入复核队列；
管理员只维护配置，不替老师做业务结论。

**可信性设计**：未配置大模型时，意图识别、工具参数、结论文案全部由规则代码生成，可复现、可测试；
配置 `LLM_API_KEY` 后，大模型只负责润色表达，数字与条款仍来自工具返回值。

---

## 三、目录结构

```
cumt-platform/
├── app/
│   ├── main.py               # FastAPI 入口（挂载 API 与静态前端）
│   ├── config.py             # 环境变量与 .env 读取
│   ├── db.py / models.py     # 引擎、13 张业务表
│   ├── security.py           # PBKDF2 口令 + HMAC 令牌 + 角色守卫
│   ├── serializers.py        # 统一输出结构
│   ├── seed.py               # 演示数据（账号/政策/材料/复核/任务）
│   ├── routers/              # auth portal student agent teacher admin files
│   └── services/
│       ├── mcp_adapter.py    # 15 工具适配、文件接管、调用日志、健康探测
│       ├── agent_orchestrator.py  # 意图识别 + 处理器 + 复核策略
│       ├── rules.py          # 档案→工具参数、规则参数、风险分级
│       ├── llm.py            # 可选大模型润色
│       ├── notify.py / audit.py / materials.py
├── mcp_service/              # 原始 MCP 工具服务（server/sheets/docs/data）
├── web/
│   ├── index.html            # 公共门户
│   ├── app.html              # 工作台外壳
│   └── assets/{css,js}       # core/ui/state + student/agent/teacher/admin 视图
├── scripts/                  # start.ps1 / start_mcp.ps1
├── docker-compose.yml        # web + mcp + postgres
├── Dockerfile
├── run.py
└── .vscode/                  # 调试配置与任务
```

---

## 四、本地启动（VSCode）

### 1. 安装依赖

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### 2. 启动

- 方式 A：VSCode「运行和调试」选择 **启动平台（8080）**，或直接 `python run.py`
- 方式 B：终端 `.\scripts\start.ps1`
- 方式 C：`docker compose up -d --build`（含 PostgreSQL 与独立 MCP 服务）

访问 <http://127.0.0.1:8080> 。首次启动自动建表并写入演示数据（SQLite：`data/platform.db`）。

### 3. 演示账号

| 角色 | 用户名 | 密码 | 说明 |
|---|---|---|---|
| 学生 | `student` | `123456` | 张明，安全工程，档案已填好 |
| 学生（同专业对比） | `student2` … `student10` | `123456` | 用于排名测算样本 |
| 升学指导老师 | `teacher` | `123456` | 王老师，待复核任务已就绪 |
| 系统管理员 | `admin` | `123456` | 教务部 |

> 演示数据仅在首次启动（用户表为空）时写入。重置演示：停止服务后删除 `data/platform.db` 与 `data/files/` 再启动。

---

## 五、演示脚本（约 8 分钟）

**学生端**
1. `student` 登录 → 概览查看完整度、材料进度与最近复核。
2. 智能问答发送「我的绩点 3.42，符合推免资格吗？」→ 工具标签显示 `check_eligibility`，回复含逐项判定表，提示已提交复核。
3. 点快捷动作「资格自评表」→ 下载 Excel（两个工作表：资格自评、条款依据）。
4. 「排名测算」输入名额 8 → 表格高亮本人位次、入围线与擦边提分建议。
5. 「成绩单解析」粘贴几行课程 → 加权绩点写回档案；「申请追踪」改状态、看倒计时。

**老师端**
6. `teacher` 登录 → 待复核任务按 P0 排序 → 打开任务查看档案、快照、材料与工具日志 → 填写结论并「复核通过」。
7. 学生端「复核与通知」出现结论与意见，可点「确认已知悉」。

**管理员端**
8. `admin` 登录 → 系统概览看工具成功率 → 规则参数改名额/权重并保存 → MCP 与模型页测试 `search_policy` → 运行状态页执行备份并下载。

---

## 六、MCP 集成方式

| 模式 | 配置 | 适用 |
|---|---|---|
| local | `MCP_MODE=local` | 本地演示，进程内直接调用工具函数，零网络依赖 |
| http | `MCP_MODE=http`、`MCP_URL=http://mcp:8000/mcp` | Docker / 独立部署，走 MCP 协议 |

两种模式下，平台都会**接管生成文件**：从 MCP 生成目录读取（http 模式下回源下载）→ 落库 `generated_files` →
把 `download_url` 改写为平台鉴权下载接口 `/api/files/{id}`，学生只能下载自己的文件，老师与管理员可查看全部。

工具清单（15 个）：`search_policy`、`check_eligibility`、`calc_weighted_gpa`、`parse_transcript`、
`calc_recommend_rank`、`material_checklist`、`risk_scan_application`、`interview_questions`、
`export_table`、`generate_eligibility_report`、`generate_material_checklist_file`、`generate_interview_sheet`、
`generate_application_tracker`、`generate_personal_statement_docx`、`export_docx`。

---

## 七、主要接口

| 分组 | 路径 | 说明 |
|---|---|---|
| 认证 | `POST /api/auth/login`、`POST /api/auth/register`、`GET /api/auth/me` | 登录 / 注册 / 当前用户 |
| 门户 | `GET /api/portal/overview`、`/policies`、`/notes`、`/schools` | 公共内容 |
| 学生 | `GET /api/student/overview`、`PUT /profile`、`POST /transcript`、`GET /eligibility`、`/materials`、`/applications`、`/reviews`、`/files` | 工作台数据 |
| Agent | `POST /api/agent/chat`、`/sessions/{id}/messages`、`/sessions/{id}/actions`、`GET /api/agent/tools` | 问答与快捷动作 |
| 老师 | `GET /api/teacher/reviews`、`POST /api/teacher/reviews/{id}/decision`、`/students`、`/notes`、`/export` | 复核与导出 |
| 管理 | `GET /api/admin/overview`、`/users`、`/policies`、`/rules`、`/mcp`、`/audit`、`/system`、`POST /backup` | 配置与运维 |
| 文件 | `GET /api/files/{id}` | 鉴权下载 |

完整交互式文档：<http://127.0.0.1:8080/docs>

---

## 八、测试与可验证证据

- 规则计算（绩点、资格判定、排名、风险）与权限控制不依赖大模型，可独立调用接口测试。
- 工具调用全部写入 `tool_call_logs`，含参数、耗时、成功与否，可在老师端与管理端查看。
- 关键动作（登录、Agent 调用、复核决定、配置变更、备份）写入 `audit_logs`，管理端可筛选检索。
- 建议对比实验：同一批 10–20 条条件，比较「纯大模型回答」与「平台 Agent + MCP 工具」的判定一致率、
  是否附条款依据、是否产出可下载文件。

---

## 九、与软件工程课程的对应

- 过程模型：增量模型 + 原型验证（门户原型 → 学生端 → 复核闭环 → 管理配置）
- 结构化分析：顶层 / 0 层 / 1 层 DFD（登录、档案、资格判定、复核、文件），数据字典，ERD（13 张表）
- 面向对象分析：学生 / 老师 / 管理员 / 访客 + Agent 参与者，用例图与用例规约（资格自评、复核、文件生成）
- 概要设计：分层架构（表示层 / 接口层 / 服务层 / 工具适配层 / 数据层），包图、设计类图、顺序图、部署图
- 详细设计：Agent 意图判定与状态机（created → collecting → running → needs_review → reviewed）、
  复核策略、适配器模式（local/http）、模板方法（文件生成）
- 测试：规则模块白盒测试（边界值：绩点 3.00、挂科 2/3、公选 9/10）、接口黑盒测试、Agent 失败降级与转人工测试
- 部署：Docker Compose（web + mcp + postgres）+ 演示地址 + 测试账号

---

## 十、边界说明

- 政策依据《中国矿业大学免试硕士研究生推荐办法（修订）》（中矿大教字〔2021〕19 号）整理，
  最终以教务部与学院当年实施细则为准；所有判定与表格均带免责声明。
- 排名测算为按可配置权重的模拟结果，不代表学校正式排名。
- 面试题库仅供练习。
- 平台不采集真实成绩单原件，学生粘贴的文本仅用于解析与自查。
