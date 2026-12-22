# 矿大保研综合助手 · 外部 MCP 工具服务（15 个工具）

把「大模型写文本」升级成「程序做判定 / 出文件，大模型做解释」。平台通过 MCP 协议导入后，可以在工作流里像官方插件一样调用；生成的 Excel 表格和 Word 文档直接给下载链接，学生在对话里点开就能用。

## 一、工具清单

### 计算与判定（原 5 个）

| 工具名 | 做什么 |
|---|---|
| `calc_weighted_gpa` | 按 `Σ(学分×绩点)/Σ学分` 算加权绩点，判断是否 ≥3.00、单科是否 ≥1.00 |
| `check_eligibility` | 规则引擎逐条判定推免基本资格，输出 JSON：结论、不通过项、风险项、每条依据条款 |
| `material_checklist` | 传入已有材料，返回缺失清单与 P0/P1/P2 优先级 |
| `search_policy` | 政策条款关键词精确检索，返回条款原文与文号 |
| `interview_questions` | 按类别从面试题库抽题并附答题提示 |

### 生成表格 / 文件（新增 5 个）

| 工具名 | 产出物 | 说明 |
|---|---|---|
| `export_table` | 任意数据的 `.xlsx` 或 `.csv` | 通用表格导出：传 `title + columns + rows`，返回下载链接 + Markdown 预览；xlsx 带标题行、深色表头、斑马纹、冻结首行、自动筛选、自适应列宽 |
| `generate_eligibility_report` | `推免资格自评表_日期.xlsx` | 两个工作表：「资格自评」（检查项 / 政策要求 / 实际情况 / 判定 / 依据条款 / 建议，判定按通过绿、不通过红着色）+「条款依据」政策原文 |
| `generate_material_checklist_file` | `推免材料准备清单_日期.xlsx` | 每项材料带 已有/待准备 状态、□ 勾选栏、P0–P2 优先级着色、办理说明，可直接打印 |
| `generate_interview_sheet` | `推免面试题练习表_日期.xlsx` | 题目 + 答题提示 + 留空的「我的回答要点 / 自评 1-5 / 复习备注」三列，另附「答题方法」页（STAR 法则等） |
| `generate_application_tracker` | `推免院校申请追踪表_日期.xlsx` | 「申请追踪」：8 行空白记录，院校层次、夏令营/预推免结果、推免系统状态、材料状态均带下拉选项；「推免时间线」：5 个阶段 + 状态下拉 |

### 生成 Word 文档（新增 2 个）

| 工具名 | 产出物 | 说明 |
|---|---|---|
| `generate_personal_statement_docx` | `推免个人陈述_姓名_日期.docx` | 传入姓名、专业、绩点、排名、英语、获奖、科研、目标院校/专业等，自动生成含称呼、学业基础、科研与竞赛、综合素质、报考动机与规划、结语、此致敬礼、落款的完整初稿；版式：宋体小四、1.5 倍行距、首行缩进 2 字符、黑体小标题、页脚提示；同时返回 4 条修改建议 `tips` |
| `export_docx` | `<标题>_日期.docx` | 把大模型或用户给的任意文本导出成规范 Word：`# 标题` 一级标题、`## 标题` 二级标题、`- ` 列表、普通段落自动首行缩进，适合把 DRAFT 分支的大模型成稿直接变成可下载文件 |

所有文件类工具返回 JSON，包含 `file_name`、`download_url`、关键摘要和 `note`（提示大模型在回答里给出链接）。

### 推免业务增强（新增 3 个）

| 工具名 | 做什么 |
|---|---|
| `calc_recommend_rank` | 推免综合排名测算：按“绩点×权重（默认85%）+综合加分×权重（默认15%）”计算综合分并排序；传 `slots`（名额）后标注预计入围/擦边候补/竞争激烈，并给出擦边学生“还差多少加分可追平”的量化建议，权重可配置 |
| `risk_scan_application` | 申请材料与时间风险扫描：截止时间倒计时（≤3天高/≤7天中/≤14天低）、P0/P1/P2 材料缺口、多校考核时间冲突、资格门槛未达标项，输出按高/中/低排序的风险清单与处理动作 |
| `parse_transcript` | 成绩单文本解析：粘贴每行“课程名 学分 绩点”（支持空格/竖线/逗号、学分绩点标签、带序号等格式），自动识别课程并计算加权绩点、最低单科绩点、不及格门数、通识公选学分、高数绩点，输出可直接传给 `check_eligibility` 的参数摘要 |

