# 에이전트 결정 요청 — ask (L4)

Claude Code 같은 개발 에이전트가 사용자에게 Telegram으로 결정을 묻고, 답을 명령 출력(stdout)으로 돌려받는 기능입니다.

## 연결 방향

연결은 모두 **바깥으로 나가는 방향**입니다. delap이 Mac에 접속하지 않고, Telegram이 ECC에 접속하지도 않습니다.

```text
Telegram ◀── ECC가 먼저 접속해 새 메시지를 가져옴 (polling) ── delap: d94-ecc
                                                               ▲ 127.0.0.1:8085
Mac: ecc-ask ── ssh -L 터널 (Mac → delap) ─────────────────────┘
   │
   └─ 터널로 GET /api/v1/ask/{id}?wait=50 을 반복하며 답을 기다림
```

1. 에이전트가 Mac에서 `ecc-ask`를 실행하면 Mac이 delap으로 SSH 터널을 엽니다(`ssh delap`과 같은 방향).
2. 터널로 `POST /api/v1/ask`를 보내면 ECC가 allowlist 사용자에게 질문 메시지를 보냅니다.
3. 사용자가 버튼을 누르거나 답장하면, ECC가 polling으로 그 입력을 가져와 메모리에 답을 저장합니다.
4. 기다리던 `GET`이 바로 답을 받습니다. `ecc-ask`가 답을 stdout에 출력하고 종료하면, 그 출력이 에이전트에게 전달됩니다.

Mac에는 열어 둘 포트나 SSH 서버가 필요 없고, delap은 Mac 주소를 몰라도 됩니다. 조건은 Mac에서 delap으로 SSH 키 접속이 되는 것 하나입니다. 게이트웨이(`:10001`)는 인증을 요구하므로 경유하지 않습니다.

## API (`X-ECC-Token` 필수)

| 요청 | 응답 |
|---|---|
| `POST /api/v1/ask {question(≤3500자), options?(≤8개, 각 ≤60자)}` | `{id, sent}`. 받은 사람이 0명이면 502 |
| `GET /api/v1/ask/{id}?wait=N` (N ≤ 55초) | 답을 받기 전에는 `{status:"PENDING"}`, 받은 뒤에는 `{status:"ANSWERED", answer, by}`. 모르는 id나 만료된 id는 404 |

- 메시지 형식: `[CLAUDE] 결정 필요`와 질문. 옵션은 한 줄에 버튼 하나(`ask:<id8>:<idx>`)로 보냅니다.
- 옵션 버튼을 누르거나 질문 메시지에 텍스트로 답장하면 답이 됩니다. `/`로 시작하는 명령은 답으로 받지 않습니다.
- 처음 들어온 답 하나만 저장합니다. 이후 입력에는 "이미 답변된 질문"이라고 안내합니다. allowlist에 없는 사용자의 입력은 무시합니다.
- 질문은 메모리에 24시간 보관합니다. ECC를 재시작하거나 재배포하면 사라지고, 이후 조회는 404가 됩니다.

## 클라이언트

| 스크립트 | 역할 |
|---|---|
| `scripts/ecc-setup [ssh-host=delap] [ecc-dir]` | 서버 `.env`의 `ECC_API_TOKEN`을 SSH로 읽어 `~/.config/d94/ecc.env`(권한 600)에 저장하고, `~/.local/bin/ecc-ask` 링크를 만든 뒤 `--ping`으로 확인합니다. 토큰을 바꾸면 다시 실행합니다. |
| `ecc-ask "질문" ["A" "B" …]` | 질문을 보내고 답이 올 때까지 기다린 뒤 stdout에 출력합니다. 실행할 때마다 임시 포트로 터널을 열고, 끊기면 다시 열고, 끝나면 닫습니다. |
| `ecc-ask --ping` | 연결과 토큰만 확인합니다. Telegram으로는 아무것도 보내지 않습니다. |

`ecc-ask`의 설정(환경변수, 없으면 `~/.config/d94/ecc.env`)은 `ECC_SSH_HOST`(터널을 열 호스트), `ECC_URL`(터널 대신 직접 접속할 URL), `ECC_API_TOKEN`, `ECC_ASK_TIMEOUT`(기본 3600초)입니다.

종료 코드:

| 코드 | 의미 | 에이전트 대응 |
|---|---|---|
| 0 | 답 수신 (stdout = 답) | 답대로 진행 |
| 1 | 연결·전송 실패 (예: 집 밖이라 delap에 닿지 않음) | 채팅으로 묻기 |
| 2 | 질문 소실 (ECC 재시작) | 다시 묻기 |
| 3 | 시간 초과 | 채팅으로 묻기 |

## 에이전트 사용 규칙

workspace `CLAUDE.md`에 둡니다. 핵심만 요약하면 다음과 같습니다.

- `ecc-ask`는 Bash를 백그라운드로 실행하고, 답을 기다리는 동안 결정과 상관없는 작업은 계속합니다.
- ask는 설계 선택이나 진행 여부 같은 개발 결정에만 씁니다.
- 데이터 삭제, 외부 발송, 결제, 보안 설정 변경은 Telegram 답이 와도 채팅에서 다시 확인받습니다.

## 코드 위치

`ecc/api/app.py`(엔드포인트), `ecc/telegram/bot.py`(`create_ask/get_ask/answer_ask`, 버튼·답장 처리), `scripts/ecc-ask`, `scripts/ecc-setup`, `tests/test_ask.py`.
