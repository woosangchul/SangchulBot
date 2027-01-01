# HomeBot v1 — Raspberry Pi 개인용 디스코드 봇

## 구현 범위

- 슬래시 명령: /ping, /status, /temperature, /help
- 일반 메시지: 정해진 한국어/영어 키워드로 동일한 읽기 전용 도구 선택
- 단일 Discord 사용자 ID + 서버 ID + 채널 ID 허용 목록
- 사용자 계정 권한으로 실행, 별도 HTTP 서버와 포트포워딩 없음
- LLM 미연결. 추후 router.py의 도구 선택부를 Function Calling으로 교체 가능
- Linux / Raspberry Pi OS, Python 3.9 이상 권장

## 1. 디스코드 앱 설정

1. https://discord.com/developers/applications 에 접속해 New Application → HomeBot을 만든다.
2. Bot 메뉴에서 토큰을 발급(필요시 Reset Token)하고 안전하게 보관한다. 토큰은 비밀번호와 같으며 채팅이나 GitHub에 올리지 않는다.
3. Bot 메뉴 → Privileged Gateway Intents에서 Message Content Intent를 켠다. 다른 privileged intent는 필요 없다.
4. Installation 메뉴에서 Guild Install을 설정하고 bot, applications.commands 스코프를 선택한다. 권한은 View Channels, Send Messages, Read Message History만 선택한다. 관리자 권한은 필요 없다.
5. Install Link를 열어 자신이 관리하는 비공개 Discord 서버에 봇을 추가한다. 전용 텍스트 채널(예: home-agent)을 만들고 다른 사람의 접근을 제한한다.
6. Discord 앱 설정 → Advanced → Developer Mode를 켠다. 자신의 프로필/서버/채널을 우클릭해 각 ID를 복사한다. 사용자 이름과 ID는 다르다.

공식 문서:
- https://docs.discord.com/developers/quick-start/getting-started
- https://docs.discord.com/developers/events/gateway

## 2. Raspberry Pi 설치

SSH 또는 MobaXterm의 왼쪽 SFTP 창으로 ZIP을 로그인 계정의 홈 디렉터리(~)에 전송한다. 기존 ~/homebot 디렉터리가 없다는 전제로 아래를 실행한다.

```sh
sudo apt update
sudo apt install -y python3 python3-venv unzip
cd ~
unzip -n homebot-v1.zip
cd ~/homebot
python3 --version
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m homebot.configure
python -m unittest discover -s tests -v
python -m homebot
```

설정 도구에서 토큰(숨김 입력), 사용자 ID, 서버 ID, 채널 ID를 입력한다. config.json은 권한 600으로 만든다.

Discord 전용 채널에서 /ping 및 /status를 실행하고 일반 메시지로 "온도 알려줘"를 입력한다. 슬래시 응답은 본인에게만 표시되고 일반 메시지 응답은 채널에 표시된다.

Ctrl+C로 테스트 실행을 중지한다. 토큰이 노출되면 Developer Portal에서 Reset Token을 하고 SSH에서 nano config.json으로 교체한다.

## 3. 부팅 후 자동 실행 (처음 테스트 성공 후)

```sh
mkdir -p ~/.config/systemd/user
cp ~/homebot/homebot.service ~/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user enable --now homebot.service
sudo loginctl enable-linger "$(id -un)"
systemctl --user status homebot --no-pager
```

enable-linger는 로그인하지 않아도 이 계정의 user systemd 서비스가 부팅 후 동작하도록 한다. root로 봇을 실행하지 않는다.

로그: journalctl --user -u homebot -n 50 --no-pager
중지: systemctl --user disable --now homebot
재시작: systemctl --user restart homebot

## 4. 문제 해결

- 4014 / PrivilegedIntentsRequired: Developer Portal에서 Message Content Intent를 활성화했는지 확인.
- LoginFailure: 토큰이 현재 앱의 Bot Token인지 확인. Client Secret이나 Public Key가 아니다.
- Missing Access: 봇을 동일 Discord 서버에 추가했는지 확인.
- 명령 미표시: 서버 ID, bot/applications.commands 설치 설정 확인.
- 자연어 응답 없음: 사용자/서버/채널 ID 일치 여부 및 메시지 콘텐츠 인텐트 확인.
- 설정 변경: nano ~/homebot/config.json 후 chmod 600 ~/homebot/config.json, 서비스 재시작.
- 실제 LLM 연결은 다음 단계이며 외부 LLM 요금은 아직 발생하지 않는다.

## 5. 보안

이 버전에서는 읽기 전용 상태 조회만 제공하고, 임의 shell 명령 실행, 파일 삭제, 서비스 재시작, 포트 개방을 지원하지 않는다. 설정 파일은 저장소나 ZIP에 포함하지 않는다.

테스트: 로컬 Linux의 표준 라이브러리 기반 단위 테스트 5개 및 Python 컴파일 검증을 수행했다. 실제 Raspberry Pi와 Discord Gateway 접속은 설정 후 확인해야 한다.

## 6. 가계부 연동 (선택)

자산포트폴리오 웹앱의 공유 가계부와 연동해, 전용 채널에 올라온 입출금 알림을 Gemini로 분석해 자동 등록한다. `config.json`에 `ledger` 항목이 없으면 이 기능은 꺼진다.

```json
{
  "token": "...", "owner_id": 1, "guild_id": 2, "channel_id": 3,
  "ledger": {
    "channel_id": 4,
    "api_base_url": "https://내-가계부.vercel.app",
    "bot_api_secret": "웹앱 BOT_API_SECRET과 동일한 값",
    "gemini_api_key": "...",
    "gemini_model": "gemini-2.5-flash"
  }
}
```

- `ledger.channel_id`는 서버 상태용 `channel_id`와 **다른** 채널이어야 한다. 가계부를 함께 쓰는 가족(예: 배우자)이 이 채널을 볼 수 있어야 한다.
- 웹 설정 → 디스코드 연동에서 코드를 발급하고, 이 채널에 `연동 코드`를 보내면 해당 디스코드 계정이 가계부에 연결된다. 연동된 계정이 올린 입출금 메시지는 즉시 등록되고, 답장의 `취소` 버튼으로 되돌릴 수 있다.
- **가장 쉬운 연동: `/가계부연동 코드`** — 가계부 전용 채널에서 웹에서 발급한 코드를 넣으면 봇이 알림용 웹훅을 자동 생성·연동하고, 웹훅 주소를 **본인에게만 보이는 메시지**로 보내 준다. 이 주소를 폰 알림 자동화 앱의 전송 대상(POST, JSON `{"content": "알림 문구"}`)에 넣는다. 봇에 해당 채널의 **웹훅 관리(Manage Webhooks)** 권한이 필요하다. 코드가 틀리면 만든 웹훅은 자동 삭제된다.
- 사람 계정의 메시지와 **웹훅 메시지** 모두 처리한다. 웹훅은 작성자 ID 대신 웹훅 ID로 연동한다: 웹훅으로 `연동 코드`를 한 번 보내면 그 웹훅이 가계부에 연결된다. 웹훅마다(사람마다) 따로 연동하며, 웹훅 URL은 비밀번호처럼 보관한다. 연동하지 않은 웹훅과 다른 봇의 메시지는 처리하지 않는다.
- 설정 변경 후 `pip install -r requirements.txt`(google-genai 추가)와 서비스 재시작이 필요하다.