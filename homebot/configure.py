import getpass
import json
import os
from .config import CONFIG_PATH


def ask_id(label: str) -> int:
    while True:
        value = input(f"{label}: ").strip()
        if value.isascii() and value.isdecimal() and 0 < int(value) < 2**64:
            return int(value)
        print("Discord에서 복사한 숫자 ID를 입력하세요.")


def main():
    if CONFIG_PATH.exists():
        print("config.json이 이미 있습니다. 변경하려면 SSH에서 nano config.json으로 수정하세요.")
        return
    token = getpass.getpass("Discord Bot Token (입력 내용 숨김): ").strip()
    if not token:
        raise SystemExit("토큰을 입력해야 합니다.")
    config = {
        "token": token,
        "owner_id": ask_id("내 사용자 ID"),
        "guild_id": ask_id("디스코드 서버 ID"),
        "channel_id": ask_id("전용 채널 ID"),
    }
    descriptor = os.open(CONFIG_PATH, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(descriptor, "w", encoding="utf-8") as file:
        json.dump(config, file, ensure_ascii=False, indent=2)
        file.write("\n")
    print("설정 완료. config.json은 외부에 공유하지 마세요.")


if __name__ == "__main__":
    main()
