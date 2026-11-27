# L2 — Telegram 인터페이스

> L1: [AGENTS.md](../../AGENTS.md) · L4: [명령·알림](../../docs/features/telegram-approval.md)

`bot.py`: 순수 함수(`parse_run`, `render_notify`, 키보드, 프롬프트 임시 저장)와 `handle_callback`, `build_dispatcher`, `run_bot`.

- 모든 명령·callback은 `from_user.id`를 allowlist와 대조합니다.
- ask 저장소(`create_ask/get_ask/answer_ask`)는 메모리 dict(24시간, 재시작 시 소실). 버튼 `ask:<id8>:<idx>`, 질문 메시지에 대한 답장(텍스트)도 답으로 받으며 첫 답만 유효합니다.
- ayaan 호출은 `ecc/ayaan_client.py`만 사용합니다.
