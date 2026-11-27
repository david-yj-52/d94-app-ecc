# Telegram 명령·알림 (L4)

## 입력

`/start`, `/run <이슈키> [tool]`, `/task <프롬프트>`, `/tasks`, `/quota`, `/resume <id>`, `/cancel <id>`.
Callback: `ayn:run:<key>:<tool>`, `ayn:task:<uuid8>`, `ayn:resume:<id>`, `ayn:cancel:<id>`, `ayn:no`, `ask:<id8>:<idx>`.
ask 질문 메시지에 대한 텍스트 답장(명령 제외).

## 규칙

- `from_user.id`가 allowlist에 없으면 모든 명령·callback 거부.
- `/run`·`/task`는 미리보기 후 [실행] 버튼을 눌러야 ayaan `POST /tasks`를 호출합니다 (`/task`는 projectKey 없이 `{prompt, source:"TELEGRAM"}`).
- `/task` 프롬프트는 메모리에 10분 보관 후 만료.
- ask 상세 계약은 [agent-ask.md](agent-ask.md). 요약: ask(`POST /api/v1/ask`)는 옵션 버튼 또는 답장으로 답을 받고 첫 답만 저장합니다. `GET /api/v1/ask/{id}?wait≤55`로 조회, 모르는/만료 id는 404. 사용: `scripts/ecc-ask "질문" "A" "B"` → stdout에 답(exit 0, 소실 2, 시간초과 3).
- 알림은 `POST /api/v1/notify`(X-ECC-Token)로 수신해 전원에게 발송합니다.

## 코드 위치

`ecc/telegram/bot.py`, `ecc/ayaan_client.py`, `ecc/api/app.py`, `scripts/ecc-ask`, 테스트 `tests/` (`test_ask.py`).
