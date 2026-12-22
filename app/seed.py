# -*- coding: utf-8 -*-
"""演示数据初始化：账号、政策库、规则参数、材料、申请、复核任务与 Agent 记录。"""
import json
import sys
from datetime import date, datetime, timedelta

from sqlalchemy.orm import Session

from .config import MCP_DIR
from .models import (
    AgentMessage, AgentSession, AgentTask, Announcement, Application, MaterialItem,
    Notification, PolicyClause, PolicyDoc, PolicyNote, ReviewTask, RuleConfig, SchoolInfo,
    Setting, StudentProfile, ToolCallLog, User,
)
from .security import hash_password
from .services.materials import ensure_materials
from .services.rules import DEFAULT_RULES

if str(MCP_DIR) not in sys.path:
    sys.path.insert(0, str(MCP_DIR))
from data import POLICY_CLAUSES, POLICY_DOC  # noqa: E402

DEMO_PASSWORD = "123456"
TODAY = date.today()


def _d(days: int) -> str:
    return (TODAY + timedelta(days=days)).strftime("%Y-%m-%d")


PEERS = [
    ("李思远", "2023", "安全工程2301", 3.86, 2.10, 5, 120, 18, "cet6", 512, True),
    ("王雨桐", "2023", "安全工程2301", 3.74, 1.65, 3, 118, 22, "cet6", 468, True),
    ("陈嘉豪", "2023", "安全工程2302", 3.61, 0.90, 2, 116, 31, "cet4", 502, True),
    ("刘子涵", "2023", "安全工程2302", 3.55, 1.20, 1, 112, 27, "cet4", 451, False),
    ("赵天宇", "2023", "安全工程2301", 3.48, 0.60, 0, 110, 35, "cet4", 433, False),
    ("孙悦", "2023", "安全工程2302", 3.39, 0.80, 2, 108, 42, "cet4", 428, True),
    ("周浩", "2023", "安全工程2301", 3.28, 0.45, 1, 105, 48, "cet4", 415, False),
    ("吴梦", "2023", "安全工程2302", 3.16, 0.30, 2, 102, 55, "cet4", 402, False),
    ("郑一鸣", "2023", "安全工程2301", 3.05, 0.20, 3, 100, 61, "cet4", 391, False),
]


