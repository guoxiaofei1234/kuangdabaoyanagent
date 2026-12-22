# -*- coding: utf-8 -*-
"""MCP 工具适配层。

统一封装 external MCP 服务暴露的 15 个工具，对上层（Agent 编排 / 业务接口）提供：

    adapter.call(tool_name, args, user=..., db=..., task_id=...)

两种运行模式：
    local —— 进程内直接调用 mcp_service/server.py 中的工具函数（零网络依赖，默认）
    http  —— 通过 MCP 协议（Streamable HTTP / SSE）访问独立部署的 MCP 服务

无论哪种模式，生成类工具返回的 download_url 都会被"接管"：文件落到平台存储、
登记 generated_files 表，并把地址改写为平台自己的下载接口，保证学生端可访问且可审计。
"""
from __future__ import annotations

import asyncio
import json
import re
import sys
import time
import uuid
from pathlib import Path

import httpx
from sqlalchemy.orm import Session

from ..config import FILES_DIR, MCP_DIR, MCP_GEN_DIR, MCP_MODE, MCP_URL
from ..models import GeneratedFile, Setting, ToolCallLog, User

# --------------------------------------------------------------------------
# 工具元数据（管理后台展示 / Agent 决策时参考）
# --------------------------------------------------------------------------
TOOL_SPECS = [
    {"name": "search_policy", "label": "政策条款检索", "group": "政策", "output": "text",
     "desc": "按关键词精确检索政策条款原文，返回条款与文号"},
    {"name": "check_eligibility", "label": "推免资格判定", "group": "判定", "output": "json",
     "desc": "规则引擎逐条判定推免基本资格，输出结论、不通过项与依据"},
    {"name": "calc_weighted_gpa", "label": "加权绩点计算", "group": "计算", "output": "json",
     "desc": "按 Σ(学分×绩点)/Σ学分 计算加权绩点并判断 3.00 门槛"},
    {"name": "parse_transcript", "label": "成绩单解析", "group": "计算", "output": "json",
     "desc": "解析成绩单文本，得到课程、学分、加权绩点与资格判定参数"},
    {"name": "calc_recommend_rank", "label": "综合排名测算", "group": "计算", "output": "json",
     "desc": "按绩点/加分权重测算综合分排名、入围线与擦边提分空间"},
    {"name": "material_checklist", "label": "材料清单核对", "group": "判定", "output": "json",
     "desc": "比对已有材料，输出缺失清单与 P0/P1/P2 优先级"},
    {"name": "risk_scan_application", "label": "材料与时间风险扫描", "group": "判定", "output": "json",
     "desc": "扫描截止时间、材料缺口、考核冲突与资格门槛风险"},
    {"name": "interview_questions", "label": "面试题库", "group": "资源", "output": "json",
     "desc": "按类别抽取面试题并附答题提示"},
    {"name": "export_table", "label": "通用表格导出", "group": "文件", "output": "file",
     "desc": "把任意数据导出为 xlsx / csv 并返回下载链接"},
    {"name": "generate_eligibility_report", "label": "生成资格自评表", "group": "文件", "output": "file",
     "desc": "生成《推免资格自评表》Excel（判定着色 + 条款依据页）"},
    {"name": "generate_material_checklist_file", "label": "生成材料准备清单", "group": "文件", "output": "file",
     "desc": "生成《推免材料准备清单》Excel（勾选栏 + 优先级）"},
    {"name": "generate_interview_sheet", "label": "生成面试练习表", "group": "文件", "output": "file",
     "desc": "生成《推免面试题练习表》Excel（答题方法页）"},
    {"name": "generate_application_tracker", "label": "生成申请追踪表", "group": "文件", "output": "file",
     "desc": "生成《推免院校申请追踪表》Excel（状态下拉）"},
    {"name": "generate_personal_statement_docx", "label": "生成个人陈述初稿", "group": "文件", "output": "file",
     "desc": "生成个人陈述 Word 初稿并给出修改建议"},
    {"name": "export_docx", "label": "文本导出 Word", "group": "文件", "output": "file",
     "desc": "把整理好的文本导出为规范排版的 Word 文档"},
]
TOOL_NAMES = [t["name"] for t in TOOL_SPECS]

_MIME = {
    "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "csv": "text/csv",
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
}


class MCPToolError(RuntimeError):
    pass


# --------------------------------------------------------------------------
# 本地模式：进程内加载 MCP 服务模块
# --------------------------------------------------------------------------
_server_module = None


def _load_local_server():
    global _server_module
    if _server_module is not None:
        return _server_module
    mcp_dir = str(MCP_DIR)
    if mcp_dir not in sys.path:
        sys.path.insert(0, mcp_dir)
    import os

    os.environ["MCP_GEN_DIR"] = str(MCP_GEN_DIR)
    import server as mcp_server  # noqa: WPS433  (mcp_service/server.py)

    _server_module = mcp_server
    return _server_module


def _call_local(tool: str, args: dict) -> str:
    module = _load_local_server()
    fn = getattr(module, tool, None)
    if fn is None:
        raise MCPToolError(f"未知的 MCP 工具：{tool}")
    return fn(**args)


# --------------------------------------------------------------------------
# HTTP 模式：通过 MCP 协议调用
# --------------------------------------------------------------------------
async def _http_call_async(tool: str, args: dict, url: str) -> str:
    from mcp import ClientSession

    if url.rstrip("/").endswith("/sse"):
        from mcp.client.sse import sse_client as connector
        ctx = connector(url)
    else:
        from mcp.client.streamable_http import streamablehttp_client as connector
        ctx = connector(url)

    async with ctx as streams:
        read, write = streams[0], streams[1]
        async with ClientSession(read, write) as session:
            await session.initialize()
            result = await session.call_tool(tool, args)
            chunks = []
            for item in result.content or []:
                text = getattr(item, "text", None)
                if text:
                    chunks.append(text)
            return "\n".join(chunks)


