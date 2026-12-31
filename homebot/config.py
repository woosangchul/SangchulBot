from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
import json
import os

CONFIG_PATH = Path(__file__).resolve().parent.parent / "config.json"


@dataclass(frozen=True)
class Config:
    token: str
    owner_id: int
    guild_id: int
    channel_id: int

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
    return Config(token.strip(), *ids)
