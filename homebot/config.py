from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
import json
import os

CONFIG_PATH = Path(__file__).resolve().parent.parent / "config.json"


@dataclass(frozen=True)
class LedgerConfig:
    """가계부 연동(선택). config.json의 "ledger" 항목."""
    channel_id: int
    api_base_url: str
    bot_api_secret: str
    gemini_api_key: str
    gemini_model: str = "gemini-2.5-flash"


@dataclass(frozen=True)
class Config:
    token: str
    owner_id: int
    guild_id: int
    channel_id: int
    ledger: LedgerConfig | None = None

    def allows(self, user_id: int, guild_id: int | None, channel_id: int) -> bool:
        return (user_id, guild_id, channel_id) == (
            self.owner_id, self.guild_id, self.channel_id
        )


def load_config(path: Path = CONFIG_PATH) -> Config:
    if path.stat().st_mode & 0o077:
        raise ValueError("config.json 권한을 chmod 600으로 설정하세요.")
    with path.open(encoding="utf-8") as file:
        raw = json.load(file)
    token = raw.get("token", "")
    if not isinstance(token, str) or not token.strip():
        raise ValueError("Discord 봇 토큰이 비어 있습니다.")
    ids = [raw.get(key) for key in ("owner_id", "guild_id", "channel_id")]
    if any(type(value) is not int or not 0 < value < 2**64 for value in ids):
        raise ValueError("Discord ID는 양의 정수여야 합니다.")
    return Config(token.strip(), *ids, ledger=_load_ledger(raw.get("ledger"), ids[2]))


def _load_ledger(raw: object, owner_channel_id: int) -> LedgerConfig | None:
    if raw is None:
        return None
    if not isinstance(raw, dict):
        raise ValueError("ledger 설정은 객체여야 합니다.")
    channel_id = raw.get("channel_id")
    if type(channel_id) is not int or not 0 < channel_id < 2**64:
        raise ValueError("ledger.channel_id는 양의 정수여야 합니다.")
    if channel_id == owner_channel_id:
        raise ValueError("가계부 채널은 서버 상태용 전용 채널과 달라야 합니다.")
    values = {}
    for key in ("api_base_url", "bot_api_secret", "gemini_api_key"):
        value = raw.get(key, "")
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"ledger.{key}가 비어 있습니다.")
        values[key] = value.strip()
    base = values["api_base_url"].rstrip("/")
    if not base.startswith("https://"):
        raise ValueError("ledger.api_base_url은 https:// 로 시작해야 합니다.")
    values["api_base_url"] = base
    model = raw.get("gemini_model", "gemini-2.5-flash")
    if not isinstance(model, str) or not model.strip():
        raise ValueError("ledger.gemini_model이 올바르지 않습니다.")
    return LedgerConfig(channel_id=channel_id, gemini_model=model.strip(), **values)