def _call_http(tool: str, args: dict, url: str) -> str:
    return asyncio.run(_http_call_async(tool, args, url))


# --------------------------------------------------------------------------
# 适配器
# --------------------------------------------------------------------------
class MCPAdapter:
    def __init__(self, db: Session | None = None):
        self.db = db
        self.mode = MCP_MODE
        self.url = MCP_URL
        if db is not None:
            row = db.get(Setting, "mcp_mode")
            if row and row.value:
                self.mode = row.value
            row = db.get(Setting, "mcp_url")
            if row and row.value:
                self.url = row.value

    # ------------------------------------------------------------------
    def call(self, tool: str, args: dict | None = None, *, user: User | None = None,
             task_id: int | None = None, db: Session | None = None) -> dict:
        """调用工具，返回统一结构：

        {"ok": bool, "tool": str, "data": dict|None, "raw": str, "error": str, "duration_ms": int}
        """
        db = db or self.db
        args = dict(args or {})
        args.pop("ctx", None)
        started = time.time()
        raw, error = "", ""
        try:
            if self.mode == "http":
                raw = _call_http(tool, args, self.url)
            else:
                raw = _call_local(tool, args)
        except Exception as exc:  # 工具异常不抛出，交给上层降级
            error = f"{type(exc).__name__}: {exc}"
        duration = int((time.time() - started) * 1000)

        data = None
        if not error:
            try:
                data = json.loads(raw) if isinstance(raw, str) else raw
            except (json.JSONDecodeError, TypeError):
                data = {"text": raw}
            if isinstance(data, dict) and data.get("error"):
                error = str(data.get("error"))

        if data and not error and db is not None:
            data = self._ingest_files(data, tool, user, db)
            db.commit()

        self._log(db, tool, args, error, duration, data, user, task_id)
        return {
            "ok": not error,
            "tool": tool,
            "data": data,
            "raw": raw,
            "error": error,
            "duration_ms": duration,
        }

    # ------------------------------------------------------------------
    def _log(self, db, tool, args, error, duration, data, user, task_id):
        if db is None:
            return
        try:
            summary = ""
            if isinstance(data, dict):
                for key in ("conclusion", "risk_level", "weighted_gpa", "file_name", "count", "course_count"):
                    if key in data:
                        summary = f"{key}={data[key]}"
                        break
            db.add(ToolCallLog(
                task_id=task_id, user_id=user.id if user else None, tool=tool,
                args=json.dumps(args, ensure_ascii=False)[:2000], ok=not error,
                duration_ms=duration, summary=summary or ("失败" if error else "完成"),
                error=error[:1000],
            ))
            db.commit()
        except Exception:
            db.rollback()

    # ------------------------------------------------------------------
    def _ingest_files(self, data: dict, tool: str, user: User | None, db: Session) -> dict:
        url = data.get("download_url") or ""
        match = re.search(r"/files/([0-9a-f]{12})\.([a-z0-9]+)", str(url))
        if not match:
            return data
        fid, ext = match.group(1), match.group(2)
        src = MCP_GEN_DIR / f"{fid}.{ext}"
        if not src.exists():
            # HTTP 模式：从 MCP 服务回源下载
            try:
                with httpx.Client(timeout=30) as client:
                    resp = client.get(url)
                    resp.raise_for_status()
                    raw = resp.content
            except Exception as exc:
                data["file_error"] = f"文件回源失败：{exc}"
                return data
        else:
            raw = src.read_bytes()

        file_name = data.get("file_name") or f"{fid}.{ext}"
        safe = re.sub(r"[\\/:*?\"<>|\r\n]", "_", file_name)
        stored = FILES_DIR / f"{uuid.uuid4().hex[:10]}_{safe}"
        stored.write_bytes(raw)
        record = GeneratedFile(
            owner_id=user.id if user else 0,
            filename=file_name,
            path=str(stored),
            content_type=_MIME.get(ext, "application/octet-stream"),
            size=len(raw),
            tool=tool,
        )
        db.add(record)
        db.flush()
        data["download_url"] = f"/api/files/{record.id}"
        data["file_id"] = record.id
        data["size"] = len(raw)
        return data

    # ------------------------------------------------------------------
    def health(self) -> dict:
        """探测工具服务可用性，用于管理后台的运行状态卡片。"""
        if self.mode == "local":
            try:
                module = _load_local_server()
                available = [n for n in TOOL_NAMES if hasattr(module, n)]
                return {"mode": "local", "ok": True, "tools": len(available),
                        "detail": f"进程内已加载 {len(available)}/15 个工具"}
            except Exception as exc:
                return {"mode": "local", "ok": False, "tools": 0, "detail": str(exc)}

        async def _probe():
            from mcp import ClientSession
            url = self.url
            if url.rstrip("/").endswith("/sse"):
                from mcp.client.sse import sse_client as connector
            else:
                from mcp.client.streamable_http import streamablehttp_client as connector
            async with connector(url) as streams:
                async with ClientSession(streams[0], streams[1]) as session:
                    await session.initialize()
                    tools = await session.list_tools()
                    return [t.name for t in tools.tools]

        try:
            names = asyncio.run(_probe())
            return {"mode": "http", "ok": True, "tools": len(names), "detail": f"MCP 服务返回 {len(names)} 个工具"}
        except Exception as exc:
            return {"mode": "http", "ok": False, "tools": 0, "detail": f"{type(exc).__name__}: {exc}"}


def get_adapter(db: Session | None = None) -> MCPAdapter:
    return MCPAdapter(db)


def tool_catalog() -> list[dict]:
    return TOOL_SPECS
