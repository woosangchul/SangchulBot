from __future__ import annotations
"""Temporary rule-based message routing; replace with a validated LLM tool selector later."""
import re
from .tools import TOOLS

HELP = (
    "사용 가능한 명령:\n"
    "/ping — 연결 확인\n"
    "/status — CPU·RAM·디스크·온도·가동 시간\n"
    "/temperature — CPU 온도\n"
    "/help — 도움말\n\n"
    "채팅에서도 '서버 상태 알려줘', '온도 알려줘', '메모리 확인' 등을 인식합니다.\n"
    "현재는 정해진 키워드만 인식하며 LLM은 연결하지 않았습니다."
)


def select_tool(message: str) -> str | None:
    normalized = re.sub(r"\s+", "", message.casefold())
    if normalized in {"ping", "핑", "살아있어?", "살아있어"}:
        return "ping"
    if not normalized:
        return None
    if any(word in normalized for word in ("서버상태", "시스템상태", "메모리", "램사용", "디스크", "저장공간", "가동시간", "cpu사용량", "status")):
        return "status"
    if any(word in normalized for word in ("온도", "발열", "temperature")):
        return "temperature"
    if normalized in {"help", "도움말", "명령어"}:
        return "help"
    return None


def run_tool(name: str) -> str:
    if name == "ping":
        return "🏓 Pong! 봇이 실행 중입니다."
    if name == "help":
        return HELP
    if name not in TOOLS:
        raise ValueError("등록되지 않은 도구입니다.")
    return TOOLS[name]()
