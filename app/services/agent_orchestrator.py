# -*- coding: utf-8 -*-
"""Agent 编排服务（平台智能执行层）。

职责边界：
  · 感知：读取学生档案、成绩单文本、材料状态、目标院校与截止时间、用户问题
  · 决策：识别任务类型 → 校验参数 → 选择 MCP 工具（必要时串联）→ 判断是否转人工
  · 行动：调用 15 个 MCP 工具，生成结论文本、Excel/Word 文件、工具调用日志
  · 人工：资格结论、风险等级、个人陈述定稿一律生成 ReviewTask 交老师复核

设计原则：判定与计算由 MCP 工具完成，Agent 只做编排与解释；未配置大模型也能完整运行。
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from datetime import date

from sqlalchemy.orm import Session

from ..models import (
    AgentMessage, AgentSession, AgentTask, Application, MaterialItem, ReviewTask,
    StudentProfile, User,
)
from . import llm, notify
from .mcp_adapter import MCPAdapter
from .rules import (
    missing_profile_fields, profile_to_tool_args, risk_level_of, rule_float, rule_int, rule_value,
)

INTENT_LABELS = {
    "policy_qa": "政策问答",
    "eligibility": "资格判定",
    "eligibility_report": "资格自评表",
    "rank": "排名测算",
    "material": "材料核对",
    "material_file": "材料清单文件",
    "risk": "风险扫描",
    "transcript": "成绩单解析",
    "statement": "个人陈述",
    "interview": "面试题库",
    "interview_file": "面试练习表",
    "tracker": "申请追踪表",
    "timeline": "时间规划表",
    "docx": "文本导出 Word",
    "general": "综合咨询",
}

# 意图识别：越具体越靠前
_INTENT_PATTERNS: list[tuple[str, str]] = [
    ("transcript", r"成绩单|成绩文本|粘贴成绩|解析成绩"),
    ("statement", r"个人陈述|自荐信|陈述稿|写一份陈述|文书初稿"),
    ("eligibility_report", r"自评表|资格.{0,6}(表|导出|文件)|(导出|生成).{0,4}资格"),
    ("material_file", r"材料.{0,6}(清单|表|文件|导出|生成)|(清单|材料表).{0,4}(导出|生成|文件)"),
    ("tracker", r"追踪表|申请.{0,4}(表|追踪)|投递.{0,4}表"),
    ("interview_file", r"面试.{0,6}(练习表|表|导出|文件|题库表)"),
    ("timeline", r"时间.{0,4}(规划|安排|线).{0,4}(表|图)|规划表|排期表|时间线"),
    ("docx", r"(导出|生成|转).{0,6}(word|docx|文档)|word\s*文档"),
    ("eligibility", r"资格|够不够|能不能保研|能否保研|达标|符合.{0,4}条件|保研条件|推免条件"),
    ("rank", r"排名|名额|入围|擦边|综合分|能不能上"),
    ("risk", r"风险|截止|来不来得及|赶不上|冲突|时间紧"),
    ("material", r"材料|清单|缺什么|要准备"),
    ("interview", r"面试|题目|答辩"),
    ("policy_qa", r"政策|条款|文号|规定|细则|流程|文件|通知|办法|要求|条件|标准|门槛"),
]

_ACTION_LABELS = {
    "eligibility": "资格自评",
    "eligibility_file": "生成资格自评表",
    "rank": "排名测算",
    "material": "材料风险扫描",
    "material_file": "生成材料清单",
    "tracker": "申请追踪表",
    "interview_file": "面试练习表",
    "timeline": "时间规划表",
    "statement": "个人陈述初稿",
}


def classify(text: str) -> str:
    t = (text or "").strip().lower()
    if not t:
        return "general"
    for intent, pattern in _INTENT_PATTERNS:
        if re.search(pattern, t):
            return intent
    return "general"


@dataclass
class AgentContext:
    db: Session
    user: User
    session: AgentSession | None
    task: AgentTask
    adapter: MCPAdapter
    text: str = ""
    params: dict = field(default_factory=dict)
    tool_results: list[dict] = field(default_factory=list)
    attachments: list[dict] = field(default_factory=list)

    @property
    def profile(self) -> StudentProfile | None:
        return self.db.get(StudentProfile, self.user.id)

    def call(self, tool: str, args: dict) -> dict:
        result = self.adapter.call(tool, args, user=self.user, task_id=self.task.id, db=self.db)
        entry = {
            "tool": tool,
            "ok": result["ok"],
            "duration_ms": result["duration_ms"],
            "error": result["error"],
            "data": result["data"],
        }
        self.tool_results.append(entry)
        if result["ok"] and isinstance(result["data"], dict) and result["data"].get("download_url"):
            self.attachments.append({
                "name": result["data"].get("file_name", "下载文件"),
                "url": result["data"]["download_url"],
                "size": result["data"].get("size", 0),
            })
        return result

    def add_action(self, key: str) -> None:
        pass


# --------------------------------------------------------------------------
# 文案格式化
# --------------------------------------------------------------------------
def _pct(value: float) -> str:
    return f"{value:g}"


def _fmt_policy(data: dict, query: str) -> str:
    hits = data.get("results") or data.get("clauses") or []
    if not hits:
        return (f"没有检索到与「{query}」直接匹配的条款。可以换成更具体的关键词，"
                "例如「绩点 3.00」「不及格门数」「英语四级」「大创」「公示」。")
    lines = [f"### 政策依据（{data.get('doc') or data.get('doc_title') or '中国矿业大学推免办法'}）", ""]
    for i, item in enumerate(hits[:4], 1):
        title = item.get("title") or item.get("clause_id") or f"条款 {i}"
        text = item.get("text") or ""
        lines.append(f"**{i}. {title}**\n\n> {text}\n")
    lines.append("以上为条款原文，最终以学院当年实施细则为准。")
    return "\n".join(lines)


def _fmt_eligibility(data: dict) -> str:
    items = data.get("items") or []
    passed = [i for i in items if i.get("status") == "pass"]
    failed = [i for i in items if i.get("status") == "fail"]
    unknown = [i for i in items if i.get("status") in ("warn", "unknown")]
    head = "### 资格判定结论\n\n"
    if data.get("eligible_basic"):
        head += f"**初筛结论：{data.get('conclusion', '符合推免基本条件')}**（{len(passed)}/{len(items)} 项达标）\n\n"
    else:
        head += f"**初筛结论：{data.get('conclusion', '暂不符合')}**\n\n未通过项：" + "、".join(data.get("failed_critical") or []) + "\n\n"
    rows = ["| 检查项 | 政策要求 | 实际情况 | 判定 |", "| --- | --- | --- | --- |"]
    for item in items:
        flag = {"pass": "达标", "fail": "不达标", "warn": "需关注", "unknown": "待补充"}.get(item.get("status"), "—")
        rows.append(f"| {item.get('item')} | {item.get('requirement')} | {item.get('actual')} | {flag} |")
    body = "\n".join(rows)
    advice = ""
    if failed:
        advice = "\n\n**改进建议：**\n" + "\n".join(f"- {i.get('item')}：{i.get('advice') or '需按学院口径确认'}" for i in failed)
    elif unknown:
        advice = "\n\n**需补充确认：**\n" + "\n".join(f"- {i.get('item')}：{i.get('advice') or '信息未提供'}" for i in unknown)
    return head + body + advice + f"\n\n依据：{data.get('basis_doc', '')}。资格结论已提交政策老师复核。"


def _fmt_rank(data: dict, my_name: str) -> str:
    model = data.get("model") or {}
    ranking = data.get("ranking") or []
    mine = next((r for r in ranking if r.get("name") == my_name), None)
    lines = ["### 综合排名测算", ""]
    lines.append(f"- 测算口径：{model.get('formula', '综合分 = 绩点×权重 + 加分×权重')}")
    lines.append(f"- 权重：绩点 {model.get('gpa_weight')} / 加分 {model.get('bonus_weight')}，名额 {model.get('slots')} 人")
    if model.get("cutoff_score") is not None:
        lines.append(f"- 入围线（第 {model.get('slots')} 名综合分）：**{model.get('cutoff_score')}**")
    lines.append("")
    if mine:
        lines.append(f"**你的位次：第 {mine.get('rank')} 名 / 共 {len(ranking)} 人，综合分 {mine.get('composite_score')}，{mine.get('status')}**")
        gap = mine.get("gap_to_cutoff")
        if gap is not None and gap < 0:
            lines.append(f"\n距离入围线还差 **{abs(gap)}** 综合分。")
        lines.append("")
    rows = ["| 排名 | 姓名 | 绩点 | 加分 | 综合分 | 状态 |", "| --- | --- | --- | --- | --- | --- |"]
    for r in ranking[:10]:
        rows.append(f"| {r.get('rank')} | {r.get('name')} | {r.get('gpa')} | {r.get('bonus')} | {r.get('composite_score')} | {r.get('status')} |")
    lines.append("\n".join(rows))
    borderline = data.get("borderline_analysis") or []
    if borderline:
        lines.append("\n**擦边学生提分空间：**")
        for b in borderline[:4]:
            lines.append(f"- 第 {b.get('rank')} 名 {b.get('name')}：{b.get('advice')}")
    lines.append("\n以上为模拟测算，不代表学校正式结果；名额与加分细则以学院当年文件为准。")
    return "\n".join(lines)


def _fmt_material(data: dict) -> str:
    p0 = data.get("missing", {}).get("P0", [])
    p1 = data.get("missing", {}).get("P1", [])
    p2 = data.get("missing", {}).get("P2", [])
    lines = [f"### 材料核对（已有 {data.get('have_count')}/{data.get('total')} 项）", ""]
    if p0:
        lines.append("**P0 硬性材料（先办）：** " + "、".join(f"`{x['name']}`" for x in p0))
    if p1:
        lines.append("\n**P1 常规材料：** " + "、".join(x["name"] for x in p1))
    if p2:
        lines.append("\n**P2 完善项：** " + "、".join(x["name"] for x in p2))
    if not (p0 or p1 or p2):
        lines.append("材料已全部齐备，注意核对盖章与扫描件清晰度。")
    lines.append("\n" + (data.get("disclaimer") or ""))
    return "\n".join(lines)


def _fmt_risk(data: dict) -> str:
    risks = data.get("risks") or []
    counts = data.get("counts") or {}
    lines = [f"### 风险扫描（高 {counts.get('high', 0)} / 中 {counts.get('medium', 0)} / 低 {counts.get('low', 0)}）", ""]
    if not risks:
        lines.append("暂未发现明显风险，继续保持材料与时间节点的跟进。")
    for r in risks[:8]:
        level = {"high": "高", "medium": "中", "low": "低"}.get(r.get("level"), r.get("level"))
        lines.append(f"- **[{level}] {r.get('title') or r.get('type')}**：{r.get('detail') or r.get('message')}")
        if r.get("action"):
            lines.append(f"  - 处理动作：{r['action']}")
    actions = data.get("action_order") or []
    if actions:
        lines.append("\n**建议行动顺序：**")
        for i, a in enumerate(actions, 1):
            lines.append(f"{i}. {a}")
    return "\n".join(lines)


def _fmt_transcript(data: dict) -> str:
    summary = data.get("summary_for_check_eligibility") or {}
    warnings = data.get("warnings") or []
    lines = [
        "### 成绩单解析结果",
        "",
        f"- 识别课程：**{data.get('course_count')} 门**",
        f"- 加权平均学分绩点：**{summary.get('avg_gpa')}**（要求 ≥ 3.00）",
        f"- 单门最低绩点：**{summary.get('min_course_gpa')}**（要求 ≥ 1.00）",
        f"- 不及格门数（绩点 < 1.00）：**{summary.get('failed_courses')}**",
        f"- 通识公选学分：**{summary.get('general_credits')}**",
    ]
    if summary.get("math_gpa"):
        lines.append(f"- 高等数学绩点：**{summary.get('math_gpa')}**")
    if warnings:
        lines.append("\n**解析提示：**")
        for w in warnings[:4]:
            lines.append(f"- {w}")
    lines.append("\n解析结果已写入你的档案，可直接进行资格判定或生成资格自评表。")
    return "\n".join(lines)


# --------------------------------------------------------------------------
# 复核与任务状态
# --------------------------------------------------------------------------
def _create_review(ctx: AgentContext, rtype: str, title: str, snapshot: dict, priority: str = "P1") -> ReviewTask:
    review = ReviewTask(
        task_id=ctx.task.id,
        student_id=ctx.user.id,
        type=rtype,
        title=title,
        priority=priority,
        snapshot=json.dumps(snapshot, ensure_ascii=False)[:20000],
        status="pending",
    )
    ctx.db.add(review)
    ctx.db.commit()
    notify.notify_teachers(
        ctx.db,
        f"新的复核任务：{title}",
        f"{ctx.user.name}（{ctx.user.major}）提交了{rtype}复核，请及时处理。",
        kind="review",
        link=f"/app.html#/teacher/reviews",
    )
    notify.notify(
        ctx.db, ctx.user.id, "已提交政策老师复核",
        f"「{title}」已进入人工复核队列，老师处理后会通知你结果。",
        kind="review", link="/app.html#/student/reviews",
    )
    return review


def _finish(ctx: AgentContext, reply: str, status: str = "completed", needs_review: bool = False,
            review_id: int | None = None, actions: list[str] | None = None, risk: str = "low") -> dict:
    ctx.task.status = status
    ctx.task.needs_review = needs_review
    ctx.task.risk_level = risk
    ctx.task.output_json = json.dumps({
        "reply": reply,
        "tool_calls": [{"tool": t["tool"], "ok": t["ok"]} for t in ctx.tool_results],
        "attachments": ctx.attachments,
        "review_id": review_id,
    }, ensure_ascii=False)[:20000]
    ctx.db.commit()
    return {
        "reply": reply,
        "intent": ctx.task.type,
        "intent_label": INTENT_LABELS.get(ctx.task.type, ctx.task.type),
        "status": status,
        "needs_review": needs_review,
        "review_id": review_id,
        "tool_calls": ctx.tool_results,
        "attachments": ctx.attachments,
        "actions": [{"key": k, "label": _ACTION_LABELS.get(k, k)} for k in (actions or [])],
        "task_id": ctx.task.id,
    }


# --------------------------------------------------------------------------
# 各意图处理器
# --------------------------------------------------------------------------
def _handle_policy(ctx: AgentContext) -> dict:
    query = ctx.text or "推免 基本条件"
    res = ctx.call("search_policy", {"query": query, "top_k": 3})
    if not res["ok"]:
        return _finish(ctx, "政策检索服务暂时不可用，请稍后重试或联系管理员。", status="failed")
    return _finish(ctx, _fmt_policy(res["data"] or {}, query),
                   actions=["eligibility", "material", "timeline"], risk="low")


def _handle_eligibility(ctx: AgentContext, want_file: bool = False) -> dict:
    profile = ctx.profile
    missing = missing_profile_fields(profile)
    if missing:
        ctx.task.status = "collecting"
        review = None
        reply = ("### 还差几项信息才能判定\n\n"
                 f"需要先补齐：{'、'.join(missing)}。\n\n"
                 "请到「我的档案」补全后告诉我，我会用规则引擎逐条判定是否满足推免基本条件。")
        return _finish(ctx, reply, status="collecting", actions=["eligibility"])

    args = profile_to_tool_args(profile)
    res = ctx.call("check_eligibility", args)
    if not res["ok"]:
        return _finish(ctx, f"资格判定失败：{res['error']}", status="failed")

    data = res["data"] or {}
    reply = _fmt_eligibility(data)

    review = _create_review(
        ctx, "eligibility", f"{ctx.user.name} · 推免资格判定",
        {"profile": args, "result": data},
        priority="P0" if data.get("failed_critical") else "P1",
    )

    if want_file:
        file_res = ctx.call("generate_eligibility_report", args)
        if file_res["ok"]:
            reply += f"\n\n已生成《推免资格自评表》Excel：[下载 {file_res['data'].get('file_name')}]({file_res['data'].get('download_url')})"
    return _finish(ctx, reply, status="needs_review", needs_review=True,
                   review_id=review.id, actions=["eligibility_file", "rank", "material"],
                   risk=risk_level_of(eligibility=data))


def _handle_rank(ctx: AgentContext) -> dict:
    profile = ctx.profile
    if not profile or not profile.gpa:
        return _finish(ctx, "### 需要先补全档案\n\n排名测算需要你的平均学分绩点与综合加分，请先到「我的档案」填写。",
                       status="collecting", actions=["eligibility"])
    rows = (
        ctx.db.query(User, StudentProfile)
        .join(StudentProfile, StudentProfile.user_id == User.id)
        .filter(User.role == "student", User.active.is_(True), User.major == ctx.user.major)
        .all()
    )
    students = [{"name": u.name, "gpa": p.gpa, "bonus": p.bonus_score} for u, p in rows if p.gpa]
    if not any(s["name"] == ctx.user.name for s in students):
        students.append({"name": ctx.user.name, "gpa": profile.gpa, "bonus": profile.bonus_score})
    slots = int(ctx.params.get("slots") or rule_int(ctx.db, "slots", 8))
    gpa_w = float(ctx.params.get("gpa_weight") or rule_float(ctx.db, "gpa_weight", 85)) / 100
    bonus_w = float(ctx.params.get("bonus_weight") or rule_float(ctx.db, "bonus_weight", 15)) / 100

    res = ctx.call("calc_recommend_rank", {
        "students": students, "slots": slots, "gpa_weight": gpa_w, "bonus_weight": bonus_w,
    })
    if not res["ok"]:
        return _finish(ctx, f"排名测算失败：{res['error']}", status="failed")

    data = res["data"] or {}
    ctx.task.output_json = json.dumps(data, ensure_ascii=False)[:20000]
    reply = _fmt_rank(data, ctx.user.name)
    if len(students) <= 1:
        reply += "\n\n> 当前专业只有你一条有效档案，其他同学补齐档案后排名会更准确。"
    if ctx.params.get("export"):
        cols = ["排名", "姓名", "绩点", "加分", "综合分", "与入围线差距", "状态"]
        rows_out = [[r["rank"], r["name"], r["gpa"], r["bonus"], r["composite_score"],
                     r.get("gap_to_cutoff"), r.get("status")] for r in data.get("ranking", [])]
        file_res = ctx.call("export_table", {
            "title": f"{ctx.user.major}推免综合排名测算", "columns": cols, "rows": rows_out, "fmt": "xlsx",
        })
        if file_res["ok"]:
            reply += f"\n\n已导出排名测算表：[下载 {file_res['data'].get('file_name')}]({file_res['data'].get('download_url')})"
    return _finish(ctx, reply, actions=["eligibility", "material", "timeline"], risk="low")


def _handle_material(ctx: AgentContext, want_file: bool = False) -> dict:
    items = ctx.db.query(MaterialItem).filter(MaterialItem.student_id == ctx.user.id).all()
    have = [m.name for m in items if m.status == "ready"]
    res = ctx.call("material_checklist", {"have": have})
    if not res["ok"]:
        return _finish(ctx, f"材料核对失败：{res['error']}", status="failed")
    data = res["data"] or {}
    reply = _fmt_material(data)
    if want_file:
        file_res = ctx.call("generate_material_checklist_file", {"have": have})
        if file_res["ok"]:
            reply += f"\n\n已生成《推免材料准备清单》Excel：[下载 {file_res['data'].get('file_name')}]({file_res['data'].get('download_url')})"
    return _finish(ctx, reply, actions=["material_file", "risk", "timeline"], risk="medium" if data.get("missing", {}).get("P0") else "low")


def _handle_risk(ctx: AgentContext) -> dict:
    items = ctx.db.query(MaterialItem).filter(MaterialItem.student_id == ctx.user.id).all()
    have = [m.name for m in items if m.status == "ready"]
    apps = ctx.db.query(Application).filter(Application.student_id == ctx.user.id).all()
    deadlines = [
        {"name": f"{a.school} {a.major}".strip(), "deadline": a.deadline}
        for a in apps if a.deadline
    ]
    args: dict = {"materials": have, "deadlines": deadlines}
    profile = ctx.profile
    if profile and profile.gpa:
        profile_args = profile_to_tool_args(profile)
        # risk_scan_application 不接受身份类参数，装配前剔除，避免工具调用报错降级
        profile_args.pop("is_fresh_graduate", None)
        profile_args.pop("is_ordinary_undergrad", None)
        args.update(profile_args)

    res = ctx.call("risk_scan_application", args)
    if not res["ok"]:
        return _finish(ctx, f"风险扫描失败：{res['error']}", status="failed")

    data = res["data"] or {}
    reply = _fmt_risk(data)
    level = risk_level_of(risk_scan=data)
    review_id = None
    status = "completed"
    if level in ("high", "medium"):
        review = _create_review(ctx, "risk", f"{ctx.user.name} · 申请风险复核",
                                {"materials": have, "deadlines": deadlines, "result": data},
                                priority="P0" if level == "high" else "P1")
        review_id = review.id
        status = "needs_review"
        reply += "\n\n风险等级较高，已转政策老师复核，老师会给出最终处理建议。"
    return _finish(ctx, reply, status=status, needs_review=review_id is not None,
                   review_id=review_id, actions=["material_file", "tracker"], risk=level)


def _handle_transcript(ctx: AgentContext) -> dict:
    text = (ctx.params.get("transcript_text") or "").strip()
    if not text:
        text = re.sub(r".*(成绩单|成绩如下|帮我解析)[:：]?\s*", "", ctx.text or "").strip()
    if len(text) < 10:
        return _finish(ctx, "### 请粘贴成绩单文本\n\n每行一门课程，例如：\n\n```\n高等数学 5 3.3\n大学英语 3 3.5\n线性代数 3 2.8\n```\n\n支持空格、竖线、逗号分隔。",
                       status="collecting", actions=[])

    res = ctx.call("parse_transcript", {"text": text})
    if not res["ok"]:
        return _finish(ctx, f"成绩单解析失败：{res['error']}。请检查是否每行都带学分与绩点。", status="failed")

    data = res["data"] or {}
    summary = data.get("summary_for_check_eligibility") or {}
    profile = ctx.profile
    if profile and summary.get("avg_gpa"):
        profile.transcript_text = text[:20000]
        profile.gpa = float(summary.get("avg_gpa") or profile.gpa)
        profile.min_course_gpa = float(summary.get("min_course_gpa") or profile.min_course_gpa)
        profile.failed_courses = int(summary.get("failed_courses") or 0)
        profile.general_credits = float(summary.get("general_credits") or profile.general_credits)
        if summary.get("math_gpa"):
            profile.math_gpa = float(summary["math_gpa"])
        ctx.db.commit()
    return _finish(ctx, _fmt_transcript(data), actions=["eligibility", "eligibility_file"], risk="low")


def _handle_statement(ctx: AgentContext) -> dict:
    profile = ctx.profile
    if not profile or not profile.gpa:
        return _finish(ctx, "### 需要先补全档案\n\n个人陈述需要绩点、排名、英语等信息，请先到「我的档案」填写。",
                       status="collecting", actions=["eligibility"])
    apps = ctx.db.query(Application).filter(Application.student_id == ctx.user.id).all()
    target_school = ctx.params.get("target_school") or (apps[0].school if apps else "")
    target_major = ctx.params.get("target_major") or (apps[0].major if apps else ctx.user.major)
    rank = f"{profile.rank_in_major}/{profile.major_total}" if profile.rank_in_major else ""
    english = f"{profile.english_type.upper()} {profile.english_score:g}" if profile.english_score else ""

    res = ctx.call("generate_personal_statement_docx", {
        "name": ctx.user.name,
        "major": ctx.user.major,
        "gpa": profile.gpa,
        "rank": rank,
        "english": english,
        "awards": ctx.params.get("awards", ""),
        "research": ctx.params.get("research", ""),
        "target_school": target_school,
        "target_major": target_major,
        "practice": ctx.params.get("practice", ""),
        "grade": ctx.params.get("grade", "2028 届"),
    })
    if not res["ok"]:
        return _finish(ctx, f"个人陈述生成失败：{res['error']}", status="failed")

    data = res["data"] or {}
    tips = data.get("tips") or []
    reply = ["### 个人陈述初稿已生成", "",
             f"[下载 {data.get('file_name')}]({data.get('download_url')})", "",
             "**修改建议：**"]
    for t in tips[:4]:
        reply.append(f"- {t}")
    reply.append("\n个人陈述属于高影响材料，初稿已提交政策老师复核，请按真实经历修改后再定稿。")
    review = _create_review(ctx, "statement", f"{ctx.user.name} · 个人陈述定稿",
                            {"file": data.get("file_name"), "target": f"{target_school} {target_major}"},
                            priority="P1")
    return _finish(ctx, "\n".join(reply), status="needs_review", needs_review=True,
                   review_id=review.id, actions=["docx", "material"], risk="medium")


def _handle_interview(ctx: AgentContext, want_file: bool = False) -> dict:
    category = ctx.params.get("category") or "全部"
    res = ctx.call("interview_questions", {"category": category, "count": 4})
    if not res["ok"]:
        return _finish(ctx, f"题库调用失败：{res['error']}", status="failed")
    data = res["data"] or {}
    reply = ["### 面试练习（抽题）", ""]
    for q in data.get("questions", [])[:4]:
        reply.append(f"**{q.get('category')} · {q.get('question')}**\n\n> 提示：{q.get('hint')}\n")
    if want_file:
        file_res = ctx.call("generate_interview_sheet", {"category": category, "count": 10})
        if file_res["ok"]:
            reply.append(f"已生成练习表：[下载 {file_res['data'].get('file_name')}]({file_res['data'].get('download_url')})")
    return _finish(ctx, "\n".join(reply), actions=["interview_file", "statement"], risk="low")


def _handle_tracker(ctx: AgentContext) -> dict:
    res = ctx.call("generate_application_tracker", {})
    if not res["ok"]:
        return _finish(ctx, f"表格生成失败：{res['error']}", status="failed")
    data = res["data"] or {}
    reply = (f"### 申请追踪表已生成\n\n[下载 {data.get('file_name')}]({data.get('download_url')})\n\n"
             f"- 工作表：{'、'.join(data.get('sheets', []))}\n- 每投递一所院校填一行，状态列支持下拉选择。")
    return _finish(ctx, reply, actions=["timeline", "material"], risk="low")


def _handle_timeline(ctx: AgentContext) -> dict:
    columns = ["阶段", "时间", "关键任务", "产出 / 材料", "负责人"]
    rows = [
        ["准备期", "3 月 — 5 月", "核对绩点与排名、补齐通识学分", "成绩单、排名证明", "学生"],
        ["材料期", "5 月 — 6 月", "准备申请表、个人陈述、推荐信", "全套申请材料", "学生 + 老师"],
        ["夏令营", "6 月 — 7 月", "投递夏令营、参加考核", "入营通知、考核结果", "学生"],
        ["预推免", "8 月 — 9 月", "关注预推免公告、参加复试", "复试通知、待录取", "学生"],
        ["系统填报", "9 月下旬", "推免服务系统填报志愿、接收待录取", "填报截图、待录取通知", "学生"],
        ["公示与收尾", "10 月", "学院公示、材料归档", "公示名单、归档材料", "老师"],
    ]
    res = ctx.call("export_table", {
        "title": "推免时间规划表", "columns": columns, "rows": rows, "fmt": "xlsx",
    })
    if not res["ok"]:
        return _finish(ctx, f"表格生成失败：{res['error']}", status="failed")
    data = res["data"] or {}
    reply = (f"### 推免时间规划表已生成\n\n[下载 {data.get('file_name')}]({data.get('download_url')})\n\n"
             "按阶段推进即可，具体时间以学院当年通知为准。")
    return _finish(ctx, reply, actions=["material_file", "tracker"], risk="low")


def _handle_docx(ctx: AgentContext) -> dict:
    content = ctx.params.get("content") or ""
    title = ctx.params.get("title") or "推免材料整理"
    if not content:
        last = (
            ctx.db.query(AgentMessage)
            .filter(AgentMessage.session_id == ctx.session.id, AgentMessage.role == "agent")
            .order_by(AgentMessage.id.desc()).first()
        ) if ctx.session else None
        content = (last.content if last else "") or "# 内容\n\n暂无可导出的内容，请先生成报告或提供文本。"
    paragraphs = [line for line in content.splitlines() if line.strip()]
    res = ctx.call("export_docx", {"title": title, "paragraphs": paragraphs, "author": ctx.user.name})
    if not res["ok"]:
        return _finish(ctx, f"Word 导出失败：{res['error']}", status="failed")
    data = res["data"] or {}
    return _finish(ctx, f"### Word 文档已生成\n\n[下载 {data.get('file_name')}]({data.get('download_url')})\n\n共 {data.get('paragraph_count')} 段。",
                   actions=["statement"], risk="low")


def _handle_general(ctx: AgentContext) -> dict:
    profile = ctx.profile
    missing = missing_profile_fields(profile)
    lines = ["### 我可以帮你做什么", "",
             "我是平台的业务助手，所有数字判定和政策依据都来自 MCP 工具，不会凭印象作答：", "",
             "- **政策问答**：查条款原文与文号，例如「推免对绩点有什么要求」",
             "- **资格自评**：按 7 条基本条件逐项判定，边缘情况转老师复核",
             "- **排名测算**：按绩点/加分权重测算入围线与擦边提分空间",
             "- **材料与风险**：核对缺失材料、扫描截止时间风险",
             "- **成绩单解析**：粘贴成绩单自动算加权绩点并写回档案",
             "- **文件交付**：资格自评表、材料清单、面试练习表、申请追踪表、个人陈述 Word"]
    if missing:
        lines += ["", f"提示：你的档案还缺 {'、'.join(missing)}，补齐后可以直接做资格判定。"]
    return _finish(ctx, "\n".join(lines), actions=["eligibility", "rank", "material", "timeline"], risk="low")


_HANDLERS = {
    "policy_qa": _handle_policy,
    "eligibility": _handle_eligibility,
    "eligibility_report": lambda ctx: _handle_eligibility(ctx, want_file=True),
    "rank": _handle_rank,
    "material": _handle_material,
    "material_file": lambda ctx: _handle_material(ctx, want_file=True),
    "risk": _handle_risk,
    "transcript": _handle_transcript,
    "statement": _handle_statement,
    "interview": _handle_interview,
    "interview_file": lambda ctx: _handle_interview(ctx, want_file=True),
    "tracker": _handle_tracker,
    "timeline": _handle_timeline,
    "docx": _handle_docx,
    "general": _handle_general,
}


# --------------------------------------------------------------------------
# 对外入口
# --------------------------------------------------------------------------
def handle_message(db: Session, user: User, session: AgentSession | None, text: str,
                   params: dict | None = None) -> dict:
    intent = classify(text)
    task = AgentTask(
        user_id=user.id,
        session_id=session.id if session else None,
        type=intent,
        title=(text or "新的任务")[:120],
        status="running",
        input_json=json.dumps({"text": text, "params": params or {}}, ensure_ascii=False)[:20000],
    )
    db.add(task)
    db.commit()

    ctx = AgentContext(db=db, user=user, session=session, task=task,
                       adapter=MCPAdapter(db), text=text, params=params or {})
    try:
        result = _HANDLERS.get(intent, _handle_general)(ctx)
    except Exception as exc:  # 编排异常降级：不把 500 抛给前端
        task.status = "failed"
        task.error = f"{type(exc).__name__}: {exc}"
        db.commit()
        return {
            "reply": "抱歉，这次任务执行中出现了问题，我已经记录日志。可以换个问法，或稍后重试。",
            "intent": intent, "intent_label": INTENT_LABELS.get(intent, intent),
            "status": "failed", "needs_review": False, "review_id": None,
            "tool_calls": ctx.tool_results, "attachments": [], "actions": [],
            "task_id": task.id, "error": task.error,
        }

    result["reply"] = llm.polish(result["reply"], [t for t in ctx.tool_results], text)

    if session:
        db.add(AgentMessage(
            session_id=session.id, role="agent", content=result["reply"], intent=intent,
            tool_calls=json.dumps(ctx.tool_results, ensure_ascii=False)[:60000],
            attachments=json.dumps(ctx.attachments, ensure_ascii=False),
        ))
        session.updated_at = task.updated_at
        db.commit()
    return result


def run_action(db: Session, user: User, action: str, params: dict | None = None,
               session: AgentSession | None = None) -> dict:
    """快捷动作：学生工作台按钮直接触发，不经过自然语言。"""
    params = params or {}
    mapping = {
        "eligibility": ("eligibility", "资格自评"),
        "eligibility_file": ("eligibility_report", "生成资格自评表"),
        "rank": ("rank", "排名测算"),
        "material": ("material", "材料核对"),
        "material_file": ("material_file", "生成材料清单"),
        "risk": ("risk", "风险扫描"),
        "transcript": ("transcript", "成绩单解析"),
        "statement": ("statement", "个人陈述初稿"),
        "interview": ("interview", "面试抽题"),
        "interview_file": ("interview_file", "面试练习表"),
        "tracker": ("tracker", "申请追踪表"),
        "timeline": ("timeline", "时间规划表"),
        "docx": ("docx", "导出 Word"),
    }
    if action not in mapping:
        raise ValueError(f"未知动作：{action}")
    intent, title = mapping[action]

    task = AgentTask(
        user_id=user.id, session_id=session.id if session else None, type=intent,
        title=title, status="running",
        input_json=json.dumps({"action": action, "params": params}, ensure_ascii=False)[:20000],
    )
    db.add(task)
    db.commit()

    ctx = AgentContext(db=db, user=user, session=session, task=task,
                       adapter=MCPAdapter(db), text=title, params=params)
    try:
        result = _HANDLERS[intent](ctx)
    except Exception as exc:
        task.status = "failed"
        task.error = f"{type(exc).__name__}: {exc}"
        db.commit()
        result = {"reply": f"执行失败：{exc}", "intent": intent, "intent_label": title,
                  "status": "failed", "needs_review": False, "review_id": None,
                  "tool_calls": ctx.tool_results, "attachments": [], "actions": [], "task_id": task.id}

    result["reply"] = llm.polish(result["reply"], ctx.tool_results, title)
    if session:
        db.add(AgentMessage(session_id=session.id, role="agent", content=result["reply"], intent=intent,
                            tool_calls=json.dumps(ctx.tool_results, ensure_ascii=False)[:60000],
                            attachments=json.dumps(ctx.attachments, ensure_ascii=False)))
        db.commit()
    return result
