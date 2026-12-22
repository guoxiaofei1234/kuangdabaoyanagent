# -*- coding: utf-8 -*-
"""可选的大模型服务封装。

平台默认走「规则编排」：意图识别、参数校验、工具调用、结论生成全部由程序完成，
大模型不参与判定，保证可复现、可测试。配置 LLM_API_KEY 后，仅用于把工具结果
润色成更自然的表达（结论、依据、数字仍来自工具输出，模型不改写）。
"""
from __future__ import annotations

import json

import httpx

from ..config import LLM_API_KEY, LLM_BASE_URL, LLM_ENABLED, LLM_MODEL, LLM_TIMEOUT

SYSTEM_PROMPT = (
    "你是中国矿业大学升学指导与推免服务平台的答疑助手。你只能依据给定的工具返回结果作答，"
    "不得自行编造政策条款、分数或结论。回答用中文，先给结论，再给依据与下一步建议，"
    "保留工具输出中的数字与文号；如果结果中有下载链接，必须原样保留。"
)


def enabled() -> bool:
    return bool(LLM_ENABLED and LLM_API_KEY)


def complete(messages: list[dict], temperature: float = 0.2) -> str | None:
    if not enabled():
        return None
    try:
        with httpx.Client(timeout=LLM_TIMEOUT) as client:
            resp = client.post(
                f"{LLM_BASE_URL}/chat/completions",
                headers={"Authorization": f"Bearer {LLM_API_KEY}", "Content-Type": "application/json"},
                json={"model": LLM_MODEL, "messages": messages, "temperature": temperature},
            )
            resp.raise_for_status()
            return resp.json()["choices"][0]["message"]["content"].strip()
    except Exception:
        return None


def polish(draft: str, tool_results: list[dict], user_text: str) -> str:
    """把规则生成的草稿润色成自然语言；失败时原样返回草稿。"""
    if not enabled() or not draft:
        return draft
    brief = json.dumps(tool_results, ensure_ascii=False)[:6000]
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": f"用户问题：{user_text}\n\n工具返回（唯一事实来源）：\n{brief}\n\n程序草稿：\n{draft}\n\n请在不改动数字、结论、链接的前提下润色，保持结构清晰。"},
    ]
    return complete(messages) or draft


def status() -> dict:
    return {
        "enabled": enabled(),
        "model": LLM_MODEL if enabled() else "",
        "base_url": LLM_BASE_URL,
        "mode": "大模型润色 + 规则判定" if enabled() else "纯规则编排（未配置大模型）",
    }