def seed_all(db: Session) -> bool:
    if db.query(User).count():
        return False

    admin = User(username="admin", password_hash=hash_password(DEMO_PASSWORD), name="系统管理员",
                 role="admin", email="admin@cumt.edu.cn", college="教务部")
    teacher = User(username="teacher", password_hash=hash_password(DEMO_PASSWORD), name="王老师",
                   role="teacher", email="teacher@cumt.edu.cn", college="安全工程学院")
    student = User(username="student", password_hash=hash_password(DEMO_PASSWORD), name="张明",
                   role="student", student_no="2023010101", college="安全工程学院",
                   major="安全工程", class_name="安全工程2301", email="student@cumt.edu.cn")
    db.add_all([admin, teacher, student])
    db.flush()

    db.add(StudentProfile(
        user_id=student.id, gpa=3.42, min_course_gpa=1.60, failed_courses=1, general_credits=12,
        math_gpa=3.20, dev_rank_percent=28, english_type="cet4", english_score=486,
        integrity_ok=True, health_ok=True, has_research_or_award=True, bonus_score=1.25,
        rank_in_major=12, major_total=96,
        target_schools=json.dumps([
            {"school": "东南大学", "major": "安全科学与工程", "deadline": _d(26)},
            {"school": "中国科学技术大学", "major": "火灾科学", "deadline": _d(41)},
        ], ensure_ascii=False),
    ))

    peers = []
    for i, (name, grade, klass, gpa, bonus, failed, general, dev, etype, escore, research) in enumerate(PEERS, 1):
        u = User(username=f"student{i + 1}", password_hash=hash_password(DEMO_PASSWORD), name=name,
                 role="student", student_no=f"20230101{i + 1:02d}", college="安全工程学院",
                 major="安全工程", class_name=klass, email=f"student{i + 1}@cumt.edu.cn")
        db.add(u)
        db.flush()
        db.add(StudentProfile(
            user_id=u.id, gpa=gpa, min_course_gpa=1.2 if failed == 0 else 0.8, failed_courses=failed,
            general_credits=general, math_gpa=round(gpa - 0.15, 2), dev_rank_percent=dev,
            english_type=etype, english_score=escore, integrity_ok=True, health_ok=True,
            has_research_or_award=research, bonus_score=bonus,
            rank_in_major=i, major_total=96, target_schools="[]",
        ))
        peers.append(u)
    db.flush()

    # ---------------- 政策库 ----------------
    doc = PolicyDoc(
        title=POLICY_DOC, doc_no="中矿大教字〔2021〕19 号", version="v1.0", status="published",
        effective_date="2021-09-01",
        summary="中国矿业大学免试硕士研究生推荐办法（修订），规定推免基本条件、学习成绩要求与推荐流程。",
        content="\n".join(f"{c['title']}\n{c['text']}" for c in POLICY_CLAUSES),
        created_by=admin.id,
    )
    db.add(doc)
    db.flush()
    for c in POLICY_CLAUSES:
        db.add(PolicyClause(doc_id=doc.id, clause_id=c["id"], title=c["title"], text=c["text"],
                            tags=json.dumps(c["tags"], ensure_ascii=False)))

    db.add(PolicyDoc(
        title="安全工程学院 2027 届推免工作实施细则（征求意见稿）", doc_no="安全教务〔2026〕7 号",
        version="v0.9", status="draft", effective_date=_d(30),
        summary="学院层面实施细则草案：名额分配、综合成绩计算办法、加分认定范围。",
        content="一、名额分配：按专业人数与近三年推免质量分配。\n二、综合成绩：学业成绩 85% + 综合加分 15%。\n三、加分认定：省级及以上竞赛、大创、论文、参军入伍等。",
        created_by=admin.id,
    ))

    # ---------------- 政策解读 / 升学指南 ----------------
    notes = [
        ("推免基本条件逐条解读：这 7 条最容易踩坑", "政策解读",
         "把办法里的 7 条基本条件翻译成可操作的自查清单。",
         "一、身份条件\n应届普通本科生，不含专升本、第二学士学位、独立学院学生。\n\n"
         "二、发展素质测评\n要求专业同年级排名前 60%，很多同学只盯绩点，忽略了测评排名。\n\n"
         "三、诚信与纪律\n考试作弊、剽窃、违纪处分任何一项都会直接失去资格。\n\n"
         "四、学术与创新能力\n大创、论文、省级及以上竞赛奖励满足其一即可，但这是面试加分的重要来源。\n\n"
         "五、学习成绩（最容易踩坑的一条）\n平均学分绩点 ≥ 3.00；每门课程 ≥ 1.00；首次考核不及格 ≤ 2 门；"
         "通识公选 ≥ 10 学分；理工类高等数学 ≥ 3.00。五个条件同时满足才算过。\n\n"
         "六、同等条件优先推荐\n高水平竞赛全国前两档、参军入伍、国际组织实习。\n\n"
         "七、身心健康\n需要能胜任研究生阶段学习与科研。"),
        ("综合成绩 85% + 15% 怎么算：给擦边同学的提分路线", "政策解读",
         "绩点差 0.1 和加分差 0.5 分别值多少分，怎么排优先级。",
         "综合分 = 平均学分绩点 × 85% + 综合加分 × 15%（以学院当年细则为准）。\n\n"
         "举例：A 同学绩点 3.60、加分 1.0，综合分 = 3.06 + 0.15 = 3.21；"
         "B 同学绩点 3.50、加分 2.0，综合分 = 2.975 + 0.30 = 3.275，B 反超。\n\n"
         "结论：加分权重虽然只有 15%，但加分从 1.0 提到 2.0 相当于绩点提高约 0.19。"
         "擦边同学优先补齐可量化的省级竞赛、大创结题、论文等加分项。"),
        ("推免时间线：从大三下到大四十月该做什么", "升学指南",
         "按月份拆分的行动清单，附每阶段产出物。",
         "3—5 月：核对绩点与排名，补齐通识公选学分，确定目标院校范围。\n"
         "5—6 月：准备成绩单、排名证明、个人陈述、推荐信，形成材料母版。\n"
         "6—7 月：投递夏令营，参加考核并记录结果。\n"
         "8—9 月：关注预推免公告，参加复试，及时确认待录取。\n"
         "9 月下旬：推免服务系统填报志愿，接收并确认待录取。\n"
         "10 月：学院公示、材料归档。"),
        ("个人陈述怎么写：四段结构 + 三个常见错误", "升学指南",
         "把个人陈述拆成学业基础、科研竞赛、综合素质、报考动机四段。",
         "结构建议：\n1. 学业基础：绩点、排名、核心课程，用数字说话。\n"
         "2. 科研与竞赛：讲清你负责的模块、方法、结果，不要罗列项目名。\n"
         "3. 综合素质：学生工作、实践、团队协作，选一个能体现持续投入的例子。\n"
         "4. 报考动机与规划：为什么是这所学校、这个方向，研究生阶段打算做什么。\n\n"
         "常见错误：通篇形容词没有数字；把团队成果写成个人成果；目标院校与方向写得含糊。"),
        ("材料清单：P0 一定要先办的 4 项", "升学指南",
         "缺一项就可能卡在资格审核环节的材料。",
         "P0（硬性）：推免申请表、成绩单（盖章）、身份证与学生证复印件、排名证明。\n"
         "P1（常规）：英语水平证明、个人陈述、科研成果证明、专家推荐信。\n"
         "P2（完善）：获奖证书扫描件、夏令营/预推免材料。\n\n"
         "建议把 P0 材料在第一周内办完，盖章类材料最容易因为流程排队延误。"),
    ]
    for title, category, summary, content in notes:
        db.add(PolicyNote(title=title, category=category, summary=summary, content=content,
                          author_id=teacher.id, published=True, views=12))

    # ---------------- 公告与院校 ----------------
    announcements = [
        ("2027 届推免工作预通知：预计 9 月上旬发布实施细则", "政策公告",
         "学院预计于 9 月上旬发布 2027 届推免实施细则与名额分配方案，请同学们提前核对绩点、排名与材料。", True),
        ("平台上线：资格自评、排名测算、材料扫描全部开放", "系统公告",
         "升学指导与推免服务平台正式上线，学生可用学号登录，政策老师在工作台处理复核任务。", False),
        ("推免政策宣讲会（线上）：本周五 19:00", "政策公告",
         "王老师将逐条解读推免办法与学院细则，并对常见材料问题做答疑，会议链接见站内通知。", False),
        ("材料提交截止提醒：P0 材料请提前一周准备", "政策公告",
         "成绩单盖章、排名证明等流程需要时间，建议至少提前一周启动。", False),
    ]
    for title, category, body, pinned in announcements:
        db.add(Announcement(title=title, category=category, body=body, pinned=pinned))

    schools = [
        ("东南大学", "985", "安全科学与工程", _d(26), "预推免以学科方向分组面试，重视科研经历"),
        ("中国科学技术大学", "985", "火灾科学国家重点实验室", _d(41), "需提前联系导师，夏令营优营优先"),
        ("中南大学", "985", "安全科学与工程", _d(12), "材料截止较早，注意成绩单盖章"),
        ("同济大学", "985", "土木与安全", _d(35), "考核含英文面试"),
        ("北京理工大学", "985", "安全工程", _d(48), "预推免名额较多"),
        ("大连理工大学", "985", "化工安全", _d(52), "需提交科研计划书"),
        ("中国矿业大学", "211", "安全科学与工程", _d(20), "本校推免，导师双向选择"),
        ("西安交通大学", "985", "公共安全", _d(58), "重视数学与编程基础"),
    ]
    for name, level, major, deadline, note in schools:
        db.add(SchoolInfo(name=name, level=level, major=major, deadline=deadline, note=note))

    # ---------------- 规则参数与设置 ----------------
    for key, (value, label, group) in DEFAULT_RULES.items():
        db.add(RuleConfig(key=key, value=value, label=label, group=group, updated_by="system"))
    db.add(Setting(key="mcp_mode", value="local"))
    db.add(Setting(key="mcp_url", value="http://127.0.0.1:8000/mcp"))
    db.flush()

    # ---------------- 材料与申请 ----------------
    for u in [student] + peers[:4]:
        items = ensure_materials(db, u.id)
        for m in items:
            if m.name in ("成绩单", "身份证及学生证复印件", "推免申请表"):
                m.status = "ready"
            elif m.name in ("排名证明", "英语水平证明"):
                m.status = "preparing"

    apps = [
        (student, "东南大学", "安全科学与工程", "985", "已入营", "未开始", "未填报", "准备中", _d(26),
         "预推免面试在 9 月中旬，需准备英文自我介绍"),
        (student, "中国科学技术大学", "火灾科学", "985", "未报名", "已报名", "未填报", "待补充", _d(41),
         "需提前联系导师并提交科研计划"),
        (student, "中南大学", "安全科学与工程", "985", "未报名", "未报名", "未填报", "准备中", _d(12),
         "材料截止最早，P0 材料需优先办理"),
        (peers[0], "东南大学", "安全科学与工程", "985", "已入营", "未开始", "未填报", "已完成", _d(26), ""),
        (peers[1], "同济大学", "土木与安全", "985", "未报名", "已报名", "未填报", "准备中", _d(35), ""),
    ]
    for stu, school, major, level, camp, pre, system, material, deadline, note in apps:
        db.add(Application(student_id=stu.id, school=school, major=major, level=level,
                           camp_status=camp, pre_status=pre, system_status=system,
                           material_status=material, deadline=deadline, note=note))

    # ---------------- 复核任务 ----------------
    reviews = [
        (peers[0], "eligibility", f"{peers[0].name} · 推免资格判定", "pending", "P1",
         {"result": {"conclusion": "符合推免基本条件", "failed_critical": [], "warnings": ["高等数学绩点需确认"]}},
         "", "", None),
        (peers[1], "risk", f"{peers[1].name} · 申请风险复核", "pending", "P0",
         {"deadlines": [{"name": "同济大学 土木与安全", "deadline": _d(35)}],
          "result": {"counts": {"high": 2, "medium": 1, "low": 0}}},
         "", "", None),
        (peers[2], "statement", f"{peers[2].name} · 个人陈述定稿", "pending", "P1",
         {"file": "推免个人陈述_陈嘉豪.docx", "target": "东南大学 安全科学与工程"}, "", "", None),
        (peers[3], "eligibility", f"{peers[3].name} · 推免资格判定", "approved", "P1",
         {"result": {"conclusion": "符合推免基本条件"}},
         "符合基本条件，可按学院细则继续申报", "绩点与公选学分均达标，注意补齐英语六级", None),
    ]
    for stu, rtype, title, status, priority, snapshot, conclusion, comment, _ in reviews:
        db.add(ReviewTask(
            student_id=stu.id, type=rtype, title=title, status=status, priority=priority,
            snapshot=json.dumps(snapshot, ensure_ascii=False), conclusion=conclusion, comment=comment,
            reviewer_id=teacher.id if status != "pending" else None,
            reviewed_at=datetime.now() - timedelta(hours=6) if status != "pending" else None,
        ))

    # ---------------- Agent 会话与任务记录 ----------------
    session = AgentSession(user_id=student.id, title="推免资格与院校选择")
    db.add(session)
    db.flush()
    db.add(AgentMessage(session_id=session.id, role="user", content="我的绩点 3.42，能保研吗？"))
    db.add(AgentMessage(
        session_id=session.id, role="agent", intent="eligibility",
        content="初筛结论：符合推免基本条件（10/12 项达标）。外语水平需再确认，资格结论已提交政策老师复核。",
        tool_calls=json.dumps([{"tool": "check_eligibility", "ok": True, "duration_ms": 12}], ensure_ascii=False),
    ))
    db.add(AgentTask(
        user_id=student.id, session_id=session.id, type="eligibility", title="我的绩点 3.42，能保研吗？",
        status="needs_review", risk_level="medium", needs_review=True,
        output_json=json.dumps({"reply": "初筛结论：符合推免基本条件（10/12 项达标），已提交老师复核。"}, ensure_ascii=False),
    ))
    for stu, intent, text, status in [
        (peers[0], "policy_qa", "推免对英语四级有要求吗", "completed"),
        (peers[1], "risk", "我的材料来不来得及交同济", "needs_review"),
        (peers[2], "statement", "帮我写一份个人陈述", "needs_review"),
    ]:
        db.add(AgentTask(user_id=stu.id, type=intent, title=text, status=status,
                         risk_level="medium" if status != "completed" else "low",
                         needs_review=status == "needs_review",
                         output_json=json.dumps({"reply": f"{text} —— 已由平台 Agent 调用 MCP 工具处理。"}, ensure_ascii=False)))

    for tool, ms, ok in [("check_eligibility", 14, True), ("search_policy", 6, True),
                         ("calc_recommend_rank", 9, True), ("risk_scan_application", 18, True),
                         ("generate_eligibility_report", 220, True), ("parse_transcript", 11, True),
                         ("export_table", 180, True), ("generate_personal_statement_docx", 260, True)]:
        db.add(ToolCallLog(user_id=student.id, tool=tool, ok=ok, duration_ms=ms,
                           summary="演示数据", args="{}"))

    # ---------------- 通知 ----------------
    db.add(Notification(user_id=student.id, title="复核结果：通过",
                        body="刘子涵的资格判定复核通过。", kind="review", read=True))
    db.add(Notification(user_id=student.id, title="你的资格判定已进入复核队列",
                        body="王老师将在 1 个工作日内处理，结果会通过站内通知发送。",
                        kind="review", link="/app.html#/student/reviews"))
    db.add(Notification(user_id=teacher.id, title="新的复核任务：王雨桐 · 申请风险复核",
                        body="存在 2 项高风险，请优先处理。", kind="review", link="/app.html#/teacher/reviews"))

    db.commit()
    return True
