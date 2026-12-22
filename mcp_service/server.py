# -*- coding: utf-8 -*-
"""矿大保研综合助手 · 外部 MCP 工具服务

启动（默认 SSE，监听 0.0.0.0:8000）：
    python server.py
    python server.py --transport streamable-http --port 8000
    python server.py --transport stdio

平台导入地址：
    SSE:              http://<公网或校内可达IP>:8000/sse
    Streamable HTTP:  http://<公网或校内可达IP>:8000/mcp
生成文件的下载地址形如： http://<同一地址>/files/<id>.xlsx
如果走反向代理/隧道且自动识别的地址不对，可设置环境变量：
    MCP_PUBLIC_BASE_URL=https://xxxx.trycloudflare.com
"""

import argparse
import csv
import io
import json
import os
import re
import time
import uuid
from datetime import date, datetime
from pathlib import Path
from urllib.parse import quote

from mcp.server.fastmcp import Context, FastMCP
from starlette.responses import FileResponse, JSONResponse

import docs
import sheets
from data import CHECKLIST, POLICY_CLAUSES, POLICY_DOC, QUESTIONS

mcp = FastMCP(
    "cumt-tuimian-tools",
    instructions=(
        "中国矿业大学推免业务工具集：加权绩点计算、推免基本资格判定、材料清单核对、"
        "政策条款精确检索、面试题库、推免综合排名测算、申请材料风险扫描、成绩单文本解析，"
        "把结果导出为 Excel/CSV 表格，以及生成个人陈述 Word 文档。"
        "涉及数字判定（绩点、挂科、学分、排名）时必须调用工具，不要自行心算或编造条款；"
        "用户要表格、清单、自评表、个人陈述文档时调用对应生成工具，并把返回的 download_url 原样发给用户。"
    ),
    host="0.0.0.0",
    port=8000,
)

GEN_DIR = Path(os.environ.get("MCP_GEN_DIR", Path(__file__).resolve().parent / "generated"))
GEN_DIR.mkdir(parents=True, exist_ok=True)


def _dumps(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, indent=2)


# --------------------------------------------------------------------------
# 文件存储与下载
# --------------------------------------------------------------------------
def _public_base(ctx: Context = None) -> str:
    env = os.environ.get("MCP_PUBLIC_BASE_URL", "").strip()
    if env:
        return env.rstrip("/")
    try:
        req = ctx.request_context.request
        headers = req.headers
        host = headers.get("x-forwarded-host") or headers.get("host")
        proto = headers.get("x-forwarded-proto") or getattr(req.url, "scheme", "http")
        if host:
            return f"{proto}://{host}"
    except Exception:
        pass
    return "http://127.0.0.1:8000"


def _cleanup_old_files(max_age_hours: int = 48, max_files: int = 300):
    try:
        files = sorted(GEN_DIR.glob("*.*"), key=lambda p: p.stat().st_mtime, reverse=True)
        now = time.time()
        for i, f in enumerate(files):
            if i >= max_files or now - f.stat().st_mtime > max_age_hours * 3600:
                f.unlink(missing_ok=True)
    except Exception:
        pass


