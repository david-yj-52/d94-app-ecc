import asyncio
from types import SimpleNamespace

from fastapi.testclient import TestClient

from ecc.api import app as api
from ecc.telegram import bot as tg

H = {"X-ECC-Token": "t0ken"}


class FakeBot:
    def __init__(self):
        self.calls = []

    async def send_message(self, chat_id, text, reply_markup=None):
        self.calls.append((chat_id, text, reply_markup))
        return SimpleNamespace(message_id=100 + len(self.calls))


def _client(monkeypatch):
    bot = FakeBot()
    monkeypatch.setattr(api.settings, "api_token", "t0ken")
    monkeypatch.setattr(api.settings, "telegram_allowed_user_ids", "1")
    api.app.state.bot = bot
    return TestClient(api.app), bot


class FakeQuery:
    def __init__(self, data, user_id=1):
        self.data, self.from_user = data, SimpleNamespace(id=user_id)
        self.edits, self.answers = [], []
        self.message = SimpleNamespace(edit_text=self._edit, answer=self._edit)

    async def _edit(self, text, **kw):
        self.edits.append(text)

    async def answer(self, text="", **kw):
        self.answers.append(text)


def test_ask_requires_token(monkeypatch):
    client, bot = _client(monkeypatch)
    assert client.post("/api/v1/ask", json={"question": "q"}).status_code == 401
    assert client.get("/api/v1/ask/abc").status_code == 401
    assert bot.calls == []


async def test_button_answer_flows_back_to_poll(monkeypatch):
    client, bot = _client(monkeypatch)
    r = client.post("/api/v1/ask", json={"question": "A or B?", "options": ["A", "B"]}, headers=H)
    aid = r.json()["id"]
    assert r.json()["sent"] == 1
    data = bot.calls[0][2].inline_keyboard[1][0].callback_data
    assert data == f"ask:{aid}:1" and len(data.encode()) <= 64
    assert client.get(f"/api/v1/ask/{aid}", headers=H).json() == {"status": "PENDING"}

    await tg.handle_ask_callback(FakeQuery(data, user_id=99))  # not allowlisted
    assert tg.get_ask(aid)["answer"] is None

    q = FakeQuery(data)
    await tg.handle_ask_callback(q)
    assert q.edits == ["A or B?\n\n✅ B"]
    r = client.get(f"/api/v1/ask/{aid}", headers=H).json()
    assert r == {"status": "ANSWERED", "answer": "B", "by": 1}

    q2 = FakeQuery(f"ask:{aid}:0")  # second answer does not overwrite
    await tg.handle_ask_callback(q2)
    assert tg.get_ask(aid)["answer"] == "B" and q2.edits == ["이미 답변된 질문입니다."]


async def test_text_reply_answers_ask(monkeypatch):
    client, bot = _client(monkeypatch)
    aid = client.post("/api/v1/ask", json={"question": "why?"}, headers=H).json()["id"]
    assert bot.calls[0][2] is None  # no options → reply only
    out = []

    async def answer(text, **kw):
        out.append(text)

    msg = SimpleNamespace(
        from_user=SimpleNamespace(id=1), chat=SimpleNamespace(id=1), text="because",
        reply_to_message=SimpleNamespace(message_id=101), answer=answer,
    )
    await tg.handle_ask_reply(msg)
    assert tg.get_ask(aid)["answer"] == "because" and out == ["답변 전달: because"]


async def test_long_poll_wakes_on_answer():
    aid = tg.create_ask("q", ["x"])

    async def later():
        await asyncio.sleep(0.05)
        tg.answer_ask(aid, "x", 1)

    asyncio.create_task(later())
    await asyncio.wait_for(tg.get_ask(aid)["event"].wait(), 1)
    assert tg.get_ask(aid)["answer"] == "x"


def test_unknown_ask_404(monkeypatch):
    client, _ = _client(monkeypatch)
    assert client.get("/api/v1/ask/nope", headers=H).status_code == 404