## 二、目录

```
cumt-tuimian-mcp/
├── server.py          # MCP 服务（15 个工具 + /files 下载路由；SSE / Streamable HTTP / stdio）
├── sheets.py          # Excel 工作簿构造与样式
├── docs.py            # Word 文档构造（个人陈述 / 通用文本导出）
├── data.py            # 政策条款 / 材料清单 / 面试题库（改这里就能换内容）
├── requirements.txt   # mcp>=1.9.0, openpyxl>=3.1.0, python-docx>=1.1.0
├── Dockerfile
└── README.md
```

## 三、启动

```bash
pip install -r requirements.txt
python server.py                                           # 默认 SSE，0.0.0.0:8000，路径 /sse
python server.py --transport streamable-http --port 8000   # Streamable HTTP，路径 /mcp
```

Docker：

```bash
docker build -t cumt-tuimian-mcp .
docker run -d --name tuimian-mcp -p 8000:8000 --restart unless-stopped \
  -e MCP_PUBLIC_BASE_URL=https://你的对外地址 cumt-tuimian-mcp
```

### 下载链接的域名（重要）

生成文件后返回的 `download_url` 形如 `http://<地址>/files/<id>.xlsx`。服务默认用「平台访问 MCP 时请求头里的 Host」拼地址：

- 平台用 `http://校内IP:8000/sse` 访问，链接就是 `http://校内IP:8000/files/...xlsx`（校内学生可直接打开）；
- 如果平台走的是内网别名或隧道、导致拼出来的地址学生打不开，启动前设置环境变量 `MCP_PUBLIC_BASE_URL` 为对外可达地址即可强制覆盖。

生成的文件保存在 `generated/` 目录，下载链接 48 小时内有效，自动清理旧文件；不需要数据库。

## 四、平台接入与工作流接法

1. 平台「工具 / MCP」添加上外部 MCP，URL 填 `http://<校内IP或隧道域名>:8000/sse`（或 `.../mcp`）；JSON 配置模板：
   ```json
   {"mcpServers": {"cumt-tuimian-tools": {"type": "sse", "url": "http://<IP>:8000/sse"}}}
   ```
2. 导入成功应看到 15 个工具。
3. 工作流接法（建设中的「矿大保研综合agent」）：`开始 → Agent智能决策_1（ReACT，支持 MCP Tools）→ 结束`。Agent 节点模型选择 GLM-5.2（DeepSeek-V4-Pro / Spark-X2.6 在本平台 ReACT 模式下会报推理格式错误），在自定义 MCP 服务器地址填 `http://<本机局域网IP>:8000/sse`，输入引用开始节点的 `AGENT_USER_INPUT`，输出接到结束节点。
4. 演示建议用这几个问题（都能直接产出文件）：
   - “帮我做一张推免时间规划表，列出大三下到十月的任务” → `export_table`
   - “按我的成绩帮我生成推免资格自评表” → `generate_eligibility_report`
   - “我只有成绩单、身份证，帮我生成材料准备清单” → `generate_material_checklist_file`
   - “给我一份推免面试题练习表” → `generate_interview_sheet`
   - “给我一张院校申请追踪表” → `generate_application_tracker`
   - “按我的情况帮我写一份推免个人陈述并导出 Word” → `generate_personal_statement_docx`
   - “把刚才这份自检报告导出成 Word” → `export_docx`

## 五、数据替换

`data.py` 里三块数据直接改：`POLICY_CLAUSES`（条款 + tags）、`CHECKLIST`（材料与优先级）、`QUESTIONS`（题库）。改完重启服务即可，不用改代码。

## 六、回应老师的批评（要点）

1. 之前的问题：所有分支都只是提示词换皮，输出不可验证、无真实交付物。
2. 现在：规则计算、资格判定、条款检索由程序完成，能生成可下载的 Excel 文件；大模型只负责解释和把链接给用户。
3. 可验证证据：准备 15–20 道不同条件测试题，对比「纯大模型」与「MCP 工具」的判定一致率、是否附条款依据、是否产出文件；截图更新到 PPT。
4. 边界：政策以学院当年细则为准，表格带免责声明；面试题仅供练习。

## 七、本地自测

```bash
npx @modelcontextprotocol/inspector http://127.0.0.1:8000/sse
```

或直接调用生成工具后，把返回的 `download_url` 贴浏览器打开验证。