def _save_workbook(wb, download_name: str, ctx: Context = None):
    _cleanup_old_files()
    fid = uuid.uuid4().hex[:12]
    path = GEN_DIR / f"{fid}.xlsx"
    wb.save(path)
    (GEN_DIR / f"{fid}.json").write_text(
        json.dumps({"name": download_name, "content_type": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"},
                   ensure_ascii=False), encoding="utf-8")
    return fid, f"{_public_base(ctx)}/files/{fid}.xlsx"


def _save_bytes(data: bytes, download_name: str, ext: str, content_type: str, ctx: Context = None):
    _cleanup_old_files()
    fid = uuid.uuid4().hex[:12]
    (GEN_DIR / f"{fid}.{ext}").write_bytes(data)
    (GEN_DIR / f"{fid}.json").write_text(
        json.dumps({"name": download_name, "content_type": content_type}, ensure_ascii=False), encoding="utf-8")
    return fid, f"{_public_base(ctx)}/files/{fid}.{ext}"


@mcp.custom_route("/files/{fname}", methods=["GET"])
async def download_file(request):
    fname = request.path_params.get("fname", "")
    m = re.fullmatch(r"([0-9a-f]{12})\.([a-z0-9]+)", fname)
    if not m:
        return JSONResponse({"error": "invalid file name"}, status_code=400)
    fid, ext = m.group(1), m.group(2)
    path = GEN_DIR / f"{fid}.{ext}"
    meta_path = GEN_DIR / f"{fid}.json"
    if not path.exists() or not meta_path.exists():
        return JSONResponse({"error": "file not found or expired"}, status_code=404)
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    return FileResponse(str(path), filename=meta.get("name") or fname, media_type=meta.get("content_type"))


# --------------------------------------------------------------------------
# 计算与判定（纯函数，供工具和导出复用）
# --------------------------------------------------------------------------
def _weighted_gpa_result(courses: list[dict]) -> dict:
    if not courses:
        return {"error": "courses 不能为空，请传入 [{name, credits, gpa}, ...]"}
    total_credits = 0.0
    total_points = 0.0
    bad = []
    detail = []
    for i, c in enumerate(courses):
        try:
            credits = float(c.get("credits", 0))
            gpa = float(c.get("gpa", 0))
        except (TypeError, ValueError, AttributeError):
            bad.append({"index": i, "raw": c})
            continue
        if credits <= 0 or not (0 <= gpa <= 5):
            bad.append({"index": i, "raw": c})
            continue
        total_credits += credits
        total_points += credits * gpa
        detail.append({"name": c.get("name", f"课程{i + 1}"), "credits": credits, "gpa": gpa})
    if total_credits <= 0:
        return {"error": "没有有效课程数据", "invalid": bad}
    weighted = round(total_points / total_credits, 4)
    min_gpa = min(d["gpa"] for d in detail)
    return {
        "weighted_gpa": weighted,
        "total_credits": round(total_credits, 2),
        "min_course_gpa": min_gpa,
        "meets_avg_3_00": weighted >= 3.00,
        "meets_each_course_1_00": min_gpa >= 1.00,
        "gap_to_3_00": round(max(0.0, 3.00 - weighted), 4),
        "invalid": bad,
        "basis": f"{POLICY_DOC} · 基本条件（五）学习成绩",
        "formula": "加权平均学分绩点 = Σ(学分 × 课程绩点) / Σ学分",
        "detail": detail,
    }


def _eligibility_result(
    avg_gpa: float,
    min_course_gpa: float,
    failed_courses: int,
    general_credits: float,
    math_gpa: float,
    dev_rank_percent: float,
    integrity_ok: bool,
    health_ok: bool,
    english_type: str = "cet4",
    english_score: float = 0,
    has_research_or_award: bool = True,
    is_fresh_graduate: bool = True,
    is_ordinary_undergrad: bool = True,
) -> dict:
    items = []

    def add(item, requirement, actual, status, basis, advice=""):
        items.append({
            "item": item, "requirement": requirement, "actual": actual,
            "status": status, "basis": basis, "advice": advice,
        })

    ok_identity = bool(is_fresh_graduate and is_ordinary_undergrad)
    add("身份条件", "普通本科招生计划录取的应届毕业生",
        f"应届={is_fresh_graduate}，普通本科={is_ordinary_undergrad}",
        "pass" if ok_identity else "fail",
        f"{POLICY_DOC} · 基本条件（一）")
    add("诚信与纪律", "无考试作弊、剽窃记录，无违法违纪处分", f"integrity_ok={integrity_ok}",
        "pass" if integrity_ok else "fail",
        f"{POLICY_DOC} · 基本条件（三）")
    add("平均学分绩点", "必修课平均学分绩点 ≥ 3.00", avg_gpa,
        "pass" if avg_gpa >= 3.00 else "fail",
        f"{POLICY_DOC} · 基本条件（五）",
        "" if avg_gpa >= 3.00 else f"还差 {round(3.00 - avg_gpa, 2)}，后续学期需重点提升")
    add("单门课程绩点", "每门课程学分绩点 ≥ 1.00", min_course_gpa,
        "pass" if min_course_gpa >= 1.00 else "fail",
        f"{POLICY_DOC} · 基本条件（五）",
        "" if min_course_gpa >= 1.00 else "有课程绩点低于 1.00，需核实是否计入必修课范围")
    add("不及格门数", "首次考核不及格课程 ≤ 2 门", failed_courses,
        "pass" if failed_courses <= 2 else "fail",
        f"{POLICY_DOC} · 基本条件（五）",
        "" if failed_courses <= 2 else "超过 2 门将不符合基本条件，需咨询学院是否有补救口径")
    add("通识公选课", "通识教育公选课 ≥ 10 学分", general_credits,
        "pass" if general_credits >= 10 else "fail",
        f"{POLICY_DOC} · 基本条件（五）",
        "" if general_credits >= 10 else f"还差 {round(10 - general_credits, 1)} 学分，尽快选课")
    if math_gpa and math_gpa > 0:
        add("高等数学绩点", "理工类《高等数学》平均学分绩点 ≥ 3.00", math_gpa,
            "pass" if math_gpa >= 3.00 else "fail",
            f"{POLICY_DOC} · 基本条件（五）",
            "" if math_gpa >= 3.00 else "高数绩点未达 3.00，需核实是否属于理工类硬性要求")
    else:
        add("高等数学绩点", "理工类《高等数学》平均学分绩点 ≥ 3.00", "未提供",
            "unknown", f"{POLICY_DOC} · 基本条件（五）",
            "若为理工类专业请补充高等数学绩点")
    add("发展素质测评", "专业同年级排名前 60%", f"前 {dev_rank_percent}%",
        "pass" if dev_rank_percent <= 60 else "fail",
        f"{POLICY_DOC} · 基本条件（二）",
        "" if dev_rank_percent <= 60 else "需向辅导员确认测评结果与排名口径")

    et = (english_type or "none").lower().strip()
    thresholds = {"cet4": 425, "cet6": 425, "school": 60, "ielts": 5.0, "toefl": 60}
    if et in thresholds:
        need = thresholds[et]
        en_pass = english_score >= need
        add("外语水平", f"{et} ≥ {need}", english_score,
            "pass" if en_pass else "fail",
            "学院实施细则常见要求，以当年通知为准",
            "" if en_pass else "外语未达标，可关注学校英语水平考试或雅思/托福替代口径")
    else:
        add("外语水平", "四级 425 / 校英语水平考试 / 雅思 5.0 / 托福 60",
            "未提供", "unknown", "学院实施细则常见要求，以当年通知为准")

    add("学术与创新能力", "大创项目 / 论文 / 省级及以上竞赛奖励（满足其一）",
        f"has_research_or_award={has_research_or_award}",
        "pass" if has_research_or_award else "warn",
        f"{POLICY_DOC} · 基本条件（四）",
        "" if has_research_or_award else "暂无可证明的科研竞赛成果，资格审核时可能处于劣势，建议尽快补充")
    add("身心健康", "身体健康、心理健康", f"health_ok={health_ok}",
        "pass" if health_ok else "warn",
        f"{POLICY_DOC} · 基本条件（七）")

    critical_fail = [i for i in items if i["status"] == "fail" and i["item"] not in ("外语水平",)]
    warnings = [i for i in items if i["status"] in ("warn", "unknown")]
    soft_fail = [i for i in items if i["item"] == "外语水平" and i["status"] == "fail"]
    eligible = len(critical_fail) == 0
    priority_hint = []
    if eligible:
        priority_hint = [
            "同等条件下优先推荐：高水平学科竞赛全国奖励前两档、参军入伍服兵役、国际组织实习等",
            "关注学院综合测评细则（学业成绩与发展素质测评权重）",
        ]
    return {
        "eligible_basic": eligible,
        "conclusion": ("符合推免基本条件" if eligible else "暂不符合推免基本条件"),
        "failed_critical": [i["item"] for i in critical_fail],
        "failed_soft": [i["item"] for i in soft_fail],
        "warnings": [i["item"] for i in warnings],
        "items": items,
        "priority_hints": priority_hint,
        "basis_doc": POLICY_DOC,
        "disclaimer": "本判定依据 2021 年修订办法文本整理，最终以教务部及学院当年实施细则为准。",
    }


def _material_result(have: list[str], category: str = "普通推免") -> dict:
    have_norm = [str(h).strip().lower() for h in have if str(h).strip()]
    matched = []
    missing = []
    for item in CHECKLIST:
        hit = False
        for h in have_norm:
            if h == item["id"] or h in item["name"].lower() or item["name"].lower() in h:
                hit = True
                break
        if hit:
            matched.append({"id": item["id"], "name": item["name"]})
        else:
            missing.append(item)
    by_priority = {"P0": [], "P1": [], "P2": []}
    for m in missing:
        by_priority[m["priority"]].append({"id": m["id"], "name": m["name"], "note": m["note"]})
    special_note = ""
    if category != "普通推免":
        special_note = f"{category}需按学院通知另附对应证明材料（如竞赛获奖原件、参军证明、支教团报名表等）。"
    return {
        "category": category,
        "have_count": len(matched),
        "total": len(CHECKLIST),
        "have": matched,
        "missing": by_priority,
        "priority_order": ["P0 优先确认（硬性材料，先办）", "P1 尽快准备（常见要求）", "P2 检查完善（细节规范）"],
        "special_note": special_note,
        "disclaimer": "清单依据学校常见要求整理，具体以学院当年通知为准。",
    }


def _question_result(category: str = "全部", count: int = 6) -> dict:
    pool = QUESTIONS if category in ("", "全部", "all") else [q for q in QUESTIONS if q["category"] == category]
    if not pool:
        cats = sorted({q["category"] for q in QUESTIONS})
        return {"error": f"未知类别 {category}", "available": cats}
    n = max(1, min(int(count), len(pool)))
    offset = sum(ord(ch) for ch in (category or "全部")) % len(pool)
    picked = [pool[(offset + i) % len(pool)] for i in range(n)]
    return {"category": category, "count": len(picked), "questions": picked}


# --------------------------------------------------------------------------
# 工具 1：加权学分绩点计算
# --------------------------------------------------------------------------
@mcp.tool()
def calc_weighted_gpa(courses: list[dict]) -> str:
    """按课程计算加权平均学分绩点：Σ(学分×绩点)/Σ学分，并判断是否达到推免要求的 3.00。

    Args:
        courses: 课程列表，每项形如 {"name": "高等数学", "credits": 5.0, "gpa": 3.3}
                 credits 为学分，gpa 为该课程学分绩点（0-5 制）。
    """
    return _dumps(_weighted_gpa_result(courses))


# --------------------------------------------------------------------------
# 工具 2：推免基本资格判定（规则引擎）
# --------------------------------------------------------------------------
@mcp.tool()
def check_eligibility(
    avg_gpa: float,
    min_course_gpa: float,
    failed_courses: int,
    general_credits: float,
    math_gpa: float,
    dev_rank_percent: float,
    integrity_ok: bool,
    health_ok: bool,
    english_type: str = "cet4",
    english_score: float = 0,
    has_research_or_award: bool = True,
    is_fresh_graduate: bool = True,
    is_ordinary_undergrad: bool = True,
) -> str:
    """按《中国矿业大学免试硕士研究生推荐办法（修订）》基本条件逐条判定是否具备推免资格。

    Args:
        avg_gpa: 必修课平均学分绩点（0-5）
        min_course_gpa: 单门课程最低学分绩点
        failed_courses: 首次考核不及格课程门数
        general_credits: 通识教育公选课学分
        math_gpa: 理工类《高等数学》平均学分绩点（文科可不填，传 0）
        dev_rank_percent: 发展素质测评专业同年级排名百分比（如 35 表示前 35%）
        integrity_ok: 无考试作弊/剽窃/违纪处分记录
        health_ok: 身心健康，能胜任研究生学习科研
        english_type: cet4 / cet6 / school / ielts / toefl / none
        english_score: 对应分数（school 传 60 表示通过）
        has_research_or_award: 是否有大创/论文/省级及以上竞赛奖励等学术创新表现
        is_fresh_graduate: 是否应届本科毕业生
        is_ordinary_undergrad: 是否普通本科招生计划录取
    """
    return _dumps(_eligibility_result(
        avg_gpa, min_course_gpa, failed_courses, general_credits, math_gpa,
        dev_rank_percent, integrity_ok, health_ok, english_type, english_score,
        has_research_or_award, is_fresh_graduate, is_ordinary_undergrad,
    ))


# --------------------------------------------------------------------------
# 工具 3：材料清单核对
# --------------------------------------------------------------------------
@mcp.tool()
def material_checklist(have: list[str], category: str = "普通推免") -> str:
    """根据学生已有材料，核对推免材料清单，输出缺失项与 P0/P1/P2 补齐优先级。

    Args:
        have: 已有材料名称或编号列表，如 ["成绩单", "身份证", "form"]
        category: 申报类型：普通推免 / 学术专长 / 支教团
    """
    return _dumps(_material_result(have, category))


# --------------------------------------------------------------------------
# 工具 4：政策条款精确检索
# --------------------------------------------------------------------------
def _tokens(text: str):
    text = text.lower()
    words = re.findall(r"[a-z0-9]+(?:\.[0-9]+)?", text)
    han = re.findall(r"[\u4e00-\u9fff]+", text)
    grams = []
    for seg in han:
        if len(seg) == 1:
            grams.append(seg)
        else:
            grams.extend(seg[i:i + 2] for i in range(len(seg) - 1))
    return set(words + grams)


@mcp.tool()
def search_policy(query: str, top_k: int = 3) -> str:
    """在校内推免政策条款库中做关键词精确检索，返回最相关条款原文与依据文号。

    Args:
        query: 学生问题或关键词，如“挂科两门还能推免吗”“绩点要求”“英语四级”
        top_k: 返回条款数量，默认 3
    """
    q = _tokens(query or "")
    if not q:
        return _dumps({"error": "query 不能为空"})
    scored = []
    for c in POLICY_CLAUSES:
        hay = (c["title"] + c["text"] + " ".join(c["tags"])).lower()
        ht = _tokens(hay)
        overlap = len(q & ht)
        tag_bonus = sum(1 for t in c["tags"] if t.lower() in (query or "").lower())
        score = overlap + tag_bonus * 2
        if score > 0:
            scored.append((score, c))
    scored.sort(key=lambda x: -x[0])
    results = []
    for score, c in scored[: max(1, min(int(top_k), len(POLICY_CLAUSES)))]:
        results.append({
            "clause_id": c["id"], "title": c["title"], "text": c["text"],
            "source": POLICY_DOC, "relevance": score,
        })
    if not results:
        return _dumps({"query": query, "results": [], "message": "条款库未命中，建议换关键词或咨询学院教务老师"})
    return _dumps({"query": query, "results": results})


# --------------------------------------------------------------------------
# 工具 5：面试题库抽取
# --------------------------------------------------------------------------
@mcp.tool()
def interview_questions(category: str = "全部", count: int = 6) -> str:
    """从推免面试题库按类别抽取题目，每题附答题提示。

    Args:
        category: 综合素质 / 科研竞赛 / 动机规划 / 压力题 / 全部
        count: 抽取数量（1-18）
    """
    return _dumps(_question_result(category, count))


# --------------------------------------------------------------------------
# 工具 6：任意数据导出为通用表格（Excel / CSV）
# --------------------------------------------------------------------------
def _md_cell(v) -> str:
    return str(v if v is not None else "").replace("|", "\\|").replace("\n", " ")


@mcp.tool()
def export_table(title: str, columns: list[str], rows: list, fmt: str = "xlsx", ctx: Context = None) -> str:
    """把任意行列数据导出为 Excel（.xlsx）或 CSV 文件，返回可点击下载链接与 Markdown 预览。

    Args:
        title: 表格标题，也作为工作表名与文件名，如“推免时间规划表”
        columns: 列名列表，如 ["阶段", "时间", "任务", "负责人"]
        rows: 数据行列表，每行是与 columns 等长的数组，或形如 {"阶段": "..."} 的对象
        fmt: 输出格式：xlsx（默认）或 csv
    """
    if not columns:
        return _dumps({"error": "columns 不能为空"})
    if len(columns) > 30:
        return _dumps({"error": "列数不能超过 30"})
    norm_rows = []
    for r in (rows or [])[:1000]:
        if isinstance(r, dict):
            norm_rows.append([r.get(c, "") for c in columns])
        elif isinstance(r, (list, tuple)):
            norm_rows.append([r[i] if i < len(r) else "" for i in range(len(columns))])
        else:
            norm_rows.append([str(r)] + [""] * (len(columns) - 1))
    base_name = re.sub(r"[\\/:*?\"<>|\r\n]", "_", (title or "表格").strip()) or "表格"
    fmt = (fmt or "xlsx").lower().strip()
    if fmt in ("csv", "xls", "excel"):
        buf = io.StringIO()
        w = csv.writer(buf)
        w.writerow(columns)
        w.writerows(norm_rows)
        data = ("\ufeff" + buf.getvalue()).encode("utf-8")
        fid, url = _save_bytes(data, f"{base_name}.csv", "csv", "text/csv; charset=utf-8", ctx)
        file_name = f"{base_name}.csv"
    else:
        wb = sheets.build_generic_workbook(title or "表格", columns, norm_rows)
        fid, url = _save_workbook(wb, f"{base_name}.xlsx", ctx)
        file_name = f"{base_name}.xlsx"
    preview_rows = norm_rows[:8]
    md = "| " + " | ".join(_md_cell(c) for c in columns) + " |\n"
    md += "| " + " | ".join("---" for _ in columns) + " |\n"
    for r in preview_rows:
        md += "| " + " | ".join(_md_cell(v) for v in r) + " |\n"
    if len(norm_rows) > 8:
        md += f"\n（仅预览前 8 行，共 {len(norm_rows)} 行）"
    return _dumps({
        "title": title,
        "file_name": file_name,
        "download_url": url,
        "row_count": len(norm_rows),
        "columns": columns,
        "preview_markdown": md,
        "note": "下载链接 48 小时内有效；回答用户时请给出 download_url 和 Markdown 预览。",
    })


# --------------------------------------------------------------------------
# 工具 7：推免资格自评表（Excel）
# --------------------------------------------------------------------------
@mcp.tool()
def generate_eligibility_report(
    avg_gpa: float,
    min_course_gpa: float,
    failed_courses: int,
    general_credits: float,
    math_gpa: float,
    dev_rank_percent: float,
    integrity_ok: bool,
    health_ok: bool,
    english_type: str = "cet4",
    english_score: float = 0,
    has_research_or_award: bool = True,
    is_fresh_graduate: bool = True,
    is_ordinary_undergrad: bool = True,
    ctx: Context = None,
) -> str:
    """生成《推免资格自评表.xlsx》：逐条列出政策要求、实际情况、判定结果、依据条款与改进建议。

    参数含义与 check_eligibility 完全一致。
    """
    result = _eligibility_result(
        avg_gpa, min_course_gpa, failed_courses, general_credits, math_gpa,
        dev_rank_percent, integrity_ok, health_ok, english_type, english_score,
        has_research_or_award, is_fresh_graduate, is_ordinary_undergrad,
    )
    wb = sheets.build_eligibility_workbook(result)
    date_str = datetime.now().strftime("%Y%m%d")
    name = f"推免资格自评表_{avg_gpa}绩点_{date_str}.xlsx"
    fid, url = _save_workbook(wb, name, ctx)
    pass_n = sum(1 for i in result["items"] if i["status"] == "pass")
    return _dumps({
        "file_name": name,
        "download_url": url,
        "eligible_basic": result["eligible_basic"],
        "conclusion": result["conclusion"],
        "passed": pass_n,
        "total_items": len(result["items"]),
        "failed_critical": result["failed_critical"],
        "warnings": result["warnings"] + result["failed_soft"],
        "note": "表格含两个工作表：资格自评、条款依据。请在回答中给出 download_url 并概括结论与未通过项。",
    })


# --------------------------------------------------------------------------
# 工具 8：推免材料准备清单（Excel）
# --------------------------------------------------------------------------
@mcp.tool()
def generate_material_checklist_file(have: list[str], category: str = "普通推免", ctx: Context = None) -> str:
    """生成《推免材料准备清单.xlsx》：标出已有/待准备状态、P0-P2 优先级、办理说明，可直接打印勾选。

    Args:
        have: 已有材料名称或编号列表，如 ["成绩单", "身份证", "英语四级"]
        category: 申报类型：普通推免 / 学术专长 / 支教团
    """
    result = _material_result(have, category)
    wb = sheets.build_material_workbook(result)
    date_str = datetime.now().strftime("%Y%m%d")
    name = f"推免材料准备清单_{date_str}.xlsx"
    fid, url = _save_workbook(wb, name, ctx)
    missing = result["missing"]
    return _dumps({
        "file_name": name,
        "download_url": url,
        "have_count": result["have_count"],
        "total": result["total"],
        "missing_p0": [x["name"] for x in missing["P0"]],
        "missing_p1": [x["name"] for x in missing["P1"]],
        "missing_p2": [x["name"] for x in missing["P2"]],
        "note": "回答中请给出 download_url，并优先提醒 P0 缺失材料。",
    })


# --------------------------------------------------------------------------
# 工具 9：推免面试题练习表（Excel）
# --------------------------------------------------------------------------
@mcp.tool()
def generate_interview_sheet(category: str = "全部", count: int = 10, ctx: Context = None) -> str:
    """生成《推免面试题练习表.xlsx》：含题目、答题提示、回答要点留空栏、自评打分栏与答题方法页。

    Args:
        category: 综合素质 / 科研竞赛 / 动机规划 / 压力题 / 全部
        count: 题目数量（1-18）
    """
    result = _question_result(category, count)
    if "error" in result:
        return _dumps(result)
    wb = sheets.build_interview_workbook(result)
    date_str = datetime.now().strftime("%Y%m%d")
    name = f"推免面试题练习表_{date_str}.xlsx"
    fid, url = _save_workbook(wb, name, ctx)
    return _dumps({
        "file_name": name,
        "download_url": url,
        "category": result["category"],
        "count": result["count"],
        "questions": [q["question"] for q in result["questions"]],
        "note": "回答中请给出 download_url，并可挑 2-3 道题直接展示。",
    })


# --------------------------------------------------------------------------
# 工具 10：推免院校申请追踪表（Excel 模板）
# --------------------------------------------------------------------------
@mcp.tool()
def generate_application_tracker(ctx: Context = None) -> str:
    """生成《推免院校申请追踪表.xlsx》：含夏令营/预推免/推免系统状态追踪（带下拉选项）和推免时间线两页。"""
    wb = sheets.build_tracker_workbook()
    date_str = datetime.now().strftime("%Y%m%d")
    name = f"推免院校申请追踪表_{date_str}.xlsx"
    fid, url = _save_workbook(wb, name, ctx)
    return _dumps({
        "file_name": name,
        "download_url": url,
        "sheets": ["申请追踪", "推免时间线"],
        "note": "回答中请给出 download_url，并说明每投递一个院校填一行、状态列可下拉选择。",
    })


# --------------------------------------------------------------------------
# 工具 11：个人陈述 Word 初稿（模板生成 docx）
# --------------------------------------------------------------------------
DOCX_MIME = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


@mcp.tool()
def generate_personal_statement_docx(
    major: str = "软件工程",
    gpa: float = 0,
    rank: str = "",
    english: str = "",
    awards: str = "",
    research: str = "",
    target_school: str = "",
    target_major: str = "",
    name: str = "",
    practice: str = "",
    extra: str = "",
    grade: str = "2028 届",
    ctx: Context = None,
) -> str:
    """生成《推免研究生个人陈述.docx》初稿：含称呼、五个部分、此致敬礼与落款，排版为宋体小四、1.5 倍行距、首行缩进。

    Args:
        major: 本科专业，如“软件工程”
        gpa: 平均学分绩点，如 3.6
        rank: 专业排名，如“5/120”
        english: 英语水平，如“CET-6 520”
        awards: 获奖情况，如“蓝桥杯省二等奖”
        research: 科研/项目/竞赛经历描述
        target_school: 申请院校，如“中国矿业大学”
        target_major: 申请专业/方向，如“软件工程”
        name: 申请人姓名，可留空
        practice: 学生工作/社会实践经历，可留空
        extra: 其他补充亮点，可留空
        grade: 年级届别，默认“2028 届”
    """
    data, tips = docs.build_personal_statement_docx(
        name=name, major=major, gpa=gpa, rank=rank, english=english,
        awards=awards, research=research, target_school=target_school,
        target_major=target_major, practice=practice, grade=grade, extra=extra,
    )
    date_str = datetime.now().strftime("%Y%m%d")
    name_part = (name.strip() or "初稿")
    file_name = f"推免个人陈述_{name_part}_{date_str}.docx"
    fid, url = _save_bytes(data, file_name, "docx", DOCX_MIME, ctx)
    return _dumps({
        "file_name": file_name,
        "download_url": url,
        "sections": ["学业基础", "科研与竞赛经历", "综合素质与实践经历", "报考动机与研究生规划", "结语"],
        "tips": tips,
        "note": "回答中请给出 download_url，并挑 2-3 条 tips 提醒用户按真实情况修改后再提交。",
    })


# --------------------------------------------------------------------------
# 工具 12：把大模型生成的文本导出为规范 Word 文档
# --------------------------------------------------------------------------
@mcp.tool()
def export_docx(title: str, paragraphs: list[str], author: str = "", ctx: Context = None) -> str:
    """把已有文本导出为排好版的 Word 文档（.docx）。支持 "# 标题" 一级标题、"## 标题" 二级标题、"- " 列表、普通段落自动首行缩进。

    Args:
        title: 文档标题
        paragraphs: 段落列表；可用 "# 标题" / "## 标题" 作为小标题，"- " 开头为列表项
        author: 副标题/作者信息，可留空
    """
    if not paragraphs:
        return _dumps({"error": "paragraphs 不能为空"})
    data = docs.build_generic_docx(title, paragraphs, author)
    safe = re.sub(r"[\\/:*?\"<>|\r\n]", "_", (title or "文档").strip()) or "文档"
    date_str = datetime.now().strftime("%Y%m%d")
    file_name = f"{safe}_{date_str}.docx"
    fid, url = _save_bytes(data, file_name, "docx", DOCX_MIME, ctx)
    return _dumps({
        "file_name": file_name,
        "download_url": url,
        "paragraph_count": len(paragraphs),
        "note": "回答中请给出 download_url，并说明文档中已包含哪些内容。",
    })


# --------------------------------------------------------------------------
# 工具 13：推免综合排名测算（可配置权重）
# --------------------------------------------------------------------------
def _recommend_rank_result(students: list[dict], slots: int = 0, gpa_weight: float = 0.85, bonus_weight: float = 0.15) -> dict:
    if not students:
        return {"error": "students 不能为空，请传入 [{name, gpa, bonus}, ...]"}
    if gpa_weight < 0 or bonus_weight < 0 or (gpa_weight + bonus_weight) <= 0:
        return {"error": "gpa_weight 与 bonus_weight 必须为非负数，且不能同时为 0"}
    wsum = float(gpa_weight) + float(bonus_weight)
    nw_gpa = round(float(gpa_weight) / wsum, 4)
    nw_bonus = round(float(bonus_weight) / wsum, 4)

    valid, invalid = [], []
    for i, s in enumerate(students):
        if not isinstance(s, dict):
            invalid.append({"index": i, "raw": s})
            continue
        try:
            gpa = float(s.get("gpa"))
            bonus = float(s.get("bonus", 0) or 0)
        except (TypeError, ValueError):
            invalid.append({"index": i, "raw": s})
            continue
        if not (0 <= gpa <= 5):
            invalid.append({"index": i, "raw": s, "reason": "gpa 需在 0-5 之间"})
            continue
        if not (0 <= bonus <= 5):
            invalid.append({"index": i, "raw": s, "reason": "bonus 需在 0-5 之间（综合加分折算为 0-5 分制）"})
            continue
        valid.append({"name": str(s.get("name") or f"学生{i + 1}"), "gpa": round(gpa, 4), "bonus": round(bonus, 4)})
    if not valid:
        return {"error": "没有有效的学生数据", "invalid": invalid}

    for v in valid:
        v["composite_score"] = round(v["gpa"] * nw_gpa + v["bonus"] * nw_bonus, 4)

    ordered = sorted(valid, key=lambda x: (-x["composite_score"], -x["gpa"], x["name"]))
    slots = int(slots or 0)
    cutoff_score = None
    if 0 < slots <= len(ordered):
        cutoff_score = ordered[slots - 1]["composite_score"]

    ranking = []
    for rank, v in enumerate(ordered, 1):
        if slots > 0:
            if rank <= slots:
                status = "预计入围"
            elif rank <= slots + 2:
                status = "擦边候补"
            else:
                status = "竞争激烈"
        else:
            status = "已排名"
        gap = round(v["composite_score"] - cutoff_score, 4) if cutoff_score is not None else None
        ranking.append({
            "rank": rank, "name": v["name"], "gpa": v["gpa"], "bonus": v["bonus"],
            "composite_score": v["composite_score"],
            "gap_to_cutoff": gap,
            "status": status,
        })

    borderline = []
    if slots > 0 and cutoff_score is not None and nw_bonus > 0:
        start = max(1, slots - 1)
        end = min(len(ranking), slots + 2)
        for row in ranking[start - 1:end]:
            need_composite = cutoff_score - row["composite_score"]
            if need_composite <= 0:
                bonus_needed = 0.0
                feasible = True
                advice = "目前已在入围线内，继续保持绩点、留意学院加分材料截止时间。"
            else:
                raw_need = need_composite / nw_bonus
                bonus_needed = round(max(0.0, row["bonus"] + raw_need), 2)
                feasible = bonus_needed <= 5.0
                if feasible:
                    advice = (f"还差 {round(need_composite, 3)} 综合分，若把综合加分从 {row['bonus']} 提到 "
                              f"{bonus_needed}（0-5 分制）即可追平第 {slots} 名；优先补齐省级及以上竞赛、大创、论文等可量化加分项。")
                else:
                    advice = (f"还差 {round(need_composite, 3)} 综合分，即使综合加分拉满 5.0 仍无把握，"
                              "建议同时提升后续学期绩点并准备备选院校。")
            borderline.append({
                "rank": row["rank"], "name": row["name"], "composite_score": row["composite_score"],
                "bonus_needed_0_5": bonus_needed, "feasible": feasible, "advice": advice,
            })

    tips = [
        "综合分 = 平均学分绩点 × 学业权重 + 综合加分 × 加分权重（默认 85% / 15%，可按学院细则调整 gpa_weight / bonus_weight）。",
        "综合加分需按学院当年细则折算为 0-5 分制（竞赛、大创、论文、参军、国际组织实习等）。",
        "即使排名目前擦边，优先保证后续学期不挂科、单科绩点不低于 1.00，再补齐加分项。",
    ]
    return {
        "model": {
            "gpa_weight": nw_gpa, "bonus_weight": nw_bonus,
            "formula": "综合分 = 平均学分绩点 × 学业权重 + 综合加分 × 加分权重",
            "slots": slots, "cutoff_score": cutoff_score, "student_count": len(ranking),
        },
        "ranking": ranking,
        "borderline_analysis": borderline,
        "tips": tips,
        "invalid": invalid,
        "basis_doc": POLICY_DOC,
        "disclaimer": "排名为按可配置权重的模拟测算，不代表学校正式结果；推免名额、加分细则与综合成绩计算办法以学院当年实施细则为准。",
    }


@mcp.tool()
def calc_recommend_rank(students: list[dict], slots: int = 0, gpa_weight: float = 0.85, bonus_weight: float = 0.15) -> str:
    """推免综合排名测算：按“绩点×权重 + 综合加分×权重”计算每名学生的综合分并排序，给出入围/擦边/竞争判断与差多少加分可追平的量化建议。

    Args:
        students: 学生列表，每项形如 {"name": "张三", "gpa": 3.62, "bonus": 1.5}；
                  gpa 为平均学分绩点（0-5），bonus 为综合加分折算分（0-5，未提供按 0）；
                  bonus 可包含竞赛、大创、论文、学生工作等按学院细则折算后的加分。
        slots: 推免名额数（正整数）；传入后可判断“预计入围 / 擦边候补 / 竞争激烈”，并给出追平名额线的加分建议；不传或 0 则只排名。
        gpa_weight: 学业成绩权重（默认 0.85；也支持传百分数如 85）。
        bonus_weight: 综合加分权重（默认 0.15；也支持传百分数如 15）。
    """
    return _dumps(_recommend_rank_result(students, slots, gpa_weight, bonus_weight))


# --------------------------------------------------------------------------
# 工具 14：申请材料与时间风险扫描
# --------------------------------------------------------------------------
def _parse_flexible_date(value) -> date | None:
    if not value:
        return None
    s = str(value).strip()
    s = s.replace("年", "-").replace("月", "-").replace("日", "").replace("/", "-").replace(".", "-")
    m = re.match(r"^(\d{4})-(\d{1,2})-(\d{1,2})", s)
    if m:
        try:
            return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        except ValueError:
            return None
    m = re.match(r"^(\d{4})(\d{2})(\d{2})$", s)
    if m:
        try:
            return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        except ValueError:
            return None
    return None


def _risk_scan_result(
    materials=None, deadlines=None, schools=None, current_date: str = "",
    avg_gpa: float = 0, min_course_gpa: float = 0, failed_courses: int = 0,
    general_credits: float = 0, math_gpa: float = 0, dev_rank_percent: float = 0,
    integrity_ok: bool = True, health_ok: bool = True,
    english_type: str = "none", english_score: float = 0,
    has_research_or_award: bool = True,
) -> dict:
    today = _parse_flexible_date(current_date) or date.today()
    risks, passed = [], []

    def add_risk(level, category, item, detail, action):
        risks.append({"level": level, "category": category, "item": item, "detail": detail, "action": action})

    # 1) 截止时间扫描
    deadline_rows = []
    nearest_days = None
    for d in (deadlines or []):
        if not isinstance(d, dict):
            continue
        name = str(d.get("name") or d.get("school") or "未命名节点")
        raw_deadline = d.get("deadline") or d.get("end") or d.get("date")
        dt = _parse_flexible_date(raw_deadline)
        if not dt:
            add_risk("低", "数据质量", f"{name} 截止时间无法识别", f"原始值：{raw_deadline}", "按 YYYY-MM-DD 格式补充截止日期后重新扫描")
            continue
        days = (dt - today).days
        deadline_rows.append({"name": name, "deadline": dt.isoformat(), "days_left": days})
        if days < 0:
            add_risk("高", "截止时间", f"{name} 已截止", f"截止日期 {dt.isoformat()}，已过期 {abs(days)} 天", "确认是否还有补交/下一批次机会，并尽快准备其他院校")
        else:
            nearest_days = days if nearest_days is None else min(nearest_days, days)
            if days <= 3:
                add_risk("高", "截止时间", f"{name} 仅剩 {days} 天", f"截止日期 {dt.isoformat()}", "今天马上完成提交并复核材料，避免卡点失效")
            elif days <= 7:
                add_risk("中", "截止时间", f"{name} 仅剩 {days} 天", f"截止日期 {dt.isoformat()}", "3 天内完成材料定稿并预约盖章")
            elif days <= 14:
                add_risk("低", "截止时间", f"{name} 还有 {days} 天", f"截止日期 {dt.isoformat()}", "列入日程提醒，提前准备电子扫描件")
    if deadline_rows and all(r["days_left"] > 14 for r in deadline_rows):
        passed.append("已登记的截止时间节点均在 14 天以外")
    deadline_rows.sort(key=lambda r: r["days_left"])

    # 2) 材料完整性扫描
    material_summary = None
    if materials is not None:
        mres = _material_result(list(materials))
        material_summary = {
            "have_count": mres["have_count"], "total": mres["total"],
            "missing_p0": [x["name"] for x in mres["missing"]["P0"]],
            "missing_p1": [x["name"] for x in mres["missing"]["P1"]],
            "missing_p2": [x["name"] for x in mres["missing"]["P2"]],
        }
        p0 = material_summary["missing_p0"]
        p1 = material_summary["missing_p1"]
        p2 = material_summary["missing_p2"]
        urgent = nearest_days is not None and nearest_days <= 14
        if p0:
            add_risk("高" if urgent else "中", "材料缺口", f"缺少 {len(p0)} 项 P0 硬性材料",
                     "、".join(p0), "优先办理并加盖公章，所有材料按“姓名-材料名称”命名扫描归档")
        if p1:
            add_risk("中" if urgent else "低", "材料缺口", f"缺少 {len(p1)} 项 P1 重要材料", "、".join(p1),
                     "提前撰写/联系推荐人，留出修改和签字时间")
        if p2:
            add_risk("低", "材料缺口", f"缺少 {len(p2)} 项 P2 加分材料", "、".join(p2), "整理规范化扫描件即可")
        if not p0:
            passed.append("P0 硬性材料已齐全")

    # 3) 院校考核/夏令营时间冲突扫描
    conflicts = []
    events = []
    for s in (schools or []):
        if not isinstance(s, dict):
            continue
        school = str(s.get("school") or s.get("name") or "未命名院校")
        st = _parse_flexible_date(s.get("start") or s.get("camp_start"))
        en = _parse_flexible_date(s.get("end") or s.get("camp_end")) or st
        if not st:
            add_risk("低", "数据质量", f"{school} 时间无法识别", f"原始值：{s}", "补充 start/end（YYYY-MM-DD）后重新扫描")
            continue
        if en < st:
            st, en = en, st
        events.append({"school": school, "start": st, "end": en})
        if en < today:
            add_risk("低", "时间节点", f"{school} 考核时间已结束", f"{st.isoformat()} 至 {en.isoformat()}", "如为往届数据可忽略；如为已参加活动请记录结果")
    for i in range(len(events)):
        for j in range(i + 1, len(events)):
            a, b = events[i], events[j]
            if a["start"] <= b["end"] and b["start"] <= a["end"]:
                overlap_days = (min(a["end"], b["end"]) - max(a["start"], b["start"])).days + 1
                conflicts.append({"schools": [a["school"], b["school"]],
                                  "detail": f"{a['school']}（{a['start'].isoformat()}~{a['end'].isoformat()}）与 "
                                            f"{b['school']}（{b['start'].isoformat()}~{b['end'].isoformat()}）重叠 {overlap_days} 天"})
                add_risk("中", "行程冲突", f"{a['school']} 与 {b['school']} 时间冲突",
                         f"考核时间重叠 {overlap_days} 天", "尽快联系院系确认能否调整场次，或按目标优先级取舍")
    if len(events) >= 2 and not conflicts:
        passed.append("已登记院校考核时间无冲突")

    # 4) 推免资格门槛扫描（当提供 avg_gpa 时执行）
    eligibility_summary = None
    if avg_gpa and avg_gpa > 0:
        eres = _eligibility_result(
            avg_gpa, min_course_gpa, int(failed_courses), general_credits, math_gpa,
            dev_rank_percent or 0, integrity_ok, health_ok, english_type, english_score,
            has_research_or_award, True, True,
        )
        eligibility_summary = {
            "eligible_basic": eres["eligible_basic"], "conclusion": eres["conclusion"],
            "failed_critical": eres["failed_critical"], "failed_soft": eres["failed_soft"],
            "warnings": eres["warnings"],
        }
        for item in eres["items"]:
            if item["status"] == "fail":
                level = "高"
                add_risk(level, "资格门槛", f"{item['item']}未达标",
                         f"要求：{item['requirement']}；实际：{item['actual']}",
                         item.get("advice") or "尽快核实口径并补齐差距")
        if not eres["failed_critical"] and not eres["failed_soft"]:
            passed.append("已提供的学业/资格数据均满足基本门槛")
        elif eres["failed_critical"]:
            pass

    if not deadlines and materials is None and not schools and not (avg_gpa and avg_gpa > 0):
        return {"error": "请至少提供 deadlines、materials、schools 或 avg_gpa 中的一项扫描数据"}

    order = {"高": 0, "中": 1, "低": 2}
    risks.sort(key=lambda r: order.get(r["level"], 3))
    counts = {lv: sum(1 for r in risks if r["level"] == lv) for lv in ("高", "中", "低")}
    score = min(100, counts["高"] * 30 + counts["中"] * 15 + counts["低"] * 5)
    level = "高" if score >= 50 else ("中" if score >= 20 else ("低" if score > 0 else "无"))
    top = next((r for r in risks if r["level"] == "高"), risks[0] if risks else None)
    summary = (f"共发现 {counts['高']} 项高风险、{counts['中']} 项中风险、{counts['低']} 项低风险，"
               f"总体风险等级：{level}。") + (f"最优先处理：{top['item']}——{top['action']}。" if top else "暂无需要处理的风险项。")
    return {
        "scan_date": today.isoformat(),
        "risk_level": level,
        "risk_score": score,
        "risk_counts": counts,
        "summary": summary,
        "risks": risks,
        "passed_checks": passed,
        "deadline_check": deadline_rows,
        "material_check": material_summary,
        "schedule_conflicts": conflicts,
        "eligibility_check": eligibility_summary,
        "disclaimer": "风险扫描基于你提供的信息与通用政策口径，最终以教务部、学院当年通知及目标院校要求为准。",
    }


@mcp.tool()
def risk_scan_application(
    materials: list[str] | None = None,
    deadlines: list[dict] | None = None,
    schools: list[dict] | None = None,
    current_date: str = "",
    avg_gpa: float = 0,
    min_course_gpa: float = 0,
    failed_courses: int = 0,
    general_credits: float = 0,
    math_gpa: float = 0,
    dev_rank_percent: float = 0,
    integrity_ok: bool = True,
    health_ok: bool = True,
    english_type: str = "none",
    english_score: float = 0,
    has_research_or_award: bool = True,
) -> str:
    """推免材料与时间风险扫描：检查截止时间倒计时、P0/P1/P2 材料缺口、多校考核时间冲突、资格门槛未达标项，输出按风险等级排序的清单与处理动作。

    Args:
        materials: 已有材料名称列表，如 ["成绩单", "身份证"]；传入后才会扫描材料缺口。
        deadlines: 截止时间节点列表，每项形如 {"name": "东南大学预推免", "deadline": "2026-09-20"}。
        schools: 目标院校考核/夏令营时间段列表，每项形如 {"school": "东南大学", "start": "2026-07-05", "end": "2026-07-08"}。
        current_date: 扫描基准日期（YYYY-MM-DD），默认今天。
        avg_gpa: 平均学分绩点（可选，>0 时同时做资格门槛扫描）。
        min_course_gpa: 单门课程最低学分绩点。
        failed_courses: 首次考核不及格课程门数。
        general_credits: 通识教育公选课学分。
        math_gpa: 理工类高等数学平均学分绩点（文科可传 0）。
        dev_rank_percent: 发展素质测评专业同年级排名百分比（如 25）。
        integrity_ok: 无作弊/剽窃/违纪记录。
        health_ok: 身心健康。
        english_type: cet4 / cet6 / school / ielts / toefl / none。
        english_score: 英语对应分数。
        has_research_or_award: 是否有大创/论文/省级及以上竞赛奖励。
    """
    return _dumps(_risk_scan_result(
        materials=materials, deadlines=deadlines, schools=schools, current_date=current_date,
        avg_gpa=avg_gpa, min_course_gpa=min_course_gpa, failed_courses=failed_courses,
        general_credits=general_credits, math_gpa=math_gpa, dev_rank_percent=dev_rank_percent,
        integrity_ok=integrity_ok, health_ok=health_ok, english_type=english_type,
        english_score=english_score, has_research_or_award=has_research_or_award,
    ))


# --------------------------------------------------------------------------
# 工具 15：成绩单文本解析
# --------------------------------------------------------------------------
def _parse_transcript_result(
    text: str,
    math_keywords: str = "高等数学,高数,数学分析",
    general_keywords: str = "通识,公选,选修",
) -> dict:
    if not text or not str(text).strip():
        return {"error": "text 不能为空：请粘贴成绩单课程文本，每行一门课，例如：高等数学 5学分 3.3"}
    math_kw = [k.strip() for k in (math_keywords or "").split(",") if k.strip()]
    gen_kw = [k.strip() for k in (general_keywords or "").split(",") if k.strip()]

    courses, warnings, skipped = [], [], []
    for lineno, raw_line in enumerate(str(text).splitlines(), 1):
        line = raw_line.strip().strip("|").strip()
        if not line:
            continue
        # 跳过表头、分隔线与汇总行
        if re.fullmatch(r"[-=|:\s]+", line):
            continue
        if not re.search(r"\d", line):
            continue
        if re.match(r"^(合计|总计|总学分|平均|加权|绩点合计|备注)", line) and not re.search(r"学分\s*\d|\d\s*学分", line):
            skipped.append({"line": lineno, "text": line.strip(), "reason": "汇总/表头行，已跳过"})
            continue

        # 学分
        cre_m = re.search(r"(\d+(?:\.\d+)?)\s*学分", line)
        gpa_m = re.search(r"(?:学分绩点|绩点)\s*[:：]?\s*(\d+(?:\.\d+)?)", line)
        score_m = (re.search(r"(?:成绩|分数)\s*[:：]?\s*(\d+(?:\.\d+)?)", line)
                   or re.search(r"(\d+(?:\.\d+)?)\s*分(?!学)", line))

        # 数值 token（用于无标签表格行）
        tokens = [t for t in re.split(r"[\s|,，;；/]+", line) if t]
        num_tokens = [t for t in tokens if re.fullmatch(r"\d+(?:\.\d+)?", t)]
        # 去掉行首序号（如 "1 高等数学 5 3.3"、"1. 高等数学 5 3.3"）
        stripped_line = re.sub(r"^\s*\d+(?:[.、)）]\s*|\s+)(?=[^\d\s])", "", line)
        if stripped_line != line:
            tokens = [t for t in re.split(r"[\s|,，;；/]+", stripped_line) if t]
            num_tokens = [t for t in tokens if re.fullmatch(r"\d+(?:\.\d+)?", t)]

        credits = float(cre_m.group(1)) if cre_m else None
        gpa = float(gpa_m.group(1)) if gpa_m else None
        score = float(score_m.group(1)) if score_m else None

        # 无“学分”字样：按列取数（常见：课程名 学分 绩点 [成绩]）
        if credits is None and num_tokens:
            credits = float(num_tokens[0])
        if gpa is None and num_tokens:
            # 若第一个数值已被当作学分，绩点只从后续数值里找 0-5 的数
            if credits is not None and abs(float(num_tokens[0]) - credits) < 1e-9:
                rest_tokens = num_tokens[1:]
            else:
                rest_tokens = [t for t in num_tokens if abs(float(t) - credits) > 1e-9] if credits is not None else num_tokens
            cand = [float(t) for t in rest_tokens if 0 <= float(t) <= 5.0]
            if cand:
                gpa = cand[-1]

        # 名称：取行首到第一个数字/标签前的文本
        name_part = re.split(r"\d|学分|绩点|成绩|分数", stripped_line)[0]
        name = name_part.strip(" \t-—:：|,，、")
        name = re.sub(r"[（(\[【]\s*$", "", name).strip()

        if not name or credits is None or gpa is None:
            reason = "缺少课程名"
            if credits is None:
                reason = "缺少学分"
            elif gpa is None:
                reason = "缺少绩点" + (f"（识别到成绩 {score:g}，请补充换算后的绩点）" if score is not None else "")
            skipped.append({"line": lineno, "text": line, "reason": reason})
            continue
        if not (0 <= gpa <= 5) or credits <= 0 or credits > 30:
            skipped.append({"line": lineno, "text": line, "reason": "学分或绩点数值异常，已跳过"})
            continue

        tags = []
        if any(k in name for k in math_kw):
            tags.append("高等数学")
        if any(k in name for k in gen_kw):
            tags.append("通识公选")
        if gpa < 1.0 or "不及格" in line or "挂科" in line:
            tags.append("不及格")
        courses.append({"name": name, "credits": credits, "gpa": gpa, "tags": tags})

    if not courses:
        return {
            "error": "未能从文本中识别出任何课程，请按“课程名 学分 绩点”每行一门提供（如：高等数学 5 3.3）",
            "skipped_lines": skipped,
            "hint": "支持空格/制表符/竖线/逗号分隔，也支持“高等数学 5学分 3.3”“课程名|5|3.3”等写法",
        }

    wres = _weighted_gpa_result(courses)
    general_credits = round(sum(c["credits"] for c in courses if "通识公选" in c["tags"]), 2)
    failed_courses = sum(1 for c in courses if "不及格" in c["tags"])
    failed_names = [c["name"] for c in courses if "不及格" in c["tags"]]
    math_courses = [c for c in courses if "高等数学" in c["tags"]]
    math_gpa = None
    if math_courses:
        math_gpa = round(sum(c["credits"] * c["gpa"] for c in math_courses) / sum(c["credits"] for c in math_courses), 4)
    low_courses = [{"name": c["name"], "gpa": c["gpa"]} for c in courses if c["gpa"] < 1.0]

    summary = {
        "avg_gpa": wres.get("weighted_gpa"),
        "min_course_gpa": wres.get("min_course_gpa"),
        "failed_courses": failed_courses,
        "general_credits": general_credits,
        "math_gpa": math_gpa,
    }
    if skipped:
        warnings.append(f"有 {len(skipped)} 行未参与计算，请核对 skipped_lines（常见原因：缺绩点、汇总行、格式不规范）")
    if low_courses:
        warnings.append(f"检测到 {len(low_courses)} 门课程绩点低于 1.00（或标注不及格）：" + "、".join(c["name"] for c in low_courses))
    if math_gpa is None:
        warnings.append("未识别到高等数学类课程，math_gpa 为空；理工类专业请手动补充")
    warnings.append("不及格门数按绩点<1.00 统计，仅作初筛参考；“首次考核不及格”口径以教务系统记录为准。")

    return {
        "course_count": len(courses),
        "courses": courses,
        "weighted_gpa_result": {
            "weighted_gpa": wres.get("weighted_gpa"),
            "total_credits": wres.get("total_credits"),
            "min_course_gpa": wres.get("min_course_gpa"),
            "meets_avg_3_00": wres.get("meets_avg_3_00"),
            "meets_each_course_1_00": wres.get("meets_each_course_1_00"),
        },
        "summary_for_check_eligibility": summary,
        "failed_course_names": failed_names,
        "unrecognized_lines": skipped,
        "warnings": warnings,
        "next_step": "将 summary_for_check_eligibility 中的 avg_gpa、min_course_gpa、failed_courses、general_credits、math_gpa 连同 dev_rank_percent、english_type/english_score、integrity_ok、health_ok 一起传给 check_eligibility 进行完整资格判定。",
        "basis_doc": POLICY_DOC,
        "disclaimer": "解析结果依赖输入文本准确性，最终以教务系统成绩单原件和学院审核为准。",
    }


@mcp.tool()
def parse_transcript(text: str, math_keywords: str = "高等数学,高数,数学分析", general_keywords: str = "通识,公选,选修") -> str:
    """解析粘贴的成绩单文本（每行一门课，如“高等数学 5学分 3.3”或“课程名|5|3.3”），自动提取课程学分与绩点，计算加权绩点、最低单科绩点、不及格门数、通识公选学分与高数绩点，并生成可直接传给 check_eligibility 的参数摘要。

    Args:
        text: 成绩单原文文本，每行一门课程，支持空格/制表符/竖线/逗号分隔；
              常见写法：高等数学 5 3.3；高等数学 5学分 绩点3.3；线性代数|3|2.8；大学物理 4学分 3.0 成绩85
        math_keywords: 识别高等数学类课程的关键词，逗号分隔，默认“高等数学,高数,数学分析”
        general_keywords: 识别通识公选课的关键词，逗号分隔，默认“通识,公选,选修”
    """
    return _dumps(_parse_transcript_result(text, math_keywords, general_keywords))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--transport", default="sse", choices=["sse", "streamable-http", "stdio"])
    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    mcp.settings.host = args.host
    mcp.settings.port = args.port
    mcp.run(transport=args.transport)